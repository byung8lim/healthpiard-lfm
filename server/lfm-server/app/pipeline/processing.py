"""품질 정책 결과 집계 및 격리 분류; Phase 2 §2.3/§3.1, P5/P6/P8."""
import json
from uuid import uuid4
from sqlalchemy import text
from .state_sync import record_state

class ProcessingService:
    """이미지 품질 결정과 ledger 전이를 기록한다."""
    def __init__(self, session): self.session = session

    def evaluate_quality(self, image_id: str, policy_version: str, metrics: dict, decision: str, reason_codes: list[str], run_id: str | None = None) -> dict:
        if decision not in {"accepted", "review", "isolate", "rejected"}: raise ValueError("invalid quality decision")
        if not self.session.execute(text("SELECT 1 FROM image_object WHERE image_id=:id"), {"id": image_id}).scalar(): raise LookupError(image_id)
        quality_id = str(uuid4())
        self.session.execute(text("INSERT INTO image_quality(quality_id,image_id,policy_version,metrics,decision,reason_codes) VALUES(:id,:image,:policy,:metrics,:decision,:reasons)"), {"id": quality_id, "image": image_id, "policy": policy_version, "metrics": json.dumps(metrics), "decision": decision, "reasons": json.dumps(reason_codes)})
        record_state(self.session, run_id or image_id, "image_quality", quality_id, "received", decision, "quality_evaluated", f"quality:{quality_id}")
        return {"quality_id": quality_id, "image_id": image_id, "decision": decision, "isolation_candidate": decision == "isolate"}

    def evaluate_image_bytes(self, image_id: str, policy_version: str, image_bytes: bytes, policy: dict, run_id: str | None = None) -> dict:
        """바이트에서 지표를 실측하고 image_quality 이력으로 저장한다."""
        from .quality_metrics import measure_blur, measure_brightness, measure_noise
        metrics={"blur_variance":measure_blur(image_bytes),"brightness":measure_brightness(image_bytes),"noise":measure_noise(image_bytes)}
        decision,reasons=classify_quality(image_bytes,policy)
        result=self.evaluate_quality(image_id,policy_version,metrics,decision,reasons,run_id)
        return {**result,"metrics":metrics,"reason_codes":reasons}
