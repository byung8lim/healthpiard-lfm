"""자동 사전학습 cycle 서비스; Phase 2 §2.5/§3.3/§4.8, 쟁점-04."""
from datetime import datetime, timezone
import json
from uuid import uuid4
from sqlalchemy import text
from .repository import CycleRepository, ConflictError
from .state_machine import validate_transition


class CycleService:
    """cycle 생명주기 조작과 상태 전이 원장을 관리한다."""
    def __init__(self, session):
        self.session = session
        self.repository = CycleRepository(session)

    def create(self, target_classes: list[str], quality_target: float, max_iterations: int, actor_id: str) -> str:
        """활성 cycle을 생성한다."""
        if not target_classes or not 0 <= quality_target <= 1 or max_iterations < 1:
            raise ValueError("cycle 입력값이 유효하지 않습니다")
        cycle_id = str(uuid4())
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.repository.create({"cycle_id": cycle_id, "target_classes": target_classes, "quality_target": quality_target, "max_iterations": max_iterations, "now": now, "actor_id": actor_id})
        return cycle_id

    def _change(self, cycle_id: str, actor_id: str, expected_state_version: int, state: str, trigger_reason: str, **reasons) -> int:
        """상태를 낙관적 잠금으로 전이하고 ledger에 남긴다."""
        row = self.session.execute(text("SELECT state,active_phase FROM auto_pretrain_cycle WHERE cycle_id=:id"), {"id": cycle_id}).mappings().first()
        if not row:
            raise LookupError(cycle_id)
        phase = "running_training" if state == "active" else None
        validate_transition(row["state"], state, row["active_phase"], phase)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        values = {"state": state, "now": now, "actor": actor_id, "phase": phase, "pause": reasons.get("pause_reason"), "completion": reasons.get("completion_reason"), "failure": reasons.get("failure_reason"), "cancel": reasons.get("cancellation_reason"), "waiting": None, "finished": now if state in {"completed", "failed", "cancelled"} else None}
        new_version = self.repository.transition(cycle_id, expected_state_version, values)
        self.session.execute(text("INSERT INTO pipeline_run_ledger(ledger_id,run_id,entity_type,entity_id,from_state,to_state,event_type,trigger_reason,actor_type,trigger_name,occurred_at) VALUES(:ledger,:run,'auto_pretrain_cycle',:entity,:from,:to,'state_transition',:reason,'user',:trigger,:now)"), {"ledger": str(uuid4()), "run": cycle_id, "entity": cycle_id, "from": row["state"], "to": state, "reason": trigger_reason, "trigger": trigger_reason, "now": now})
        return new_version

    def pause(self, cycle_id: str, actor_id: str, reason: str, expected_state_version: int) -> int:
        """활성 cycle을 운영자 일시정지 상태로 전환한다."""
        if reason != "operator": raise ValueError("pause reason은 operator여야 합니다")
        return self._change(cycle_id, actor_id, expected_state_version, "paused", reason, pause_reason=reason)

    def resume(self, cycle_id: str, actor_id: str, expected_state_version: int) -> int:
        """일시정지 cycle을 학습 실행 상태로 재개한다."""
        return self._change(cycle_id, actor_id, expected_state_version, "active", "user_resume")

    def abort(self, cycle_id: str, actor_id: str, reason: str, expected_state_version: int) -> int:
        """활성 또는 일시정지 cycle을 취소한다."""
        if reason != "operator_aborted": raise ValueError("abort reason은 operator_aborted여야 합니다")
        return self._change(cycle_id, actor_id, expected_state_version, "cancelled", reason, cancellation_reason=reason)
