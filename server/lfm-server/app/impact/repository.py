"""영향 보고서 저장소; Phase 2 §3.3/§9.7."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
class ImpactRepository:
    """영향 리포트를 저장하고 상태를 갱신한다."""
    def __init__(self,session:Session):self.session=session
    def create(self,v:dict):
        """리포트를 추가한다. Phase 2 §9.7."""
        self.session.execute(text("INSERT INTO label_change_impact_report(report_id,change_type,source_class_version_ids,target_class_version_id,label_mapping,affected_image_count,affected_golden_item_count,recommended_training_plan,resolved_state,assigned_to,last_state_changed_at,assignment_id,scope_hash,affected_refs) VALUES(:id,:type,:sources,:target,:mapping,:images,:golden,:plan,'open',NULL,:now,:assignment,:scope,:refs)"),{**v,"sources":json.dumps(v["sources"]),"mapping":json.dumps(v["mapping"]) if v["mapping"] else None,"refs":json.dumps(v["refs"])})
    def get(self,report_id:str):return self.session.execute(text("SELECT * FROM label_change_impact_report WHERE report_id=:id"),{"id":report_id}).mappings().first()
