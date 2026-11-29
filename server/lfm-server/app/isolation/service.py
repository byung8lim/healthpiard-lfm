"""Default-deny isolation access service; Phase 2 ?3.1/?3.5, P6."""
import hashlib,json,logging
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from .repository import IsolationRepository
logger=logging.getLogger(__name__)
def scope_digest(ids:list[str])->str:return hashlib.sha256(json.dumps(sorted(ids),separators=(',',':')).encode()).hexdigest()
def check_access(session:Session,principal:str,isolation_id:str,purpose:str,scope_hash:str)->None:
 """??? ?????????????? ??? ??? ???? ????? ???."""
 repo=IsolationRepository(session); now=datetime.now(timezone.utc).replace(tzinfo=None)
 if repo.permits(principal,isolation_id,purpose,scope_hash,now): return
 logger.warning('?? ??? ?? ??: principal=%s purpose=%s',principal,purpose)
 session.execute(text("INSERT INTO approval_event(approval_event_id,approval_type,subject_type,subject_id,actor_id,decision,reason,evidence_refs) VALUES(:id,'isolation','isolation_image',:sid,:actor,'reject','unauthorized access attempt',JSON_ARRAY())"),{'id':str(uuid4()),'sid':isolation_id,'actor':principal})
 raise PermissionError('isolation access denied')
def get_isolated_image(session:Session,principal:str,isolation_id:str,purpose:str,scope_hash:str):
 """??? ?? ?? ? ??? ?? ??? ????."""
 check_access(session,principal,isolation_id,purpose,scope_hash); return IsolationRepository(session).get_image(isolation_id)
def download_object_key(session:Session,principal:str,isolation_id:str,purpose:str,scope_hash:str)->str:
 """?? ? ?? ?? ?? ??? ????."""
 item=get_isolated_image(session,principal,isolation_id,purpose,scope_hash)
 if item is None: raise LookupError(isolation_id)
 return str(session.execute(text("SELECT object_key FROM image_object WHERE image_id=:i"),{'i':item.image_id}).scalar_one())
