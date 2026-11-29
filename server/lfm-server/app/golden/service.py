"""Golden 큐레이션·발행; Phase 2 §2.4/§3.2/§9.6 쟁점-06, P1."""
import hashlib,json
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from .repository import GoldenRepository
from ..config.defaults import CYCLE2_DEFAULT_KEYS
def _hash(v)->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def add_candidate(session:Session,class_version_id:str,image_ids:list[str],added_by:str)->list[str]:
    """활성 할당이 있는 이미지를 capability 주체가 큐에 추가한다. Phase 2 §9.6."""
    now=datetime.now(timezone.utc).replace(tzinfo=None); repo=GoldenRepository(session); ids=[]
    for image in image_ids:
        a=session.execute(text("SELECT assignment_id FROM class_assignment WHERE image_id=:image AND class_version_id=:class AND valid_from<=:now AND (valid_to IS NULL OR :now<valid_to)"),{"image":image,"class":class_version_id,"now":now}).scalar()
        if not a: raise ValueError(f"유효한 클래스 할당이 없습니다: {image}")
        cid=str(uuid4()); repo.candidate({"id":cid,"class":class_version_id,"image":image,"assignment":a,"actor":added_by,"now":now}); ids.append(cid)
    return ids
def review_candidate(session:Session,candidate_id:str,state:str,reviewed_by:str,reason:str|None=None)->None:
    """후보를 선택 또는 거부한다. Phase 2 §9.6."""
    if state not in {"selected","rejected"}: raise ValueError("허용되지 않은 후보 상태입니다")
    r=session.execute(text("UPDATE golden_set_candidate SET state=:state,reviewed_by=:actor,reviewed_at=:now,rejection_reason=:reason WHERE candidate_id=:id AND state='pending'"),{"id":candidate_id,"state":state,"actor":reviewed_by,"now":datetime.now(timezone.utc).replace(tzinfo=None),"reason":reason})
    if r.rowcount!=1: raise ValueError("대기 후보가 없습니다")
def compute_overlap_check_hash(session:Session,candidate_ids:list[str])->str:
    """후보와 TEST 분할의 byte hash 중복을 확인하고 결과를 해시한다. Phase 2 §9.6."""
    if len(set(candidate_ids))!=len(candidate_ids): raise ValueError("후보 ID 중복")
    rows=session.execute(text("SELECT g.candidate_id,io.sha256,EXISTS(SELECT 1 FROM dataset_snapshot_item si JOIN image_object testio ON testio.image_id=si.image_id WHERE si.split='test' AND testio.sha256=io.sha256) AS overlaps FROM golden_set_candidate g JOIN image_object io ON io.image_id=g.image_id WHERE g.candidate_id IN :ids"),{"ids":tuple(candidate_ids)}).mappings().all() if candidate_ids else []
    if len(rows)!=len(candidate_ids) or any(x["overlaps"] for x in rows): raise ValueError("후보가 없거나 TEST 이미지와 중복됩니다")
    return _hash(sorted(x["sha256"] for x in rows))
def publish_version(session:Session,candidate_ids:list[str],reason:str,approver_id:str,idempotency_key:str,config:dict|None=None)->str:
    """승인 분리·표본·중복·라벨 조건을 모두 확인한 뒤 불변 버전을 발행한다. Phase 2 §2.4/§9.6."""
    if not candidate_ids or not reason or not idempotency_key: raise ValueError("후보·사유·멱등 키가 필요합니다")
    cfg=config or {x["key_name"]:x["default"] for x in CYCLE2_DEFAULT_KEYS if x["namespace"]=="golden_set"}
    rows=session.execute(text("SELECT g.*,io.sha256,fc.version_id FROM golden_set_candidate g JOIN image_object io ON io.image_id=g.image_id JOIN food_class_version fc ON fc.version_id=g.class_version_id WHERE g.candidate_id IN :ids AND g.state='selected'"),{"ids":tuple(candidate_ids)}).mappings().all()
    if len(rows)!=len(set(candidate_ids)): raise ValueError("선택되지 않은 후보가 포함되어 있습니다")
    creators={r["added_by"] for r in rows}
    if cfg.get("require_distinct_creator_approver",True) and approver_id in creators: raise ValueError("후보 작성자와 승인자는 달라야 합니다")
    hashes=[r["sha256"] for r in rows]
    if len(hashes)!=len(set(hashes)): raise ValueError("Golden 후보 간 이미지 중복")
    if any(session.execute(text("SELECT COUNT(*) FROM class_assignment WHERE assignment_id=:id AND approval_event_id IS NOT NULL"),{"id":r["assignment_id"]}).scalar()==0 for r in rows): raise ValueError("라벨 검증 완료 근거가 없습니다")
    counts={}
    for r in rows: counts[r["class_version_id"]]=counts.get(r["class_version_id"],0)+1
    if any(n<cfg.get("min_items_per_class",10) for n in counts.values()): raise ValueError("클래스별 Golden 최소 표본 수 미달")
    overlap=compute_overlap_check_hash(session,candidate_ids); now=datetime.now(timezone.utc).replace(tzinfo=None); vid=str(uuid4())
    configrow=session.execute(text("SELECT version_id FROM dynamic_config_version WHERE state='published' ORDER BY published_at DESC LIMIT 1")).scalar()
    if not configrow: raise ValueError("공개 config 버전이 필요합니다")
    manifest=_hash(sorted(hashes)); classhash=_hash(sorted(counts))
    event=str(uuid4()); session.execute(text("INSERT INTO approval_event(approval_event_id,approval_type,subject_type,subject_id,actor_id,decision,reason,evidence_refs,created_at) VALUES(:event,'golden','golden_set_version',:id,:actor,'approve',:reason,:evidence,:now)"),{"event":event,"id":vid,"actor":approver_id,"reason":reason,"evidence":json.dumps({"idempotency_key":idempotency_key}),"now":now})
    GoldenRepository(session).version({"id":vid,"version":(session.execute(text("SELECT COALESCE(MAX(version_no),0)+1 FROM golden_set_version")).scalar()),"mode":"manual_curation","snapshot":None,"manifest":manifest,"policy":"curation-v1","class_hash":classhash,"contract_hash":"0"*64,"counts":json.dumps(counts),"overlap":overlap,"exposure":"isolated","creator":next(iter(creators)),"approver":approver_id,"event":event,"now":now})
    for r in rows:
        session.execute(text("INSERT INTO golden_set_item(golden_item_id,golden_version_id,image_id,assignment_id,byte_hash,label_verification_state,label_verified_by,inclusion_reason) VALUES(:id,:version,:image,:assignment,:hash,'verified',:actor,:reason)"),{"id":str(uuid4()),"version":vid,"image":r["image_id"],"assignment":r["assignment_id"],"hash":r["sha256"],"actor":approver_id,"reason":reason})
        session.execute(text("UPDATE golden_set_candidate SET golden_version_id=:version WHERE candidate_id=:id"),{"version":vid,"id":r["candidate_id"]})
    return vid
def bootstrap_from_hold_out_split(session:Session,snapshot_id:str,development_exposure_status:str,approver_id:str)->str:
    """Golden bootstrap은 개발 미노출 증명이 isolated인 경우만 허용한다. Phase 2 §9.6."""
    if development_exposure_status!="isolated": raise ValueError("bootstrap에는 isolated 상태만 허용됩니다")
    raise NotImplementedError("snapshot TEST/별도 hold-out 분리 증명 경로는 Phase 3 이관 사항입니다")
