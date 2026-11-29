"""격리 대량 승인 경로; Phase 2 §2.3/§6.4, 쟁점-03, P6."""
from datetime import datetime, timedelta, timezone
import json
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from .scope_hash import compute_scope_hash, compute_content_manifest_hash


class ConflictError(RuntimeError):
    """요청 범위가 서버의 현재 범위와 다를 때 발생한다 (HTTP 409)."""


class BulkApprovalService:
    """해시, 명시적 ID, 저장된 manifest 기반 승인을 처리한다."""
    def __init__(self, session: Session):
        self.session = session

    def create(self, mode: str, payload: dict, reason: str, idempotency_key: str) -> dict:
        """승인 이벤트와 격리 접근 범위를 기록한다; 재호출 키를 지원한다."""
        if mode not in {"hash", "ids", "manifest_ref"}:
            raise ValueError("지원하지 않는 승인 모드입니다")
        if not reason or not idempotency_key:
            raise ValueError("reason과 idempotency_key가 필요합니다")
        if mode == "manifest_ref":
            manifest_id = str(payload["manifest_id"])
            result = self.session.execute(text("UPDATE isolation_bulk_manifest SET state='approved' WHERE manifest_id=:id AND state='pending_approval'"), {"id": manifest_id})
            if result.rowcount != 1:
                raise ValueError("승인 가능한 manifest를 찾을 수 없습니다")
            return {"manifest_id": manifest_id, "scope_item_count": int(self.session.execute(text("SELECT item_count FROM isolation_bulk_manifest WHERE manifest_id=:id"), {"id": manifest_id}).scalar_one()), "processed_ids_count": 0}
        items = payload.get("items")
        if not isinstance(items, list):
            raise ValueError("items 배열이 필요합니다")
        if mode == "ids" and len(items) > 1000:
            raise ValueError("한 번에 1000개를 초과할 수 없습니다")
        scope_hash, count = compute_scope_hash(items)
        if mode == "hash" and (payload.get("scope_hash") != scope_hash or payload.get("expected_count") != count):
            raise ConflictError("요청 해시가 현재 격리 범위와 일치하지 않습니다")
        actor_id = str(payload["actor_id"])
        approval_id = str(uuid4())
        self.session.execute(text("INSERT INTO approval_event(approval_event_id,approval_type,subject_type,subject_id,actor_id,decision,reason,evidence_refs) VALUES(:id,'isolation','isolation_bulk',:sid,:actor,'approve',:reason,:refs)"), {"id": approval_id, "sid": str(uuid4()), "actor": actor_id, "reason": reason, "refs": json.dumps([{"idempotency_key": idempotency_key, "scope_hash": scope_hash}])})
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        content_hash = compute_content_manifest_hash(items)
        for item in items:
            self.session.execute(text("INSERT INTO isolation_access_control(access_id,isolation_id,principal_id,purpose,scope_hash,scope_hash_version,scope_item_count,content_manifest_hash,expires_at,approval_event_id) VALUES(:id,:iso,:principal,'retrain',:hash,1,:count,:content,:expires,:approval)"), {"id": str(uuid4()), "iso": str(item["isolation_id"]), "principal": actor_id, "hash": scope_hash, "count": count, "content": content_hash, "expires": now + timedelta(days=7), "approval": approval_id})
        return {"approval_event_id": approval_id, "scope_hash": scope_hash, "scope_item_count": count, "processed_ids_count": count}
