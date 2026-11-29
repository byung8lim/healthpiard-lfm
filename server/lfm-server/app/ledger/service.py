"""Transition recording service; Phase 2 ?2.1, P8."""
from datetime import datetime,timezone
from uuid import uuid4
from .models import LedgerEntry
from .repository import LedgerRepository
ALLOWED_ACTORS={'user','service','system'}
def record_transition(repository:LedgerRepository,run_id:str,entity_type:str,entity_id:str,from_state:str|None,to_state:str,actor_type:str,trigger:str,idempotency_key:str|None,approval_event_id:str|None=None)->str:
 """??? ??? ???? ?? ??? ?? ?? ID? ????."""
 if not run_id or not entity_type or not entity_id or not to_state or not trigger: raise ValueError('transition fields are required')
 if actor_type not in ALLOWED_ACTORS: raise ValueError('invalid actor_type')
 entry=LedgerEntry(str(uuid4()),run_id,entity_type,entity_id,from_state,to_state,actor_type,trigger,datetime.now(timezone.utc).replace(tzinfo=None),idempotency_key,approval_event_id)
 if repository.insert(entry):return entry.ledger_id
 existing=repository.session.execute(__import__('sqlalchemy').text("SELECT ledger_id FROM pipeline_run_ledger WHERE run_id=:r AND idempotency_key=:k"),{'r':run_id,'k':idempotency_key}).scalar_one(); return str(existing)
