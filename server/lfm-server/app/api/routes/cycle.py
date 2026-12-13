"""자동 학습 cycle 제어 API; Phase 2 §2.6/§9.4, 쟁점-04, P5/P8."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
import json
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.db.transactions import transaction
from app.cycle.service import CycleService
router=APIRouter(prefix="/admin-api/cycles")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


@router.get("")
def list_cycles(request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT cycle_id, state, state_version, active_phase, quality_target,"
            " max_iterations, started_at, finished_at, state_changed_at"
            " FROM auto_pretrain_cycle ORDER BY started_at DESC LIMIT 100"
        )).mappings().all()
        return {"items": [dict(r) for r in rows]}


@router.get("/{cycle_id}")
def get_cycle(cycle_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT cycle_id, state, state_version, active_phase, quality_target,"
            " max_iterations, target_classes, started_at, finished_at, state_changed_at,"
            " pause_reason, completion_reason, failure_reason"
            " FROM auto_pretrain_cycle WHERE cycle_id = :cid"
        ), {"cid": cycle_id}).mappings().first()
        if not row:
            raise HTTPException(404, "cycle not found")
        d = dict(row)
        if isinstance(d.get("target_classes"), str):
            d["target_classes"] = json.loads(d["target_classes"])
        return d
class CycleChange(BaseModel): state_version: int; reason: str = "operator"
@router.post("/{cycle_id}/pause")
def pause(cycle_id:str, body:CycleChange, request:Request, actor:str=Depends(principal)):
    try:return {"state_version":CycleService(request.app.state.services["session"]).pause(cycle_id,actor,body.reason,body.state_version)}
    except (ValueError,LookupError) as exc:raise HTTPException(409,str(exc)) from exc
@router.post("/{cycle_id}/resume")
def resume(cycle_id:str, body:CycleChange, request:Request, actor:str=Depends(principal)):
    try:return {"state_version":CycleService(request.app.state.services["session"]).resume(cycle_id,actor,body.state_version)}
    except (ValueError,LookupError) as exc:raise HTTPException(409,str(exc)) from exc
@router.post("/{cycle_id}/abort")
def abort(cycle_id:str, body:CycleChange, request:Request, actor:str=Depends(principal)):
    try:return {"state_version":CycleService(request.app.state.services["session"]).abort(cycle_id,actor,"operator_aborted",body.state_version)}
    except (ValueError,LookupError) as exc:raise HTTPException(409,str(exc)) from exc
