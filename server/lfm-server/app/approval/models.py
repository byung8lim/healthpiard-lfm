"""?? ??? ??; Phase 2 ?3.3, P2/P4/P6/P8."""
from dataclasses import dataclass
from datetime import datetime
from typing import Any
@dataclass(frozen=True)
class ApprovalEvent:
    approval_event_id: str; approval_type: str; subject_type: str; subject_id: str; actor_id: str; decision: str; reason: str; evidence_refs: list[dict[str,Any]]; created_at: datetime | None = None
