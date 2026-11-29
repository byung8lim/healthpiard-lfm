"""Float32 원본과 TFLite 결과 대조; Phase 2 §4.7, P1."""
def validate_float32_conversion(reference_logits:list[list[float]],tflite_logits:list[list[float]],max_accuracy_drop:float=0.03)->dict:
    """고정 Golden logits에서 top-1 일치율 하락을 계산한다. Phase 2 §4.7."""
    if len(reference_logits)!=len(tflite_logits): raise ValueError("평가 표본 수가 다릅니다")
    if not reference_logits: return {"agreement":None,"accuracy_drop":None,"passed":False,"reason":"empty_golden_set"}
    if any(not a or not b or len(a)!=len(b) for a,b in zip(reference_logits,tflite_logits)):
        raise ValueError("logit 길이가 비어 있거나 서로 다릅니다")
    agree=sum(max(range(len(a)),key=a.__getitem__)==max(range(len(b)),key=b.__getitem__) for a,b in zip(reference_logits,tflite_logits))/len(reference_logits)
    return {"agreement":agree,"accuracy_drop":1-agree,"passed":1-agree<=max_accuracy_drop}
