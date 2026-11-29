"""Cycle 저장소와 낙관적 잠금; Phase 2 §3.3/§4.8, 쟁점-04."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session


class ConflictError(RuntimeError):
    """state_version 충돌 (HTTP 409)."""


class CycleRepository:
    """cycle 생성 및 기대 버전 조건부 상태 갱신을 수행한다."""
    def __init__(self, session: Session):
        self.session = session

    def create(self, cycle: dict) -> None:
        """새 cycle을 저장한다."""
        self.session.execute(text("INSERT INTO auto_pretrain_cycle(cycle_id,target_classes,quality_target,max_iterations,started_at,state,state_version,state_changed_at,state_changed_by,active_phase,last_progress_at) VALUES(:id,:classes,:quality,:iterations,:now,'active',0,:now,:actor,'running_training',:now)"), {"id": cycle["cycle_id"], "classes": json.dumps(cycle["target_classes"]), "quality": cycle["quality_target"], "iterations": cycle["max_iterations"], "now": cycle["now"], "actor": cycle["actor_id"]})

    def transition(self, cycle_id: str, expected_version: int, values: dict) -> int:
        """기대 버전이 맞을 때만 원자적으로 상태와 버전을 갱신한다."""
        result = self.session.execute(text("UPDATE auto_pretrain_cycle SET state=:state,state_version=state_version+1,state_changed_at=:now,state_changed_by=:actor,active_phase=:phase,pause_reason=:pause,completion_reason=:completion,failure_reason=:failure,cancellation_reason=:cancel,waiting_since=:waiting,finished_at=:finished,last_progress_at=:now WHERE cycle_id=:id AND state_version=:version"), {**values, "id": cycle_id, "version": expected_version})
        if result.rowcount != 1:
            raise ConflictError("cycle state_version이 변경되었습니다")
        return expected_version + 1
