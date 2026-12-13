"""입력 이미지 등록; Phase 2 §2.2/§3.1, P5/P6/P8."""
import hashlib, json
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import text
from ..storage.object_key import image as image_key
from .state_sync import record_state

class LoadingService:
    """이미지 바이트와 메타데이터를 저장소 및 image_object에 등록한다."""
    def __init__(self, session, storage): self.session, self.storage = session, storage

    def import_images(self, class_version_id, images, duplicate_policy):
        """Register valid incoming files and maintain one current assignment per image."""
        target = self.session.execute(text("""
            SELECT class_id FROM food_class
            WHERE current_version_id=:version AND lifecycle_state='active'
        """), {"version": class_version_id}).scalar()
        if target is None:
            raise ValueError("an active class version is required")

        imported = duplicates = 0
        for image in images:
            result = self.ingest_image(image)
            image_id = result["image_id"]
            # Serialize assignment updates for the same content, even across target classes.
            lock = " FOR UPDATE" if self.session.bind.dialect.name == "mysql" else ""
            self.session.execute(text("SELECT image_id FROM image_object WHERE image_id=:id" + lock),
                                 {"id": image_id}).scalar_one()
            assignments = self.session.execute(text("""
                SELECT class_version_id FROM class_assignment
                WHERE image_id=:id AND valid_to IS NULL
            """ + lock), {"id": image_id}).scalars().all()
            if assignments and (duplicate_policy == "skip" or assignments == [class_version_id]):
                duplicates += 1
                continue
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            if assignments:
                self.session.execute(text("""
                    UPDATE class_assignment SET valid_to=:now
                    WHERE image_id=:id AND valid_to IS NULL
                """), {"id": image_id, "now": now})
            self.session.execute(text("""
                INSERT INTO class_assignment
                    (assignment_id,image_id,class_version_id,valid_from,label_source)
                VALUES (:assignment,:id,:version,:now,'import')
            """), {"assignment": str(uuid4()), "id": image_id,
                   "version": class_version_id, "now": now})
            imported += 1
        return {"imported": imported, "duplicates": duplicates}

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
