"""간단 Bearer 토큰 principal 추출; Phase 2 §2.6/§9.1, P8."""
import os
from fastapi import Header, HTTPException

def principal(authorization: str | None = Header(default=None)) -> str:
    """환경 토큰을 검증하고 테스트 principal을 반환한다."""
    expected = os.environ.get("BEARER_TOKEN")
    if not expected: raise HTTPException(503, "authentication is not configured")
    if not authorization or not authorization.startswith("Bearer ") or authorization[7:] != expected:
        raise HTTPException(401, "invalid bearer token")
    return "test-principal"
