"""?? ?? ???; Phase 2 ?3.3, ??."""
from uuid import uuid4
from typing import Any
from .models import ApprovalEvent
from .repository import ApprovalRepository
def create_event(repository:ApprovalRepository,approval_type:str,subject_type:str,subject_id:str,actor_id:str,decision:str,reason:str,evidence_refs:list[dict[str,Any]])->str:
    """?? ?? ???? ???? ID? ????."""
    event=ApprovalEvent(str(uuid4()),approval_type,subject_type,subject_id,actor_id,decision,reason,evidence_refs); repository.insert(event); return event.approval_event_id
def get_event(repository:ApprovalRepository,event_id:str)->ApprovalEvent|None:
    """??? ID? ?? ??? ????."""
    return repository.get(event_id)
