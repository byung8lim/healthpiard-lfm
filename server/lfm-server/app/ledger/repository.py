"""INSERT-only pipeline ledger repository; Phase 2 ?3.3, P8."""
from sqlalchemy import text
from sqlalchemy.orm import Session
from .models import LedgerEntry
class LedgerRepository:
 def __init__(self,session:Session)->None:self.session=session
 def insert(self,e:LedgerEntry)->bool:
  if e.idempotency_key:
   existing=self.session.execute(text("SELECT ledger_id FROM pipeline_run_ledger WHERE run_id=:r AND idempotency_key=:k"),{"r":e.run_id,"k":e.idempotency_key}).first()
   if existing:return False
  self.session.execute(text("INSERT INTO pipeline_run_ledger(ledger_id,run_id,entity_type,entity_id,from_state,to_state,actor_type,trigger_name,occurred_at,idempotency_key,approval_event_id) VALUES(:id,:r,:et,:eid,:fs,:ts,:at,:tr,:time,:key,:approval)"),{"id":e.ledger_id,"r":e.run_id,"et":e.entity_type,"eid":e.entity_id,"fs":e.from_state,"ts":e.to_state,"at":e.actor_type,"tr":e.trigger,"time":e.timestamp,"key":e.idempotency_key,"approval":e.approval_event_id}); return True
 def by_run(self,run_id:str)->list[LedgerEntry]:
  rows=self.session.execute(text("SELECT * FROM pipeline_run_ledger WHERE run_id=:r ORDER BY occurred_at"),{"r":run_id}).mappings()
  return [LedgerEntry(x['ledger_id'],x['run_id'],x['entity_type'],x['entity_id'],x['from_state'],x['to_state'],x['actor_type'],x['trigger_name'],x['occurred_at'],x['idempotency_key'],x['approval_event_id']) for x in rows]
