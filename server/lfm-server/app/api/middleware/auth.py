"""Bearer 세션에서 인증된 운영자 principal을 추출한다."""
import os
from fastapi import Header, HTTPException, Request

def principal(request: Request, authorization: str | None = Header(default=None)) -> str:
    """세션 저장소에서 bearer 토큰을 검증한다."""
    if not authorization or not authorization.startswith("Bearer ") or not authorization[7:].strip():
        raise HTTPException(401, "invalid bearer token")
    token = authorization[7:]
    verifier = request.app.state.services.get("verify_token")
    if verifier:
        operator_id = verifier(token)
        if not operator_id: raise HTTPException(401, "invalid bearer token")
        return operator_id
    # 선택적 기존 개발 토큰 호환 경로
    expected = os.environ.get("BEARER_TOKEN")
    if not expected: raise HTTPException(503, "authentication is not configured")
    if token != expected: raise HTTPException(401, "invalid bearer token")
    return "test-principal"
