"""Golden 평가 입력·결과 검증; Phase 2 §4.1, P1/P2."""
from uuid import uuid4

from sqlalchemy import text

from .repository import EvaluationRepository


def evaluate_golden(predictions:list[tuple[str,str]], *, class_ids=None)->dict:
    """정답·예측 표본의 전체 및 클래스별 점수를 낸다. Phase 2 §4.1."""
    from .confusion_matrix import collect_confusion_matrix,class_metrics
    if class_ids is not None:
        class_ids = tuple(class_ids)
        labels = set(class_ids)
        if len(labels) != len(class_ids) or any(
            truth not in labels or predicted not in labels for truth, predicted in predictions
        ):
            raise ValueError("Golden predictions do not match the model class map")
    entries=collect_confusion_matrix(predictions,"golden","release","golden",class_ids=class_ids)
    metrics=class_metrics(entries); total=len(predictions); correct=sum(t==p for t,p in predictions)
    return {"top1":correct/total if total else None,"support":total,"per_class":metrics,"confusion_matrix":entries}


def record_golden_predictions(session, evaluation_id, golden_version_id, predictions, class_ids):
    """Finish a Golden evaluation, writing its matrix and Bleed candidates together."""
    from .bleed_detector import record_bleed_candidates

    evaluation = session.execute(text("""
        SELECT status FROM evaluation_run
        WHERE evaluation_id=:id AND evaluation_type='golden' FOR UPDATE
    """), {"id": evaluation_id}).scalar()
    if evaluation not in {"queued", "running"} or not predictions or not class_ids:
        raise ValueError("an unfinished Golden evaluation and predictions are required")
    if not session.execute(text("""
        SELECT golden_version_id FROM golden_set_version WHERE golden_version_id=:id
    """), {"id": golden_version_id}).scalar():
        raise ValueError("Golden version was not found")
    result = evaluate_golden(predictions, class_ids=class_ids)
    repository = EvaluationRepository(session)
    for cell in result["confusion_matrix"]:
        repository.add_matrix({
            "id": str(uuid4()), "evaluation": evaluation_id, "scope_type": "release",
            "scope_id": golden_version_id, "true": cell.true_class_version_id,
            "predicted": cell.predicted_class_version_id, "count": cell.count, "sample": None,
        })
    session.execute(text("""
        UPDATE evaluation_run SET status='succeeded', finished_at=CURRENT_TIMESTAMP
        WHERE evaluation_id=:id
    """), {"id": evaluation_id})
    result["bleed_candidates"] = record_bleed_candidates(session, evaluation_id)
    return result
