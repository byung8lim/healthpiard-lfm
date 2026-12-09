"""Keras·TFLite 모델 로드·추론 어댑터; Phase 2 §4.1·§4.7, P1.

v3 reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:21-38 로직 이식.
"""
from __future__ import annotations
import numpy as np


class InferenceAdapter:
    @staticmethod
    def load_keras(keras_path: str):
        """Keras 모델 로드 (추론 전용, compile=False)."""
        try:
            import tensorflow as tf
        except ImportError as e:
            raise ImportError("tensorflow가 필요합니다") from e
        import os
        os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")
        return tf.keras.models.load_model(keras_path, compile=False)

    @staticmethod
    def load_tflite(tflite_path: str):
        """TFLite Interpreter 로드 및 텐서 할당."""
        try:
            import tensorflow as tf
        except ImportError as e:
            raise ImportError("tensorflow가 필요합니다") from e
        interp = tf.lite.Interpreter(model_path=str(tflite_path), num_threads=2)
        interp.allocate_tensors()
        return interp

    @staticmethod
    def validate_shapes(model, interp, image_size: int) -> None:
        """Keras 모델과 TFLite Interpreter의 입출력 shape·dtype 일치 검증.

        v3 export.py:35-38 블록 이식.
        """
        input_detail = interp.get_input_details()[0]
        output_detail = interp.get_output_details()[0]
        expected_shape = (image_size, image_size, 3)
        actual_shape = tuple(input_detail["shape"][1:])
        if actual_shape != expected_shape:
            raise RuntimeError(
                f"TFLite 입력 shape 오류: 기대 {expected_shape}, 실제 {actual_shape}"
            )
        if input_detail["dtype"] != np.float32 or output_detail["dtype"] != np.float32:
            raise RuntimeError(
                f"float32 입출력이 필요합니다: "
                f"입력={input_detail['dtype']}, 출력={output_detail['dtype']}"
            )
        keras_classes = int(model.output_shape[-1])
        tflite_classes = int(output_detail["shape"][-1])
        if keras_classes != tflite_classes:
            raise RuntimeError(
                f"클래스 수 불일치: Keras {keras_classes}, TFLite {tflite_classes}"
            )

    @staticmethod
    def infer_keras(model, array: np.ndarray) -> np.ndarray:
        """단일 이미지 배열 → Keras logits (1차원 np.ndarray)."""
        batch = np.expand_dims(array, 0).astype(np.float32)
        return np.asarray(model(batch, training=False))[0]

    @staticmethod
    def infer_tflite(interp, array: np.ndarray) -> np.ndarray:
        """단일 이미지 배열 → TFLite logits (1차원 np.ndarray)."""
        input_detail = interp.get_input_details()[0]
        output_detail = interp.get_output_details()[0]
        batch = np.expand_dims(array, 0).astype(np.float32)
        interp.set_tensor(input_detail["index"], batch)
        interp.invoke()
        return interp.get_tensor(output_detail["index"])[0]
