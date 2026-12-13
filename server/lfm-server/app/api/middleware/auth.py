"""Bearer 세션에서 인증된 운영자 principal을 추출한다."""
import os
from fastapi import Header, HTTPException, Request

def principal(request: Request, authorization: str | None = Header(default=None)) -> str:
    """세션 저장소에서 bearer 토큰을 검증한다."""
    verifier = request.app.state.services.get("verify_token")
    if verifier:
        operator_id = verifier(authorization[7:]) if authorization and authorization.startswith("Bearer ") else None
        if not operator_id: raise HTTPException(401, "invalid bearer token")
        return operator_id
    # BEARER_TOKEN 미설정 시 개발 모드: 모든 요청 허용
    expected = os.environ.get("BEARER_TOKEN")
    if not expected:
        return authorization[7:] if authorization and authorization.startswith("Bearer ") else "dev-principal"
    if not authorization or not authorization.startswith("Bearer ") or authorization[7:] != expected: raise HTTPException(401, "invalid bearer token")
    return "test-principal"
