"""?? ??? ?? ?? ??; Phase 2 ?3.1, P6."""
from dataclasses import dataclass
from datetime import datetime
@dataclass(frozen=True)
class IsolationImage:
 isolation_id:str; image_id:str; reason_code:str; state:str; source_event_id:str|None=None; reuse_approval_id:str|None=None
@dataclass(frozen=True)
class IsolationAccessControl:
 access_id:str; isolation_id:str; principal_id:str; purpose:str; scope_hash:str; expires_at:datetime; approval_event_id:str
