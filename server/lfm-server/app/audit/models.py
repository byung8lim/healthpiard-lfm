"""감사 레코드 모델; Phase 2 §3.4, 쟁점-02, P8."""
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class FieldFeedbackAccessAudit(BaseModel):
    """필드 피드백 접근 로그의 11개 저장 필드."""
    model_config = ConfigDict(frozen=True)
    audit_id: str
    event_id: str | None = None
    actor_id: str | None = None
    action: str
    access_outcome: str
    denial_reason: str | None = None
    effective_view: str | None = None
    occurred_at: datetime
    request_id: str | None = Field(default=None, max_length=64)
    user_agent_hash: str | None = Field(default=None, min_length=64, max_length=64)
    created_at: datetime
