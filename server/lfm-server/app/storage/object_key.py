"""객체 키 규약; Phase 2 §3.1/§9.2, 쟁점-02, P6."""
import re

_HASH = re.compile(r"^[a-f0-9]{64}$")

def image(sha256: str) -> str:
    """이미지 해시 기반 콘텐츠 주소 키를 만든다."""
    if not _HASH.fullmatch(sha256): raise ValueError("sha256 must be 64 lowercase hex characters")
    return f"objects/images/{sha256[:2]}/{sha256}"

def golden(release_id: str, event_id: str) -> str:
    """현장 검증 원본 키를 만든다."""
    return _scoped("objects/golden", release_id, event_id)

def field_feedback(event_id: str, sha256: str) -> str:
    """EXIF 제거된 현장 이미지 키를 만든다."""
    if not _HASH.fullmatch(sha256): raise ValueError("sha256 must be 64 lowercase hex characters")
    return _scoped("objects/field-feedback-verification", event_id, sha256)

def _scoped(*parts: str) -> str:
    if any(not p or p in {".", ".."} or "/" in p or "\\" in p for p in parts): raise ValueError("invalid object key component")
    return "/".join(parts)
