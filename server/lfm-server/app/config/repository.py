"""SQLAlchemy repository for namespace config; Phase 2 ?3.3, P2."""
from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.orm import Session
from .models import DynamicConfigEntry, DynamicConfigVersion

class ConfigConflict(RuntimeError):
    """Raised when the caller's base version is stale."""

class ConfigRepository:
    def __init__(self, session: Session) -> None: self.session = session
    def latest(self, namespace: str) -> DynamicConfigVersion | None:
        row = self.session.execute(text("SELECT * FROM dynamic_config_version WHERE namespace=:n AND state='published' ORDER BY version_no DESC LIMIT 1"), {"n":namespace}).mappings().first()
        return self._version(row) if row else None
    def entries(self, version_id: str) -> tuple[DynamicConfigEntry, ...]:
        rows=self.session.execute(text("SELECT * FROM dynamic_config_entry WHERE version_id=:v ORDER BY `key`"),{"v":version_id}).mappings()
        import json
        return tuple(DynamicConfigEntry(row['entry_id'],row['namespace'],row['key'],json.loads(row['value_json']) if isinstance(row['value_json'],str) else row['value_json'],row['type']) for row in rows)
    def history(self, namespace: str | None) -> list[DynamicConfigVersion]:
        rows = self.session.execute(text("""
            SELECT * FROM dynamic_config_version
            WHERE :namespace IS NULL OR namespace=:namespace
            ORDER BY created_at DESC, namespace, version_no DESC
            LIMIT 100
        """), {"namespace": namespace}).mappings()
        return [self._version(row) for row in rows]
    def publish(self, namespace: str, base_version_id: str | None, version_id: str, version_no: int, content_hash: str, entries: tuple[DynamicConfigEntry,...]) -> DynamicConfigVersion:
        current=self.latest(namespace)
        if (current.version_id if current else None) != base_version_id: raise ConfigConflict("base_version_id is stale")
        now=datetime.now(timezone.utc).replace(tzinfo=None)
        self.session.execute(text("INSERT INTO dynamic_config_version(version_id,namespace,version_no,base_version_id,state,content_hash,published_at) VALUES(:id,:n,:no,:base,'published',:hash,:at)"),{"id":version_id,"n":namespace,"no":version_no,"base":base_version_id,"hash":content_hash,"at":now})
        import json
        for e in entries:
            self.session.execute(text("INSERT INTO dynamic_config_entry(entry_id,namespace,`key`,value_json,type,version_id) VALUES(:id,:n,:k,:v,:t,:version)"),{"id":e.entry_id,"n":namespace,"k":e.key,"v":json.dumps(e.value,separators=(',',':')),"t":e.value_type,"version":version_id})
        return DynamicConfigVersion(version_id,namespace,version_no,base_version_id,'published',content_hash,now,entries)
    def rollback(self, namespace: str, target_version_id: str, new_version_id: str, entry_ids: tuple[str,...]) -> DynamicConfigVersion:
        target=self.session.execute(text("SELECT * FROM dynamic_config_version WHERE version_id=:id AND namespace=:n"),{"id":target_version_id,"n":namespace}).mappings().first()
        if not target: raise ValueError("rollback target not found in namespace")
        entries=self.entries(target_version_id); latest=self.latest(namespace)
        return self.publish(namespace,latest.version_id if latest else None,new_version_id,(latest.version_no if latest else 0)+1,target['content_hash'],tuple(DynamicConfigEntry(eid,namespace,e.key,e.value,e.value_type) for eid,e in zip(entry_ids,entries)))
    @staticmethod
    def _version(row: object) -> DynamicConfigVersion:
        return DynamicConfigVersion(row['version_id'],row['namespace'],row['version_no'],row['base_version_id'],row['state'],row['content_hash'],row['published_at'])
