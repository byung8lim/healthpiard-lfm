"""Golden 후보 및 버전 API; Phase 2 §2.6/§9.6, 쟁점-06, P1."""
from fastapi import APIRouter, HTTPException, Request, Depends, status
from pydantic import BaseModel
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.db.transactions import transaction
from app.golden import service
router=APIRouter(prefix="/admin-api/golden-sets")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


@router.get("")
def list_golden_sets(request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT golden_version_id, version_no, state, creation_mode,"
            " derived_from_snapshot_id, source_manifest_hash, created_at"
            " FROM golden_set_version ORDER BY version_no DESC LIMIT 100"
        )).mappings().all()
        return {"items": [dict(r) for r in rows]}


@router.get("/{golden_version_id}")
def get_golden_set(golden_version_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT golden_version_id, version_no, state, creation_mode,"
            " derived_from_snapshot_id, source_manifest_hash, created_at"
            " FROM golden_set_version WHERE golden_version_id = :gid"
        ), {"gid": golden_version_id}).mappings().first()
        if not row:
            raise HTTPException(404, "golden set not found")
        d = dict(row)
        items = session.execute(text(
            "SELECT golden_item_id, image_id, assignment_id, label_verification_state"
            " FROM golden_set_item WHERE golden_version_id = :gid LIMIT 500"
        ), {"gid": golden_version_id}).mappings().all()
        d["item_count"] = len(items)
        return d
class CandidateRequest(BaseModel): class_version_id:str; image_ids:list[str]
class VersionRequest(BaseModel): candidate_ids:list[str]; reason:str; idempotency_key:str
class BootstrapRequest(BaseModel): snapshot_id:str; development_exposure_status:str
@router.post("/candidates")
def candidates(body:CandidateRequest,request:Request,actor:str=Depends(principal)):
    try:return {"candidate_ids":service.add_candidate(request.app.state.services["session"],body.class_version_id,body.image_ids,actor)}
    except ValueError as exc:raise HTTPException(400,str(exc)) from exc
@router.post("/versions")
def versions(body:VersionRequest,request:Request,actor:str=Depends(principal)):
    approver=request.app.state.services.get("approver_resolver",lambda _actor: _actor)(actor)
    try:return {"golden_version_id":service.publish_version(request.app.state.services["session"],body.candidate_ids,body.reason,approver,body.idempotency_key)}
    except ValueError as exc:raise HTTPException(400,str(exc)) from exc
@router.post("/bootstrap-from-hold-out-split", status_code=status.HTTP_201_CREATED)
def bootstrap(body:BootstrapRequest,request:Request,actor:str=Depends(principal)):
    try:return {"golden_version_id":service.bootstrap_from_hold_out_split(request.app.state.services["session"],body.snapshot_id,body.development_exposure_status,actor)}
    except LookupError as exc:raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
