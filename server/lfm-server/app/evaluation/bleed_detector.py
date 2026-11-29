"""수식 A FP 전파율 Bleed 후보; Phase 1 §5/§9.3, Phase 2 §4.3, P3/P4."""
from collections import defaultdict
from uuid import uuid4
from .models import BleedCandidate,ConfusionMatrixEntry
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
