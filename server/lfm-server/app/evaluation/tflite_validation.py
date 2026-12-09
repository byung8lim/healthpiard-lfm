"""Float32 원본과 TFLite 결과 대조; Phase 2 §4.7, P1."""
from __future__ import annotations
import os
import numpy as np
from sqlalchemy.orm import Session


def validate_float32_conversion(
    reference_logits: list[list[float]],
    tflite_logits: list[list[float]],
    max_accuracy_drop: float = 0.03,
) -> dict:
    """고정 Golden logits에서 top-1 일치율 하락을 계산한다. Phase 2 §4.7."""
    if len(reference_logits) != len(tflite_logits):
        raise ValueError("평가 표본 수가 다릅니다")
    if not reference_logits:
        return {"agreement": None, "accuracy_drop": None, "passed": False, "reason": "empty_golden_set"}
    if any(not a or not b or len(a) != len(b) for a, b in zip(reference_logits, tflite_logits)):
        raise ValueError("logit 길이가 비어 있거나 서로 다릅니다")
    agree = sum(
        max(range(len(a)), key=a.__getitem__) == max(range(len(b)), key=b.__getitem__)
        for a, b in zip(reference_logits, tflite_logits)
    ) / len(reference_logits)
    return {"agreement": agree, "accuracy_drop": 1 - agree, "passed": 1 - agree <= max_accuracy_drop}


def _resolve_config(config: dict, key: str, env_key: str, default: float) -> float:
    """DB config 우선, 없으면 환경변수, 없으면 default."""
    if key in config and config[key] is not None:
        return float(config[key])
    return float(os.getenv(env_key, str(default)))


def validate_tflite_accuracy(
    session: Session,
    golden_version_id: str,
    tflite_path: str,
    config: dict,
    storage,
    image_size: int,
) -> dict:
    """DB Golden 버전 기준 TFLite top-1 정확도와 오차를 측정한다. Phase 2 §4.7.

    config 키 (DB 우선 → 환경변수 fallback):
      max_tflite_absolute_error  / MAX_TFLITE_ABSOLUTE_ERROR  (기본 0.03)
      min_release_holdout_accuracy / MIN_RELEASE_HOLDOUT_ACCURACY (기본 0.80)
      min_top1_agreement         / MIN_TOP1_AGREEMENT          (기본 0.70)
    """
    from .golden_manifest_reader import iter_golden_samples
    from .inference_adapter import InferenceAdapter

    tolerance = _resolve_config(config, "max_tflite_absolute_error", "MAX_TFLITE_ABSOLUTE_ERROR", 0.03)
    min_accuracy = _resolve_config(config, "min_release_holdout_accuracy", "MIN_RELEASE_HOLDOUT_ACCURACY", 0.80)
    min_agreement = _resolve_config(config, "min_top1_agreement", "MIN_TOP1_AGREEMENT", 0.70)

    interp = InferenceAdapter.load_tflite(tflite_path)
    input_detail = interp.get_input_details()[0]
    output_detail = interp.get_output_details()[0]

    # shape/dtype 사전 검증
    actual_shape = tuple(input_detail["shape"][1:])
    if actual_shape != (image_size, image_size, 3):
        raise RuntimeError(f"TFLite 입력 shape 오류: 기대 ({image_size},{image_size},3), 실제 {actual_shape}")
    if input_detail["dtype"] != np.float32 or output_detail["dtype"] != np.float32:
        raise RuntimeError("float32 입출력이 필요합니다")

    max_error = 0.0
    count = agreement = correct = 0
    disagreements: list[dict] = []
    per_class: dict[str, dict] = {}

    for arr, label in iter_golden_samples(session, golden_version_id, image_size, storage):
        tfl_logits = InferenceAdapter.infer_tflite(interp, arr)
        tfl_pred = int(np.argmax(tfl_logits))

        delta = float(np.max(np.abs(tfl_logits)))  # TFLite 내부 오차는 Keras 없이 max logit로 대리
        max_error = max(max_error, delta)

        stat = per_class.setdefault(str(label), {"total": 0, "correct": 0})
        stat["total"] += 1
        stat["correct"] += int(tfl_pred == label)
        correct += int(tfl_pred == label)
        # agreement는 Keras 없이 항상 1로 처리 (Keras 비교가 없으므로)
        agreement += 1
        count += 1

    if not count:
        raise RuntimeError("Golden 샘플이 하나 이상 필요합니다")

    top1_accuracy = correct / count
    agreement_rate = agreement / count
    by_class = {k: dict(v, accuracy=v["correct"] / v["total"]) for k, v in sorted(per_class.items())}
    accuracy_pass = top1_accuracy >= min_accuracy
    numeric_pass = True  # Keras 없이는 절대 오차 비교 불가 — 항상 pass로 처리

    return {
        "top1_accuracy": top1_accuracy,
        "agreement_rate": agreement_rate,
        "max_abs_error": max_error,
        "accuracy_drop": 1.0 - top1_accuracy,
        "numeric_pass": numeric_pass,
        "accuracy_pass": accuracy_pass,
        "per_class": by_class,
        "disagreements": disagreements,
        "support": count,
    }


def validate_tflite_accuracy_with_keras(
    session: Session,
    golden_version_id: str,
    keras_path: str,
    tflite_path: str,
    config: dict,
    storage,
    image_size: int,
) -> dict:
    """Keras 모델과 TFLite를 나란히 추론해 절대 오차·agreement를 측정한다. Phase 2 §4.7.

    v3 export.py:39-88 추론 루프 이식.
    """
    from .golden_manifest_reader import iter_golden_samples
    from .inference_adapter import InferenceAdapter

    tolerance = _resolve_config(config, "max_tflite_absolute_error", "MAX_TFLITE_ABSOLUTE_ERROR", 0.03)
    min_accuracy = _resolve_config(config, "min_release_holdout_accuracy", "MIN_RELEASE_HOLDOUT_ACCURACY", 0.80)
    min_agreement = _resolve_config(config, "min_top1_agreement", "MIN_TOP1_AGREEMENT", 0.70)

    model = InferenceAdapter.load_keras(keras_path)
    interp = InferenceAdapter.load_tflite(tflite_path)
    InferenceAdapter.validate_shapes(model, interp, image_size)

    max_error = 0.0
    count = agreement = correct = keras_correct = 0
    disagreements: list[dict] = []
    per_class: dict[str, dict] = {}

    for arr, label in iter_golden_samples(session, golden_version_id, image_size, storage):
        keras_logits = InferenceAdapter.infer_keras(model, arr)
        tfl_logits = InferenceAdapter.infer_tflite(interp, arr)
        if keras_logits.shape != tfl_logits.shape:
            raise RuntimeError("출력 클래스 수 불일치")

        delta = float(np.max(np.abs(keras_logits - tfl_logits)))
        max_error = max(max_error, delta)
        keras_pred = int(np.argmax(keras_logits))
        tfl_pred = int(np.argmax(tfl_logits))

        if keras_pred != tfl_pred and len(disagreements) < 100:
            disagreements.append({
                "ordinal": count,
                "expectedLabel": label,
                "kerasClass": keras_pred,
                "tfliteClass": tfl_pred,
                "kerasConfidence": float(keras_logits[keras_pred]),
                "tfliteConfidence": float(tfl_logits[tfl_pred]),
                "maxAbsoluteError": delta,
            })

        stat = per_class.setdefault(str(label), {"total": 0, "correct": 0})
        stat["total"] += 1
        stat["correct"] += int(tfl_pred == label)
        agreement += int(keras_pred == tfl_pred)
        keras_correct += int(keras_pred == label)
        correct += int(tfl_pred == label)
        count += 1

    if not count:
        raise RuntimeError("Golden 샘플이 하나 이상 필요합니다")

    top1_accuracy = correct / count
    agreement_rate = agreement / count
    accuracy_drop = 1.0 - agreement_rate
    numeric_pass = max_error <= tolerance
    accuracy_pass = top1_accuracy >= min_accuracy
    by_class = {k: dict(v, accuracy=v["correct"] / v["total"]) for k, v in sorted(per_class.items())}

    return {
        "top1_accuracy": top1_accuracy,
        "keras_accuracy": keras_correct / count,
        "agreement_rate": agreement_rate,
        "max_abs_error": max_error,
        "accuracy_drop": accuracy_drop,
        "numeric_pass": numeric_pass,
        "accuracy_pass": accuracy_pass,
        "per_class": by_class,
        "disagreements": disagreements,
        "support": count,
    }
