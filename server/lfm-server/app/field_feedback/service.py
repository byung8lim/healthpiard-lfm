"""현장 이벤트·맹검 접근·삭제; Phase 2 §2.7/§3.4/§9.2 쟁점-02, P1/P6/P8."""
import hashlib,json,io
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from .repository import FeedbackRepository
def _strip_exif(data:bytes)->bytes:
    """허용 이미지에서 EXIF 메타를 제거한다. Phase 2 §9.2."""
    try:
        from PIL import Image
        from PIL.ImageOps import exif_transpose
        with Image.open(io.BytesIO(data)) as source:
            oriented = exif_transpose(source).convert("RGB")
            clean = Image.frombytes("RGB", oriented.size, oriented.tobytes())
            out = io.BytesIO()
            clean.save(out, format="JPEG", quality=95)
            return out.getvalue()
    except ImportError as exc: raise RuntimeError("이미지 EXIF 제거에는 Pillow가 필요합니다") from exc
def submit_event(session:Session,release_id:str,device_cert_id:str,installation_token:str,input_sha256:str,predicted_class:str,scores:list[float],self_label:str|None=None,image_bytes:bytes|None=None,object_key:str|None=None,storage=None)->str:
    """현장 이벤트를 저장하고 이미지 제출 시 EXIF 제거본 참조를 기록한다. Phase 2 §2.7/§9.2."""
    rid=session.execute(text("SELECT label_map_hash FROM release_meta WHERE release_id=:id"),{"id":release_id}).scalar()
    if rid is None: raise ValueError("릴리스 메타가 없습니다")
    now=datetime.now(timezone.utc).replace(tzinfo=None); eid=str(uuid4()); clean_key=None
    if image_bytes is not None:
        clean=_strip_exif(image_bytes); clean_key=f"objects/field-feedback-verification/{eid}/{hashlib.sha256(clean).hexdigest()}.jpg"
        # 저장소 어댑터가 추가되기 전에는 경로만 반환하지 않고 호출자가 제공한 객체 키를 사용한다.
        if storage is None: raise ValueError("이미지 바이트 저장에는 storage adapter가 필요합니다")
        stored=storage.put(clean_key,clean)
        clean_key=f"objects/field-feedback-verification/{eid}/{stored['sha256']}.jpg"
    session.execute(text("INSERT INTO field_feedback_event(event_id,release_id,installation_token_hash,device_certification_id,contract_hash,input_sha256,predicted_class_version_id,score_vector,self_label_version_id,object_key,verification_image_object_key,retention_state,created_at) VALUES(:id,:release,:token,:device,:contract,:input,:predicted,:scores,:label,:object,:clean,'held',:now)"),{"id":eid,"release":release_id,"token":hashlib.sha256(installation_token.encode()).hexdigest(),"device":device_cert_id,"contract":session.execute(text("SELECT preprocess_contract_hash FROM release_meta WHERE release_id=:id"),{"id":release_id}).scalar(),"input":input_sha256,"predicted":predicted_class,"scores":json.dumps(scores),"label":self_label,"object":object_key,"clean":clean_key,"now":now})
    return eid
def get_for_verification(session:Session,event_id:str,actor_id:str)->dict:
    """allowlist DTO만 반환하고 맹검 접근을 자동 감사한다. Phase 2 §9.2."""
    repo=FeedbackRepository(session); row=repo.get(event_id, lock=True)
    if not row: repo.audit(None,actor_id,"for_verification","denied","none","event_not_found"); raise ValueError("이벤트를 찾을 수 없습니다")
    if row["retention_state"] != "held" or not row["verification_image_object_key"]:
        raise ValueError("a retained verification image is required")
    if _has_viewed(session, event_id, actor_id, "full"):
        repo.audit(event_id, actor_id, "for_verification", "denied", "none", "prior_full_view")
        raise PermissionError("prior full access disqualifies a blind verifier")
    repo.audit(event_id,actor_id,"for_verification","granted","blinded")
    return {"event_id":row["event_id"],"input_image_url":row["verification_image_object_key"],"captured_at_bucket":row["created_at"].date().isoformat(),"batch_id":None}
def get_full_view(session:Session,event_id:str,actor_id:str,roles:set[str],is_verifier:bool=False)->dict:
    """quality_owner만 전체 열람하고 본인 검증자는 거부한다. Phase 2 §9.2."""
    repo=FeedbackRepository(session)
    row=repo.get(event_id, lock=True)
    if not row: repo.audit(None,actor_id,"full_view","denied","none","event_not_found"); raise ValueError("이벤트를 찾을 수 없습니다")
    if "quality_owner" not in roles or is_verifier or _has_viewed(session, event_id, actor_id, "blinded"):
        repo.audit(event_id,actor_id,"full_view","denied","none","forbidden_role"); raise PermissionError("전체 열람 권한이 없습니다")
    repo.audit(event_id,actor_id,"full_view","granted","full"); return dict(row)
def submit_blind_verification(session:Session,event_id:str,verifier_id:str,verified_class:str|None,decision:str)->str:
    """블라인드 판정을 추가하고 감사한다. Phase 2 §9.2."""
    if decision not in {"agree","disagree","unreadable","disputed"}: raise ValueError("판정 값이 올바르지 않습니다")
    repo=FeedbackRepository(session)
    row = repo.get(event_id, lock=True)
    if not row or row["retention_state"] != "held":
        raise ValueError("a retained feedback event is required")
    if (_has_viewed(session, event_id, verifier_id, "full")
            or not _has_viewed(session, event_id, verifier_id, "blinded")):
        repo.audit(event_id, verifier_id, "blind_verification_submit", "denied", "none", "blind_view_required")
        raise PermissionError("a blind view is required before submitting a verification")
    vid=str(uuid4()); session.execute(text("INSERT INTO field_feedback_verification(verification_id,event_id,verifier_id,verified_class_version_id,decision,blinded) VALUES(:id,:event,:actor,:class,:decision,TRUE)"),{"id":vid,"event":event_id,"actor":verifier_id,"class":verified_class,"decision":decision})
    repo.audit(event_id,verifier_id,"blind_verification_submit","granted","blinded"); return vid


def _has_viewed(session, event_id, actor_id, view):
    return session.execute(text("""
        SELECT 1 FROM field_feedback_access_audit
        WHERE event_id=:event AND actor_id=:actor AND effective_view=:view
          AND access_outcome='granted'
        LIMIT 1
    """), {"event": event_id, "actor": actor_id, "view": view}).scalar() is not None
def request_deletion(session:Session,event_id:str,deleted_by:str,legal_basis:str|None=None,consent_withdrawal_ref:str|None=None)->str:
    """삭제 tombstone을 만들고 객체 포인터를 제거한다. Phase 2 §3.4/§9.2."""
    row=FeedbackRepository(session).get(event_id)
    if not row: raise ValueError("이벤트를 찾을 수 없습니다")
    tomb=str(uuid4()); key=row["object_key"] or row["verification_image_object_key"] or ""
    session.execute(text("INSERT INTO field_feedback_tombstone(tombstone_id,original_object_key_hash,deleted_at,deleted_by,legal_basis_ref,consent_withdrawal_ref) VALUES(:id,:hash,NOW(),:actor,:legal,:consent)"),{"id":tomb,"hash":hashlib.sha256(key.encode()).hexdigest(),"actor":deleted_by,"legal":legal_basis,"consent":consent_withdrawal_ref})
    session.execute(text("UPDATE field_feedback_event SET retention_state='deletion_pending',tombstone_ref=:tomb,object_key=NULL,verification_image_object_key=NULL WHERE event_id=:id"),{"tomb":tomb,"id":event_id}); return tomb
