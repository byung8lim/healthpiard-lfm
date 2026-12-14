"""격리 범위 대량 승인 API; Phase 2 §2.6/§9.3, 쟁점-03, P6."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from app.api.middleware.capability import capability_principal, require_capability
from app.isolation.bulk_approval import BulkApprovalService, ConflictError
router=APIRouter(prefix="/admin-api/isolation")
class BulkApprovalRequest(BaseModel): mode:str; payload:dict; reason:str; idempotency_key:str
@router.post("/bulk-approvals")
def bulk_approval(body:BulkApprovalRequest,request:Request,actor:str=Depends(capability_principal)):
    require_capability(actor, "isolation:approve", request.app.state.services)
    body.payload.setdefault("actor_id",actor)
    try:return BulkApprovalService(request.app.state.services["session"]).create(body.mode,body.payload,body.reason,body.idempotency_key)
    except ConflictError as exc:raise HTTPException(409,str(exc)) from exc
    except (ValueError,KeyError) as exc:raise HTTPException(400,str(exc)) from exc
