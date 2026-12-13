"""스냅샷 생성·동결 서비스; Phase 2 §3.2/§9, P1/P2/P8."""
import hashlib,json
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import bindparam, text
from sqlalchemy.orm import Session
from .repository import SnapshotRepository

def _digest(value)->str: return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def create_snapshot(session:Session,class_ids:list[str],class_version_ids:list[str],split_seed:int,split_policy:dict,config_version_id:str,preprocess_contract_id:str,purpose:str,created_by:str)->str:
    """유효 할당을 시점 기준으로 뽑아 초안과 항목을 저장한다. Phase 2 §2.4/§3.2/§9.1."""
    now=datetime.now(timezone.utc).replace(tzinfo=None); sid=str(uuid4()); repo=SnapshotRepository(session)
    class_hash=_digest(sorted(class_version_ids))
    repo.create({"id":sid,"seed":split_seed,"config":config_version_id,"contract":preprocess_contract_id,"class_hash":class_hash,"actor":created_by,"now":now})
    if not class_version_ids: raise ValueError("클래스 버전이 필요합니다")
    assignments = text("""
        SELECT ca.assignment_id, ca.image_id, ca.class_version_id, io.sha256
        FROM class_assignment ca JOIN image_object io ON io.image_id=ca.image_id
        WHERE ca.class_version_id IN :versions AND ca.valid_from<=:now
          AND (ca.valid_to IS NULL OR :now<ca.valid_to)
        ORDER BY ca.assignment_id
    """).bindparams(bindparam("versions", expanding=True))
    rows = session.execute(assignments, {"versions": class_version_ids, "now": now}).mappings().all()
    # 분할은 입력 순서와 seed로 재현 가능하게 섞는다.
    ordered=sorted(rows,key=lambda r:hashlib.sha256(f"{split_seed}:{r['assignment_id']}".encode()).hexdigest())
    for idx,row in enumerate(ordered):
        split=split_policy.get("assignment",{}).get(row["assignment_id"])
        if split not in {"train","validation","test"}:
            ratio=idx/max(len(ordered),1); split="train" if ratio<.8 else "validation" if ratio<.9 else "test"
        repo.add_item({"id":str(uuid4()),"snapshot":sid,"image":row["image_id"],"assignment":row["assignment_id"],"split":split,"hash":_digest([row["image_id"],row["sha256"],row["assignment_id"],split])})
    session.execute(text("UPDATE dataset_snapshot SET state='validating',state_changed_at=:now WHERE snapshot_id=:id"),{"id":sid,"now":now})
    if not ordered: session.execute(text("UPDATE dataset_snapshot SET state='blocked' WHERE snapshot_id=:id"),{"id":sid})
    return sid

def freeze(session:Session,snapshot_id:str)->str:
    """정렬된 manifest 해시를 계산하고 스냅샷을 동결한다. Phase 2 §3.2."""
    repo=SnapshotRepository(session); row=repo.get(snapshot_id)
    if not row: raise ValueError("스냅샷을 찾을 수 없습니다")
    if row["state"]=="frozen": return row["manifest_hash"]
    items=repo.items(snapshot_id)
    if not items: raise ValueError("빈 스냅샷은 동결할 수 없습니다")
    digest=_digest([dict(x) for x in items]); now=datetime.now(timezone.utc).replace(tzinfo=None)
    repo.freeze(snapshot_id,digest,len(items),now); return digest
