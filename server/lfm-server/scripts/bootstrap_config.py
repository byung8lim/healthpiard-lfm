"""기본값을 namespace 단위로 멱등 발행한다; Phase 2 §2.6/§9.1, P2."""
from collections import defaultdict
from sqlalchemy.orm import Session
from app.config.defaults import CYCLE1_DEFAULT_KEYS, CYCLE2_DEFAULT_KEYS, CYCLE2_DOMAIN_KEYS, CYCLE6_WORKER_KEYS, PIPELINE_QUALITY_KEYS
from app.config.repository import ConfigRepository
from app.config.service import publish_namespace

def bootstrap_config(session: Session) -> dict[str, str]:
    """미발행 namespace만 발행하고 기존 namespace는 건너뛴다."""
    grouped = defaultdict(dict)
    for item in (*CYCLE1_DEFAULT_KEYS, *CYCLE2_DEFAULT_KEYS, *CYCLE2_DOMAIN_KEYS, *CYCLE6_WORKER_KEYS, *PIPELINE_QUALITY_KEYS):
        grouped[item["namespace"]][item["key_name"]] = (item["default"], item["type"])
    repo = ConfigRepository(session); result = {}
    for namespace, values in sorted(grouped.items()):
        current = repo.latest(namespace)
        if current:
            result[namespace] = current.version_id
            continue
        version = publish_namespace(session, namespace, None, values)
        result[namespace] = version.version_id
    return result

if __name__ == "__main__":
    from app.db.session import create_db_engine
    from sqlalchemy.orm import Session as OrmSession
    with OrmSession(create_db_engine()) as db:
        bootstrap_config(db); db.commit()
