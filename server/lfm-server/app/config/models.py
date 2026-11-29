"""?? ????? ??? ??; Phase 2 ?3.3, P2."""
from dataclasses import dataclass
from datetime import datetime
from typing import Any

@dataclass(frozen=True)
class DynamicConfigEntry:
    entry_id: str
    namespace: str
    key: str
    value: Any
    value_type: str

@dataclass(frozen=True)
class DynamicConfigVersion:
    version_id: str
    namespace: str
    version_no: int
    base_version_id: str | None
    state: str
    content_hash: str
    published_at: datetime | None
    entries: tuple[DynamicConfigEntry, ...] = ()
