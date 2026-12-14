"""역할 서비스 resolver를 통한 capability 검사."""
from fastapi import Header, HTTPException, Request

from app.api.middleware.auth import principal


def capability_principal(request: Request, authorization: str | None = Header(default=None)) -> str:
    if not authorization:
        raise HTTPException(403, "capability denied")
    try:
        return principal(request, authorization)
    except HTTPException as exc:
        if exc.status_code == 401:
            raise HTTPException(403, "capability denied") from exc
        raise

def require_capability(principal_id: str, capability: str, services: dict, scope: dict | None = None) -> None:
    """운영자에게 capability가 없으면 요청을 거부한다."""
    resolver = services.get("capability_resolver")
    if resolver is None or not resolver(principal_id, capability, scope):
        raise HTTPException(403, "capability denied")
