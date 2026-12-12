"""Golden 평가 입력·결과 검증; Phase 2 §4.1, P1/P2."""
def evaluate_golden(predictions:list[tuple[str,str]])->dict:
    """정답·예측 표본의 전체 및 클래스별 점수를 낸다. Phase 2 §4.1."""
    from .confusion_matrix import collect_confusion_matrix,class_metrics
    entries=collect_confusion_matrix(predictions,"golden","release","golden")
    metrics=class_metrics(entries); total=len(predictions); correct=sum(t==p for t,p in predictions)
    return {"top1":correct/total if total else None,"support":total,"per_class":metrics,"confusion_matrix":entries}
