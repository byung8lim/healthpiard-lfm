"""피드백 CRUD와 접근 감사; Phase 2 §3.4/§9.2."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
class FeedbackRepository:
    """현장 이벤트 자료에 접근한다."""
    def __init__(self,session:Session): self.session=session
    def get(self,event_id:str, *, lock: bool = False):
        """이벤트를 조회한다."""
        query = "SELECT * FROM field_feedback_event WHERE event_id=:id"
        return self.session.execute(text(query + (" FOR UPDATE" if lock else "")),
                                    {"id":event_id}).mappings().first()
    def audit(self,event_id:str|None,actor_id:str|None,action:str,outcome:str,view:str|None,reason:str|None=None):
        """접근 결과를 감사 테이블에 남긴다. Phase 2 §9.2."""
        self.session.execute(text("INSERT INTO field_feedback_access_audit(audit_id,event_id,actor_id,action,access_outcome,denial_reason,effective_view,occurred_at,created_at) VALUES(UUID(),:event,:actor,:action,:outcome,:reason,:view,NOW(),NOW())"),{"event":event_id,"actor":actor_id,"action":action,"outcome":outcome,"reason":reason,"view":view})
