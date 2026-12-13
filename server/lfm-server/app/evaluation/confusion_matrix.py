"""혼동 행렬 집계·조회; Phase 2 §4.2, P3/P7."""
from collections import defaultdict
from .models import ConfusionMatrixEntry
def collect_confusion_matrix(pairs:list[tuple[str,str]],evaluation_id:str,scope_type:str,scope_id:str, *, class_ids=None)->list[ConfusionMatrixEntry]:
    """(정답,예측) 표본을 행렬 셀별로 집계한다. Phase 2 §4.2."""
    counts=defaultdict(int)
    if class_ids is not None:
        counts.update({(truth, pred): 0 for truth in class_ids for pred in class_ids})
    for truth,pred in pairs: counts[(truth,pred)]+=1
    return [ConfusionMatrixEntry(entry_id=f"{evaluation_id}:{t}:{p}",evaluation_id=evaluation_id,scope_type=scope_type,scope_id=scope_id,true_class_version_id=t,predicted_class_version_id=p,count=n) for (t,p),n in sorted(counts.items())]
def class_metrics(entries:list[ConfusionMatrixEntry])->dict[str,dict[str,float|int]]:
    """혼동 행렬에서 클래스별 precision·recall·F1을 계산한다. Phase 2 §4.2."""
    labels={e.true_class_version_id for e in entries}|{e.predicted_class_version_id for e in entries}; out={}
    for c in labels:
        tp=sum(e.count for e in entries if e.true_class_version_id==c and e.predicted_class_version_id==c)
        actual=sum(e.count for e in entries if e.true_class_version_id==c); predicted=sum(e.count for e in entries if e.predicted_class_version_id==c)
        p=tp/predicted if predicted else 0.; r=tp/actual if actual else 0.
        out[c]={"support":actual,"precision":p,"recall":r,"f1":2*p*r/(p+r) if p+r else 0.}
    return out
