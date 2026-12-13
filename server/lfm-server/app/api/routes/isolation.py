"""격리 범위 대량 승인 API; Phase 2 §2.6/§9.3, 쟁점-03, P6."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.db.transactions import transaction
from app.isolation.bulk_approval import BulkApprovalService, ConflictError
router=APIRouter(prefix="/admin-api/isolation")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


@router.get("")
def list_isolation(request: Request, state: str = "", actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        params: dict = {}
        where = "WHERE 1=1"
        if state:
            where += " AND ii.state = :state"
            params["state"] = state
        rows = session.execute(text(
            "SELECT ii.isolation_id, ii.image_id, ii.reason_code, ii.state, ii.created_at,"
            " io.sha256, io.source_type, io.mime_type"
            " FROM isolation_image ii"
            " JOIN image_object io ON io.image_id = ii.image_id"
            f" {where}"
            " ORDER BY ii.created_at DESC LIMIT 200"
        ), params).mappings().all()
        return {"items": [dict(r) for r in rows]}


@router.get("/{isolation_id}")
def get_isolation(isolation_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT ii.isolation_id, ii.image_id, ii.reason_code, ii.state,"
            " ii.source_event_id, ii.created_at,"
            " io.sha256, io.source_type, io.object_key, io.mime_type"
            " FROM isolation_image ii"
            " JOIN image_object io ON io.image_id = ii.image_id"
            " WHERE ii.isolation_id = :iid"
        ), {"iid": isolation_id}).mappings().first()
        if not row:
            raise HTTPException(404, "isolation record not found")
        return dict(row)
class BulkApprovalRequest(BaseModel): mode:str; payload:dict; reason:str; idempotency_key:str
@router.post("/bulk-approvals")
def bulk_approval(body:BulkApprovalRequest,request:Request,actor:str=Depends(principal)):
    body.payload.setdefault("actor_id",actor)
    try:return BulkApprovalService(request.app.state.services["session"]).create(body.mode,body.payload,body.reason,body.idempotency_key)
    except ConflictError as exc:raise HTTPException(409,str(exc)) from exc
    except (ValueError,KeyError) as exc:raise HTTPException(400,str(exc)) from exc
