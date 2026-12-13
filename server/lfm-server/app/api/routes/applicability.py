"""feeder release applicability API; Phase 2 §2.6/§9.5, 쟁점-05, P1/P2."""
from fastapi import APIRouter, Header, HTTPException, Request, Response
from sqlalchemy.exc import OperationalError
from app.db.transactions import transaction
from app.release.service import get_applicability
router = APIRouter()
@router.get("/api/v1/releases/{release_id}/applicability")
def applicability(release_id: str, request: Request, response: Response, device_cert_id: str, if_none_match: str | None = Header(default=None)):
    """minimal DTO와 policy 기반 ETag를 반환한다."""
    services = request.app.state.services
    try:
        if (engine := services.get("engine")) is not None:
            with transaction(engine) as session:
                result = get_applicability(session, release_id, device_cert_id)
        elif (session := services.get("session")) is not None:
            result = get_applicability(session, release_id, device_cert_id)
        else:
            raise HTTPException(503, "database service unavailable")
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    except OperationalError as exc:
        raise HTTPException(503, "database service unavailable") from exc
    response.headers["ETag"] = result["etag"]
    if if_none_match == result["etag"]: return Response(status_code=304, headers={"ETag": result["etag"]})
    return result
