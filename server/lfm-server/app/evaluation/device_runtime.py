"""인증 기기 평가 결과 비교; Phase 2 §4.4, P1."""
def compare_device_outputs(reference:list[float],observed:list[float],tolerance:float=1e-5)->dict:
    """출력 길이와 최대 절대 오차를 검사한다. Phase 2 §4.4."""
    if len(reference)!=len(observed): return {"compatible":False,"reason":"output_length_mismatch","max_abs_error":None}
    error=max((abs(a-b) for a,b in zip(reference,observed)),default=0.)
    return {"compatible":error<=tolerance,"reason":None if error<=tolerance else "output_tolerance_exceeded","max_abs_error":error}
