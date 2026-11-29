"""간단 capability 검사; Phase 2 §2.6/§9.1, P2/P8."""
from fastapi import HTTPException

def require_capability(principal_id: str, capability: str, services: dict) -> None:
    """설정된 resolver를 사용하고 resolver가 없으면 거부한다."""
    resolver = services.get("capability_resolver")
    if resolver is None or not resolver(principal_id, capability): raise HTTPException(403, "capability denied")
