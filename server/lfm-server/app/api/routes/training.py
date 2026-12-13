"""학습 실행 endpoint; Phase 2 §2.6/§3.3, 쟁점-01·07, P2/P8."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, UUID4
from sqlalchemy.exc import OperationalError
from typing import Literal
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.api.middleware.capability import require_capability
from app.db.transactions import transaction
from app.training.service import TrainingConflict, cancel_run, create_run, queue_training_request, restart_run
router = APIRouter(prefix="/admin-api/training-runs")
public_router = APIRouter(prefix="/api/v1/training")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


@router.get("")
def list_training_runs(request: Request, status: str = "", actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        params: dict = {}
        where = "WHERE 1=1"
        if status:
            where += " AND status = :status"
            params["status"] = status
        rows = session.execute(text(
            "SELECT run_id, snapshot_id, status, phase_plan, trigger_reason,"
            " started_at, finished_at, failure_code, iteration_no"
            f" FROM training_run {where} ORDER BY started_at DESC LIMIT 100"
        ), params).mappings().all()
        return {"items": [dict(r) for r in rows]}


@router.get("/{run_id}")
def get_training_run(run_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT run_id, snapshot_id, config_version_id, status, phase_plan,"
            " trigger_reason, phase_statuses, started_at, finished_at, failure_code,"
            " iteration_no, model_artifact_hash, target_class_version_ids"
            " FROM training_run WHERE run_id = :rid"
        ), {"rid": run_id}).mappings().first()
        if not row:
            raise HTTPException(404, "training run not found")
        import json
        d = dict(row)
        for f in ("phase_statuses", "target_class_version_ids"):
            if isinstance(d.get(f), str):
                d[f] = json.loads(d[f])
        return d


def change_run(request, actor, run_id, capability, operation):
    services = request.app.state.services
    require_capability(actor, capability, services, {"run_id": run_id})
    engine = services.get("engine")
    if engine is None:
        raise HTTPException(503, "training database unavailable")
    try:
        with transaction(engine) as session:
            return operation(session, run_id, actor)
    except LookupError as exc:
        raise HTTPException(404, "training run unavailable") from exc
    except TrainingConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except OperationalError as exc:
        raise HTTPException(503, "training database unavailable") from exc


@public_router.post("/{run_id}/cancel")
def cancel_training(run_id: UUID4, request: Request, actor: str = Depends(principal)):
    change_run(request, actor, str(run_id), "training.cancel", cancel_run)
    return {"run_id": str(run_id), "status": "failed", "failure_code": "cancelled"}


@public_router.post("/{run_id}/restart", status_code=201)
def restart_training(run_id: UUID4, request: Request, actor: str = Depends(principal)):
    new_run_id = change_run(request, actor, str(run_id), "training.start", restart_run)
    return {"run_id": new_run_id, "status": "queued"}


class QueueTrainingRequest(BaseModel):
    snapshot_id: UUID4
    config_version_id: UUID4
    phase_plan: Literal["full_pretrain_then_integrate", "classifier_only_finetune"]
    trigger_reason: Literal["user_request"]


@public_router.post("", status_code=201)
def queue_training(body: QueueTrainingRequest, request: Request, actor: str = Depends(principal)):
    services = request.app.state.services
    require_capability(actor, "training.start", services, {"snapshot_id": str(body.snapshot_id)})
    engine = services.get("engine")
    if engine is None:
        raise HTTPException(503, "training database unavailable")
    try:
        with transaction(engine) as session:
            run_id = queue_training_request(
                session, str(body.snapshot_id), str(body.config_version_id), body.phase_plan, actor
            )
    except TrainingConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except OperationalError as exc:
        raise HTTPException(503, "training database unavailable") from exc
    return {"run_id": run_id, "status": "queued"}


class TrainingRequest(BaseModel):
    snapshot_id: str; config_version_id: str; phase_plan: str; trigger_reason: str
    target_class_version_ids: list[str]; seed: int = 42; idempotency_key: str
@router.post("")
def create_training(body: TrainingRequest, request: Request, actor: str = Depends(principal)):
    try:
        rid = create_run(request.app.state.services["session"], snapshot_id=body.snapshot_id, config_version_id=body.config_version_id, phase_plan=body.phase_plan, trigger_reason=body.trigger_reason, source_run_id=None, exclusion_approval_event_id=None, target_class_version_ids=body.target_class_version_ids, seed=body.seed, requested_by=actor, idempotency_key=body.idempotency_key)
        return {"run_id": rid}
    except (ValueError, KeyError) as exc: raise HTTPException(400, str(exc)) from exc
