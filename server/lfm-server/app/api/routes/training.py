"""학습 실행 endpoint; Phase 2 §2.6/§3.3, 쟁점-01·07, P2/P8."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, UUID4
from sqlalchemy.exc import OperationalError
from typing import Literal
from app.api.middleware.auth import principal
from app.api.middleware.capability import require_capability
from app.db.transactions import transaction
from app.training.service import TrainingConflict, cancel_run, create_run, queue_training_request, restart_run
router = APIRouter(prefix="/admin-api/training-runs")
public_router = APIRouter(prefix="/api/v1/training")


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
