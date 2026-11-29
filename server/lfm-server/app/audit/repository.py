"""필드 피드백 접근 감사 저장소; Phase 2 §3.4, 쟁점-02."""
from datetime import datetime
from sqlalchemy import text
from sqlalchemy.orm import Session
from .models import FieldFeedbackAccessAudit


class AuditRepository:
    """INSERT 전용 감사 저장소로 레코드 변경을 노출하지 않는다."""
    def __init__(self, session: Session):
        self.session = session

    def insert(self, audit: FieldFeedbackAccessAudit) -> None:
        """감사 이벤트를 추가한다."""
        self.session.execute(text("INSERT INTO field_feedback_access_audit(audit_id,event_id,actor_id,action,access_outcome,denial_reason,effective_view,occurred_at,request_id,user_agent_hash,created_at) VALUES(:audit,:event,:actor,:action,:outcome,:reason,:view,:occurred,:request,:agent,:created)"), audit.model_dump())

    def get(self, audit_id: str) -> FieldFeedbackAccessAudit | None:
        """ID로 감사 이벤트를 조회한다."""
        row = self.session.execute(text("SELECT * FROM field_feedback_access_audit WHERE audit_id=:id"), {"id": audit_id}).mappings().first()
        return FieldFeedbackAccessAudit(**row) if row else None

    def purge_before(self, cutoff: datetime) -> int:
        """기준 시각 이전 감사 이벤트를 보존 정책에 따라 제거한다."""
        result = self.session.execute(text("DELETE FROM field_feedback_access_audit WHERE occurred_at<:cutoff"), {"cutoff": cutoff})
        return int(result.rowcount)
