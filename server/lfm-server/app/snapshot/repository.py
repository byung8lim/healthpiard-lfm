"""스냅샷 CRUD 저장소; Phase 2 §3.2/§9, P1/P8."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session

class SnapshotRepository:
    """스냅샷과 자식 항목을 읽고 쓴다."""
    def __init__(self,session:Session): self.session=session
    def create(self, values:dict)->None:
        """초안 스냅샷을 저장한다. Phase 2 §3.2."""
        self.session.execute(text("INSERT INTO dataset_snapshot(snapshot_id,state,split_seed,config_version_id,preprocess_contract_id,class_map_hash,item_count,created_by,state_changed_at) VALUES(:id,'draft',:seed,:config,:contract,:class_hash,0,:actor,:now)"),values)
    def add_item(self, values:dict)->None:
        """분할된 항목을 넣는다. Phase 2 §3.2."""
        self.session.execute(text("INSERT INTO dataset_snapshot_item(item_id,snapshot_id,image_id,assignment_id,split,item_hash) VALUES(:id,:snapshot,:image,:assignment,:split,:hash)"),values)
    def get(self,snapshot_id:str):
        """스냅샷 한 건을 반환한다. Phase 2 §3.2."""
        return self.session.execute(text("SELECT * FROM dataset_snapshot WHERE snapshot_id=:id"),{"id":snapshot_id}).mappings().first()
    def items(self,snapshot_id:str):
        """manifest 순서로 항목을 반환한다. Phase 2 §3.2."""
        return list(self.session.execute(text("SELECT * FROM dataset_snapshot_item WHERE snapshot_id=:id ORDER BY item_hash"),{"id":snapshot_id}).mappings())
    def freeze(self,snapshot_id:str,manifest_hash:str,count:int,now)->None:
        """검증 중인 스냅샷을 원자적으로 동결한다. Phase 2 §3.2."""
        result=self.session.execute(text("UPDATE dataset_snapshot SET state='frozen',manifest_hash=:hash,item_count=:count,state_changed_at=:now WHERE snapshot_id=:id AND state='validating'"),{"id":snapshot_id,"hash":manifest_hash,"count":count,"now":now})
        if result.rowcount!=1: raise ValueError("스냅샷이 validating 상태가 아닙니다")
