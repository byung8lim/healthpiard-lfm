"""파이프라인 상태 이력 기록; Phase 2 §2.1/§3.3, P8."""
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import text

def record_state(session, run_id: str, entity_type: str, entity_id: str, from_state: str | None, to_state: str, trigger_reason: str, idempotency_key: str | None = None) -> str:
    """단계 전이를 공통 ledger에 멱등 기록한다."""
    if idempotency_key:
        existing = session.execute(text("SELECT ledger_id FROM pipeline_run_ledger WHERE run_id=:run AND idempotency_key=:key"), {"run": run_id, "key": idempotency_key}).scalar()
        if existing: return str(existing)
    ledger_id = str(uuid4())
    session.execute(text("INSERT INTO pipeline_run_ledger(ledger_id,run_id,entity_type,entity_id,from_state,to_state,actor_type,trigger_name,occurred_at,idempotency_key) VALUES(:id,:run,:type,:entity,:from,:to,'service',:trigger,:at,:key)"), {"id": ledger_id, "run": run_id, "type": entity_type, "entity": entity_id, "from": from_state, "to": to_state, "trigger": trigger_reason, "at": datetime.now(timezone.utc).replace(tzinfo=None), "key": idempotency_key})
    return ledger_id
