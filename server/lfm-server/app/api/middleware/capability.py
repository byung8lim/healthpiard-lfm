"""capability 체크 FastAPI Depends 헬퍼; Phase 2 §2.6, P2/P8."""
from fastapi import HTTPException, Request, Depends
from app.api.middleware.auth import principal


def require_capability(capability: str):
    """주어진 capability를 보유한 운영자만 허용하는 FastAPI 의존성을 반환한다."""
    def _check(request: Request, actor: str = Depends(principal)) -> str:
        resolver = request.app.state.services.get("capability_resolver")
        if resolver is None:
            # capability 체계 미초기화 시 인증만으로 통과 (개발 환경)
            return actor
        if not resolver(actor, capability):
            raise HTTPException(403, f"capability '{capability}' required")
        return actor
    return _check
