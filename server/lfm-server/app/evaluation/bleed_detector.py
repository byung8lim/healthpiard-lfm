"""수식 A FP 전파율 Bleed 후보; Phase 1 §5/§9.3, Phase 2 §4.3, P3/P4."""
from collections import defaultdict
import json
from uuid import uuid4
from sqlalchemy import text
from ..config.repository import ConfigRepository
from .models import BleedCandidate,ConfusionMatrixEntry
from .repository import EvaluationRepository


def detect_bleed(confusion_matrix, *, fp_ratio_threshold=0.15, min_sample_count=10):
    """Score false positives as a share of predictions for the target class."""
    incoming = defaultdict(dict)
    support = defaultdict(int)
    for entry in confusion_matrix:
        truth = entry.true_class_version_id
        predicted = entry.predicted_class_version_id
        support[truth] += entry.count
        incoming[predicted][truth] = incoming[predicted].get(truth, 0) + entry.count

    candidates = []
    for target, counts in sorted(incoming.items()):
        total = sum(counts.values())
        if support[target] < min_sample_count or not total:
            continue
        contributors = sorted(
            truth for truth, count in counts.items()
            if truth != target and count / total > fp_ratio_threshold
        )
        if len(contributors) >= 2:
            candidates.append(BleedCandidate(
                candidate_id=str(uuid4()), evaluation_id=confusion_matrix[0].evaluation_id,
                class_version_id=target, formula_version="FP-predicted-v1",
                score_f=sum(counts[truth] for truth in contributors) / total,
                contributing_classes=contributors,
            ))
    return candidates


def record_bleed_candidates(session, evaluation_id):
    """Persist candidates once per completed evaluation, preserving decisions on retry."""
    evaluation = session.execute(text("""
        SELECT status, evaluation_type FROM evaluation_run
        WHERE evaluation_id=:id FOR UPDATE
    """), {"id": evaluation_id}).mappings().first()
    if not evaluation or evaluation["status"] != "succeeded" or evaluation["evaluation_type"] != "golden":
        raise ValueError("a completed Golden evaluation is required")
    repository = ConfigRepository(session)
    version = repository.latest("bleed")
    values = {entry.key: entry.value for entry in repository.entries(version.version_id)} if version else {}
    matrix = [
        ConfusionMatrixEntry.model_validate(dict(row))
        for row in EvaluationRepository(session).matrix(evaluation_id)
    ]
    candidates = detect_bleed(
        matrix, fp_ratio_threshold=values.get("fp_ratio_threshold", 0.15),
        min_sample_count=values.get("min_sample_count", 10),
    )
    existing = set(session.execute(text("""
        SELECT class_version_id FROM bleed_candidate WHERE evaluation_id=:id
    """), {"id": evaluation_id}).scalars())
    for candidate in candidates:
        if candidate.class_version_id in existing:
            continue
        session.execute(text("""
            INSERT INTO bleed_candidate
                (candidate_id,evaluation_id,class_version_id,formula_version,score_f,
                 contributing_classes,operator_decision)
            VALUES (:id,:evaluation,:class_id,:formula,:score,:contributors,'pending')
        """), {
            "id": candidate.candidate_id, "evaluation": evaluation_id,
            "class_id": candidate.class_version_id, "formula": candidate.formula_version,
            "score": candidate.score_f, "contributors": json.dumps(candidate.contributing_classes),
        })
    return candidates
def compute_bleed_candidates(confusion_matrix:list[ConfusionMatrixEntry],tau_f:float=0.20,tau_pair:float=0.10,min_support:int=30)->list[BleedCandidate]:
    """다른 실제 클래스에서 유입되는 오분류율로 후보를 만든다. 지원 표본 부족은 보류한다. Phase 1 §5 수식 A, Phase 2 §4.3/§9.1."""
    counts=defaultdict(int); support=defaultdict(int); eval_ids=set()
    for e in confusion_matrix:
        counts[(e.true_class_version_id,e.predicted_class_version_id)]+=e.count
        support[e.true_class_version_id]+=e.count; eval_ids.add(e.evaluation_id)
    classes=sorted(set(support)|{p for _,p in counts}); result=[]
    for target in classes:
        incoming=sum(n for (truth,pred),n in counts.items() if pred==target and truth!=target)
        total=sum(n for (truth,_),n in counts.items() if truth!=target)
        score=incoming/total if total else 0.
        contributors=sorted(truth for truth in support if truth!=target and support[truth] and counts[(truth,target)]/support[truth]>=tau_pair)
        held="insufficient_support" if support[target]<min_support else None
        if held or (score>=tau_f and len(contributors)>=2):
            result.append(BleedCandidate(candidate_id=str(uuid4()),evaluation_id=sorted(eval_ids)[0] if eval_ids else "",class_version_id=target,score_f=score,contributing_classes=contributors,hold_reason=held))
    return result
