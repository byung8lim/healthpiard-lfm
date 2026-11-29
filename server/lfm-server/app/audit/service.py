"""필드 피드백 접근 감사 서비스; Phase 2 §3.4, 쟁점-02."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from .models import FieldFeedbackAccessAudit
from .repository import AuditRepository


class AccessAuditService:
    """감사 이벤트를 기록하고 3일 초과 로그를 정리한다."""
    ACTIONS = {"for_verification", "full_view", "blind_verification_submit"}
    OUTCOMES = {"granted", "denied", "error"}
    DENIALS = {"unauthenticated", "forbidden_role", "verification_incomplete", "event_not_found", "policy_blocked"}
    VIEWS = {"blinded", "full", "none"}

    def __init__(self, repository: AuditRepository):
        self.repository = repository

    def record(self, event_id: str | None, actor_id: str | None, action: str, access_outcome: str, denial_reason: str | None = None, effective_view: str | None = None, request_id: str | None = None, user_agent_hash: str | None = None) -> str:
        """검증 결과와 응답 뷰를 감사 테이블에 기록한다."""
        if action not in self.ACTIONS or access_outcome not in self.OUTCOMES:
            raise ValueError("지원하지 않는 감사 action 또는 outcome입니다")
        if denial_reason is not None and denial_reason not in self.DENIALS:
            raise ValueError("지원하지 않는 denial_reason입니다")
        if effective_view is not None and effective_view not in self.VIEWS:
            raise ValueError("지원하지 않는 effective_view입니다")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        audit = FieldFeedbackAccessAudit(audit_id=str(uuid4()), event_id=event_id, actor_id=actor_id, action=action, access_outcome=access_outcome, denial_reason=denial_reason, effective_view=effective_view, occurred_at=now, request_id=request_id, user_agent_hash=user_agent_hash, created_at=now)
        self.repository.insert(audit)
        return audit.audit_id

    def purge_expired(self, retention_days: int = 3) -> int:
        """보존 기간보다 오래된 감사 로그를 삭제한다."""
        if retention_days < 1:
            raise ValueError("retention_days는 양수여야 합니다")
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=retention_days)
        return self.repository.purge_before(cutoff)
