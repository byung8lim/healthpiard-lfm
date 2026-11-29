"""자동 사전학습 cycle 모델; Phase 2 §3.3, 쟁점-04, P5/P8."""
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class AutoPretrainCycle(BaseModel):
    """cycle 상태와 신규 상태 관리 필드를 표현한다."""
    model_config = ConfigDict(frozen=True)
    cycle_id: str
    target_classes: list[str]
    quality_target: float = Field(ge=0, le=1)
    max_iterations: int = Field(ge=1)
    started_at: datetime
    finished_at: datetime | None = None
    state: str = "active"
    state_version: int = 0
    state_changed_at: datetime
    state_changed_by: str | None = None
    active_phase: str | None = None
    pause_reason: str | None = None
    completion_reason: str | None = None
    failure_reason: str | None = None
    cancellation_reason: str | None = None
    waiting_since: datetime | None = None
    waiting_for_approval_event_id: str | None = None
    last_progress_at: datetime
