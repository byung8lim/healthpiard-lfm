"""격리 자동 규칙 관리와 실행; Phase 2 §3.1/§6.4, 쟁점-03, P6."""
from datetime import datetime, timezone, timedelta
import json
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from .scope_hash import compute_scope_hash


class IsolationRuleService:
    """규칙 정의를 관리하고 현재는 명시적 item 목록을 대상으로 실행한다."""
    def __init__(self, session: Session):
        self.session = session

    def create_rule(self, name: str, query_spec: dict, max_items_per_execution: int, approval_mode: str, created_by: str, description: str | None = None, active_from: datetime | None = None, approval_event_id: str | None = None) -> str:
        """규칙을 저장한다. Phase 2 데이터 소스 연결 전까지 query_spec은 실행 입력이다."""
        if approval_mode not in {"auto", "operator_required"} or max_items_per_execution < 1:
            raise ValueError("규칙 승인 모드 또는 최대 항목 수가 올바르지 않습니다")
        rule_id = str(uuid4())
        self.session.execute(text("INSERT INTO isolation_rule(rule_id,name,description,query_spec,max_items_per_execution,active_from,active_to,approval_mode,created_by,approval_event_id) VALUES(:id,:name,:description,:query,:maximum,:active,NULL,:mode,:actor,:approval)"), {"id": rule_id, "name": name, "description": description, "query": json.dumps(query_spec), "maximum": max_items_per_execution, "active": active_from or datetime.now(timezone.utc).replace(tzinfo=None), "mode": approval_mode, "actor": created_by, "approval": approval_event_id})
        return rule_id

    def list_rules(self) -> list[dict]:
        """규칙 목록을 반환한다."""
        return [dict(row) for row in self.session.execute(text("SELECT * FROM isolation_rule ORDER BY created_at DESC")).mappings()]

    def update_rule(self, rule_id: str, **fields: object) -> None:
        """허용된 규칙 필드만 부분 갱신한다."""
        allowed = {"name", "description", "query_spec", "max_items_per_execution", "active_from", "active_to", "approval_mode"}
        if not fields or set(fields) - allowed:
            raise ValueError("수정할 수 없는 규칙 필드입니다")
        sets, params = [], {"id": rule_id}
        for key, value in fields.items():
            sets.append(f"{key}=:{key}")
            params[key] = json.dumps(value) if key == "query_spec" else value
        if self.session.execute(text(f"UPDATE isolation_rule SET {','.join(sets)} WHERE rule_id=:id"), params).rowcount != 1:
            raise LookupError(rule_id)

    def delete_rule(self, rule_id: str) -> None:
        """실행 이력이 없는 규칙을 삭제한다."""
        if self.session.execute(text("DELETE FROM isolation_rule WHERE rule_id=:id"), {"id": rule_id}).rowcount != 1:
            raise LookupError(rule_id)

    def execute_rule(self, rule_id: str, actor_id: str) -> str:
        """규칙을 실행하고 manifest 및 실행 이력을 생성한다 (실제 데이터 검색은 후속 사이클)."""
        rule = self.session.execute(text("SELECT * FROM isolation_rule WHERE rule_id=:id AND active_from<=:now AND (active_to IS NULL OR active_to>:now)"), {"id": rule_id, "now": datetime.now(timezone.utc).replace(tzinfo=None)}).mappings().first()
        if not rule:
            raise LookupError(rule_id)
        spec = rule["query_spec"]
        if isinstance(spec, str):
            spec = json.loads(spec)
        items = spec.get("items", [])[:rule["max_items_per_execution"]]
        status = "approved" if rule["approval_mode"] == "auto" else "pending_approval"
        manifest_id, execution_id = str(uuid4()), str(uuid4())
        scope_hash, count = compute_scope_hash(items) if items else ("0" * 64, 0)
        self.session.execute(text("INSERT INTO isolation_bulk_manifest(manifest_id,created_by,triggered_by_cycle_id,scope_hash,scope_hash_version,item_count,item_list_object_key,state,created_at,expires_at) VALUES(:id,:actor,NULL,:hash,1,:count,:key,:state,:now,:expires)"), {"id": manifest_id, "actor": actor_id, "hash": scope_hash, "count": count, "key": f"isolation-manifests/{manifest_id}.json", "state": "approved" if status == "approved" else "pending_approval", "now": datetime.now(timezone.utc).replace(tzinfo=None), "expires": datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7)})
        self.session.execute(text("INSERT INTO isolation_rule_execution(execution_id,rule_id,executed_at,resolved_manifest_id,result_count,status) VALUES(:id,:rule,:now,:manifest,:count,:status)"), {"id": execution_id, "rule": rule_id, "now": datetime.now(timezone.utc).replace(tzinfo=None), "manifest": manifest_id, "count": count, "status": status if status == "approved" else "awaiting_approval"})
        return execution_id
