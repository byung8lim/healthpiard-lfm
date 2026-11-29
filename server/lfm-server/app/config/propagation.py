"""Config ?? ?? ??; Phase 2 ?3.3, P2."""
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session

def record_binding(session: Session, version_id: str, consumer_type: str, published_at: datetime, bound_at: datetime | None = None) -> float:
    """consumer ??? ? published_at ?? ?? ?? ???? ???."""
    bound=bound_at or datetime.now(timezone.utc); seconds=max(0.0,(bound-published_at).total_seconds())
    session.execute(text("INSERT INTO config_version_propagation_sample(sample_id,version_id,consumer_type,bound_at,propagation_seconds) VALUES(:id,:v,:c,:b,:s)"),{"id":str(uuid4()),"v":version_id,"c":consumer_type,"b":bound,"s":seconds})
    return seconds
