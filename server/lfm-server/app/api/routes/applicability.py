"""feeder release applicability API; Phase 2 §2.6/§9.5, 쟁점-05, P1/P2."""
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from app.api.middleware.capability import require_capability
from app.release.service import get_applicability
router = APIRouter()
@router.get(
    "/api/v1/releases/{release_id}/applicability",
    dependencies=[Depends(require_capability("release.applicability.view"))],
)
def applicability(release_id: str, request: Request, response: Response, device_cert_id: str, if_none_match: str | None = Header(default=None)):
    """minimal DTO와 policy 기반 ETag를 반환한다."""
    session = request.app.state.services.get("session")
    if session is None: raise HTTPException(503, "database service unavailable")
    try: result = get_applicability(session, release_id, device_cert_id)
    except ValueError as exc: raise HTTPException(404, str(exc)) from exc
    response.headers["ETag"] = result["etag"]
    if if_none_match == result["etag"]: return Response(status_code=304, headers={"ETag": result["etag"]})
    return result
