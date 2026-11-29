"""Pipeline ?? ?? ??; Phase 2 ?2.1/?3.3, P8."""
from dataclasses import dataclass
from datetime import datetime
@dataclass(frozen=True)
class LedgerEntry:
 ledger_id:str; run_id:str; entity_type:str; entity_id:str; from_state:str|None; to_state:str; actor_type:str; trigger:str; timestamp:datetime; idempotency_key:str|None; approval_event_id:str|None=None
