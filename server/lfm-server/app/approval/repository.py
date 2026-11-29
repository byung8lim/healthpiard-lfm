"""Append-only ?? ???; Phase 2 ?3.3, ??."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
from .models import ApprovalEvent
class ApprovalRepository:
    def __init__(self,session:Session)->None:self.session=session
    def insert(self,event:ApprovalEvent)->None:
        self.session.execute(text("INSERT INTO approval_event(approval_event_id,approval_type,subject_type,subject_id,actor_id,decision,reason,evidence_refs) VALUES(:id,:type,:st,:sid,:actor,:decision,:reason,:refs)"),{"id":event.approval_event_id,"type":event.approval_type,"st":event.subject_type,"sid":event.subject_id,"actor":event.actor_id,"decision":event.decision,"reason":event.reason,"refs":json.dumps(event.evidence_refs)})
    def get(self,event_id:str)->ApprovalEvent|None:
        row=self.session.execute(text("SELECT * FROM approval_event WHERE approval_event_id=:id"),{"id":event_id}).mappings().first()
        if not row:return None
        return ApprovalEvent(row['approval_event_id'],row['approval_type'],row['subject_type'],row['subject_id'],row['actor_id'],row['decision'],row['reason'],row['evidence_refs'],row['created_at'])
    def update(self,*args:object,**kwargs:object)->None: raise PermissionError("approval ledger is append-only")
    def delete(self,*args:object,**kwargs:object)->None: raise PermissionError("approval ledger is append-only")
