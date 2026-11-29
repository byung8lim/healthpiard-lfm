"""입력 이미지 등록; Phase 2 §2.2/§3.1, P5/P6/P8."""
import hashlib, json
from uuid import uuid4
from sqlalchemy import text
from ..storage.object_key import image as image_key
from .state_sync import record_state

class LoadingService:
    """이미지 바이트와 메타데이터를 저장소 및 image_object에 등록한다."""
    def __init__(self, session, storage): self.session, self.storage = session, storage

    def ingest_image(self, upload_item: dict) -> dict:
        data = upload_item["bytes"]
        digest = hashlib.sha256(data).hexdigest(); key = image_key(digest)
        result = self.storage.put(key, data)
        existing = self.session.execute(text("SELECT image_id FROM image_object WHERE sha256=:hash"), {"hash": digest}).scalar()
        if existing: return {"image_id": str(existing), "object_key": key, **result, "duplicate": True}
        image_id = str(uuid4())
        self.session.execute(text("INSERT INTO image_object(image_id,sha256,object_key,source_type,mime_type,byte_size,capture_metadata) VALUES(:id,:hash,:key,:source,:mime,:size,:metadata)"), {"id": image_id, "hash": digest, "key": key, "source": upload_item.get("source_type", "feeder"), "mime": upload_item["mime_type"], "size": len(data), "metadata": json.dumps(upload_item.get("capture_metadata", {}))})
        run_id = upload_item.get("run_id", image_id)
        record_state(self.session, run_id, "image_object", image_id, None, "received", "image_ingested", upload_item.get("idempotency_key"))
        return {"image_id": image_id, "object_key": key, **result, "duplicate": False}
