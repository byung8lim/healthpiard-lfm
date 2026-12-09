"""Golden 평가 입력·결과 검증; Phase 2 §4.1, P1/P2."""
from __future__ import annotations
from sqlalchemy.orm import Session


def evaluate_golden(predictions: list[tuple[str, str]]) -> dict:
    """정답·예측 표본의 전체 및 클래스별 점수를 낸다. Phase 2 §4.1."""
    from .confusion_matrix import collect_confusion_matrix, class_metrics
    entries = collect_confusion_matrix(predictions, "golden", "release", "golden")
    metrics = class_metrics(entries)
    total = len(predictions)
    correct = sum(t == p for t, p in predictions)
    return {"top1": correct / total if total else None, "support": total, "per_class": metrics, "confusion_matrix": entries}


def run_golden_evaluation(
    session: Session,
    golden_version_id: str,
    tflite_path: str,
    config: dict,
    storage,
    image_size: int,
) -> dict:
    """Golden 버전 샘플로 TFLite 정확도를 측정하고 완전한 결과 dict를 반환한다. Phase 2 §4.1·§4.7."""
    from .tflite_validation import validate_tflite_accuracy
    return validate_tflite_accuracy(
        session=session,
        golden_version_id=golden_version_id,
        tflite_path=tflite_path,
        config=config,
        storage=storage,
        image_size=image_size,
    )


def run_golden_evaluation_with_keras(
    session: Session,
    golden_version_id: str,
    keras_path: str,
    tflite_path: str,
    config: dict,
    storage,
    image_size: int,
) -> dict:
    """Keras·TFLite 나란히 추론하여 절대 오차·agreement까지 측정한다. Phase 2 §4.7."""
    from .tflite_validation import validate_tflite_accuracy_with_keras
    return validate_tflite_accuracy_with_keras(
        session=session,
        golden_version_id=golden_version_id,
        keras_path=keras_path,
        tflite_path=tflite_path,
        config=config,
        storage=storage,
        image_size=image_size,
    )
