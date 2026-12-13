"""전처리 계약 해시·필수 키 검증; Phase 2 §4.5, P1."""
import hashlib
import json


def validate_contract(spec: dict, expected_hash: str) -> dict:
    """계약 JSON의 canonical 해시와 입력 크기·색상·정규화 항목을 확인한다. Phase 2 §4.5."""
    if not isinstance(spec, dict):
        raise ValueError("preprocessing contract must be a JSON object")
    digest = hashlib.sha256(json.dumps(
        spec, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()).hexdigest()
    required = {"input_size", "color_space", "normalization"}
    missing = sorted(required - spec.keys())
    return {"valid": digest == expected_hash and not missing,
            "actual_hash": digest, "missing_fields": missing}


def input_dimensions(spec: dict) -> tuple[int, int]:
    size = spec.get("input_size")
    dimensions = (size, size) if type(size) is int else size
    if (not isinstance(dimensions, (list, tuple)) or len(dimensions) != 2
            or any(type(value) is not int or value < 1 for value in dimensions)):
        raise ValueError("input_size must specify positive integer dimensions")
    if spec.get("color_space") != "RGB" or spec.get("normalization") not in ("0-1", "zero_one"):
        raise ValueError("unsupported Golden preprocessing contract")
    return tuple(dimensions)


def verify_contract_match(spec: dict, stored_hash: str, golden_hash: str) -> None:
    """Verify the stored specification and its binding to the Golden dataset."""
    if not validate_contract(spec, stored_hash)["valid"] or stored_hash != golden_hash:
        raise ValueError("preprocessing contract checksum mismatch")
    input_dimensions(spec)
