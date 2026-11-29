"""전처리 계약 해시·필수 키 검증; Phase 2 §4.5, P1."""
import hashlib,json
def validate_contract(spec:dict,expected_hash:str)->dict:
    """계약 JSON의 canonical 해시와 입력 크기·색상·정규화 항목을 확인한다. Phase 2 §4.5."""
    digest=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    required={"input_size","color_space","normalization"}; missing=sorted(required-set(spec))
    return {"valid":digest==expected_hash and not missing,"actual_hash":digest,"missing_fields":missing}
