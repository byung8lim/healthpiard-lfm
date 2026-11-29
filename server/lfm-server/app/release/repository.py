"""릴리스 저장소; Phase 2 §3.3, P1/P2."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
class ReleaseRepository:
    """릴리스와 메타데이터를 CRUD한다."""
    def __init__(self,session:Session): self.session=session
    def get(self,release_id:str):
        """릴리스와 메타를 읽는다."""
        return self.session.execute(text("SELECT r.*,m.preprocess_contract_hash,m.label_map_hash,m.device_matrix_version,m.gate_flags,m.exception_scope,m.policy_version FROM model_release r JOIN release_meta m ON m.release_id=r.release_id WHERE r.release_id=:id"),{"id":release_id}).mappings().first()
