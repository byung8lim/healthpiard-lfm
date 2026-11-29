"""Atomic namespace publishing; Phase 2 ?2.6/?3.3, P2."""
import hashlib, json
from uuid import uuid4
from sqlalchemy.orm import Session
from .models import DynamicConfigEntry, DynamicConfigVersion
from .repository import ConfigRepository

def publish_namespace(session: Session, namespace: str, base_version_id: str | None, values: dict[str, tuple[object,str]]) -> DynamicConfigVersion:
    """??? ???? namespace ??? ?? ???? ????."""
    normalized={k:v[0] for k,v in sorted(values.items())}
    digest=hashlib.sha256(json.dumps(normalized,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    repo=ConfigRepository(session); latest=repo.latest(namespace)
    if (latest.version_id if latest else None) != base_version_id:
        from .repository import ConfigConflict
        raise ConfigConflict("base_version_id is stale")
    version=repo.publish(namespace,base_version_id,str(uuid4()),(latest.version_no if latest else 0)+1,digest,tuple(DynamicConfigEntry(str(uuid4()),namespace,k,v,t) for k,(v,t) in sorted(values.items())))
    return version

def rollback_namespace(session: Session, namespace: str, target_version_id: str) -> DynamicConfigVersion:
    """?? ??? ?? ? ???? ??? ????; ?? ??? ????."""
    repo=ConfigRepository(session); target=repo.entries(target_version_id)
    return repo.rollback(namespace,target_version_id,str(uuid4()),tuple(str(uuid4()) for _ in target))
