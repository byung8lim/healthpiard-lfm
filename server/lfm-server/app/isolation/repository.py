"""Isolation CRUD; Phase 2 ?3.1, P6."""
from sqlalchemy import text
from sqlalchemy.orm import Session
from .models import IsolationImage,IsolationAccessControl
class IsolationRepository:
 def __init__(self,session:Session)->None:self.session=session
 def create_image(self,x:IsolationImage)->None:self.session.execute(text("INSERT INTO isolation_image(isolation_id,image_id,reason_code,source_event_id,state,reuse_approval_id) VALUES(:i,:img,:r,:src,:s,:a)"),{'i':x.isolation_id,'img':x.image_id,'r':x.reason_code,'src':x.source_event_id,'s':x.state,'a':x.reuse_approval_id})
 def get_image(self,i:str)->IsolationImage|None:
  x=self.session.execute(text("SELECT * FROM isolation_image WHERE isolation_id=:i"),{'i':i}).mappings().first(); return IsolationImage(x['isolation_id'],x['image_id'],x['reason_code'],x['state'],x['source_event_id'],x['reuse_approval_id']) if x else None
 def update_image_state(self,i:str,state:str)->None:self.session.execute(text("UPDATE isolation_image SET state=:s WHERE isolation_id=:i"),{'i':i,'s':state})
 def delete_image(self,i:str)->None:self.session.execute(text("DELETE FROM isolation_image WHERE isolation_id=:i"),{'i':i})
 def grant(self,x:IsolationAccessControl)->None:self.session.execute(text("INSERT INTO isolation_access_control(access_id,isolation_id,principal_id,purpose,scope_hash,expires_at,approval_event_id) VALUES(:id,:i,:p,:u,:h,:e,:a)"),{'id':x.access_id,'i':x.isolation_id,'p':x.principal_id,'u':x.purpose,'h':x.scope_hash,'e':x.expires_at,'a':x.approval_event_id})
 def permits(self,principal:str,isolation_id:str,purpose:str,scope_hash:str,now:object)->bool:
  return self.session.execute(text("SELECT 1 FROM isolation_access_control WHERE principal_id=:p AND isolation_id=:i AND purpose=:u AND scope_hash=:h AND expires_at>:n LIMIT 1"),{'p':principal,'i':isolation_id,'u':purpose,'h':scope_hash,'n':now}).first() is not None
