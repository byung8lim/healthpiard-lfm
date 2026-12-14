"""Shared Keras and TFLite inference for the frozen preprocessing contract (P1)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

from app.golden.manifest_reader import GoldenItem
from .golden_runner import evaluate_golden
from .preprocess_contract import preprocess_image


@dataclass(frozen=True)
class EvaluationResult:
    top1: float
    top3: float
    support: int
    per_class: dict
    confusion_matrix: list


class InferenceAdapter:
    def __init__(
        self,
        model_path: str,
        model_type: Literal["keras", "tflite"],
        *,
        metadata: dict | None = None,
        storage=None,
        config: dict | None = None,
        session=None,
    ):
        if model_type not in ("keras", "tflite"):
            raise ValueError(f"Unsupported model type: {model_type}")
        if metadata is None:
            metadata = json.loads(Path(f"{model_path}.json").read_text(encoding="utf-8"))
        self.classes = tuple(metadata["class_version_ids"])
        if not self.classes or len(set(self.classes)) != len(self.classes):
            raise ValueError("Model class map must contain unique class IDs")
        self.contract = metadata["preprocess_contract"]
        self.output_kind = metadata.get("output_kind", "probabilities")
        self.storage = storage
        if config is None and session is not None:
            from app.config.repository import ConfigRepository

            repo = ConfigRepository(session)
            version = repo.latest("evaluation")
            if version:
                config = {entry.key: entry.value for entry in repo.entries(version.version_id)}
        self.threshold = (config or {}).get("confidence_threshold")
        if self.threshold is not None and not 0 <= self.threshold <= 1:
            raise ValueError("Confidence threshold must be between zero and one")
        self.model_type = model_type
        self.model = self.load_keras(model_path) if model_type == "keras" else self.load_tflite(model_path)

    def _scores(self, image_bytes: bytes) -> dict[str, float]:
        array = preprocess_image(image_bytes, self.contract)
        infer = self.infer_keras if self.model_type == "keras" else self.infer_tflite
        scores = np.asarray(infer(self.model, array), dtype=np.float64)
        if scores.shape != (len(self.classes),) or not np.isfinite(scores).all():
            raise ValueError("Model output does not match the class map")
        if self.output_kind == "logits":
            scores = np.exp(scores - scores.max())
            scores /= scores.sum()
        elif self.output_kind != "probabilities" or np.any((scores < 0) | (scores > 1)):
            raise ValueError("Invalid model probabilities")
        return dict(zip(self.classes, map(float, scores)))

    def predict(self, image_bytes: bytes) -> dict[str, float]:
        return self._scores(image_bytes)

    def run_golden_evaluation(
        self, golden_items: list[GoldenItem], preprocess_contract: dict
    ) -> EvaluationResult:
        if preprocess_contract != self.contract:
            raise ValueError("Golden preprocessing contract differs from model contract")
        if self.storage is None or not golden_items:
            raise ValueError("Golden evaluation requires storage and samples")
        predictions = []
        top3 = 0
        for item in golden_items:
            scores = self.predict(item.read(self.storage))
            ranked = sorted(scores, key=scores.__getitem__, reverse=True)
            eligible = self.threshold is None or scores[ranked[0]] >= self.threshold
            predictions.append((item.class_version_id, ranked[0] if eligible else "__abstained__"))
            top3 += eligible and item.class_version_id in ranked[:3]
        result = evaluate_golden(predictions)
        return EvaluationResult(
            result["top1"], top3 / len(predictions), result["support"],
            result["per_class"], result["confusion_matrix"],
        )

    @staticmethod
    def load_keras(keras_path: str):
        import tensorflow as tf

        return tf.keras.models.load_model(keras_path, compile=False)

    @staticmethod
    def load_tflite(tflite_path: str):
        import tensorflow as tf

        interpreter = tf.lite.Interpreter(model_path=str(tflite_path))
        interpreter.allocate_tensors()
        return interpreter

    @staticmethod
    def validate_shapes(model, interp, image_size: int) -> None:
        input_detail = interp.get_input_details()[0]
        output_detail = interp.get_output_details()[0]
        if tuple(input_detail["shape"][1:]) != (image_size, image_size, 3):
            raise RuntimeError("Unexpected TFLite input shape")
        if input_detail["dtype"] != np.float32 or output_detail["dtype"] != np.float32:
            raise RuntimeError("Expected float32 TFLite input and output")
        if model.output_shape[-1] != output_detail["shape"][-1]:
            raise RuntimeError("Keras and TFLite class counts differ (클래스 수 불일치)")

    @staticmethod
    def infer_keras(model, array: np.ndarray) -> np.ndarray:
        return np.asarray(model(array[None].astype(np.float32), training=False))[0]

    @staticmethod
    def infer_tflite(interp, array: np.ndarray) -> np.ndarray:
        input_detail = interp.get_input_details()[0]
        output_detail = interp.get_output_details()[0]
        batch = array[None].astype(np.float32)
        dtype = input_detail["dtype"]
        if np.issubdtype(dtype, np.integer):
            scale, zero = input_detail["quantization"]
            if scale <= 0:
                raise ValueError("Invalid TFLite input quantization")
            bounds = np.iinfo(dtype)
            batch = np.clip(np.rint(batch / scale + zero), bounds.min, bounds.max)
        interp.set_tensor(input_detail["index"], batch.astype(dtype))
        interp.invoke()
        output = interp.get_tensor(output_detail["index"])[0]
        if np.issubdtype(output.dtype, np.integer):
            scale, zero = output_detail["quantization"]
            if scale <= 0:
                raise ValueError("Invalid TFLite output quantization")
            output = (output.astype(np.float32) - zero) * scale
        return output
