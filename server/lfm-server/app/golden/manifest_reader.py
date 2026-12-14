"""Golden manifest access using the persisted image and assignment IDs (P1)."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config.repository import ConfigRepository
from app.storage.adapter import StorageAdapter


@dataclass(frozen=True)
class GoldenItem:
    object_key: str
    sha256: str
    class_version_id: str

    def read(self, storage: StorageAdapter) -> bytes:
        data = storage.get(self.object_key)
        if sha256(data).hexdigest() != self.sha256:
            raise ValueError(f"Image hash mismatch: {self.object_key}")
        return data


class GoldenManifestReader:
    def __init__(self, session: Session):
        self.session = session

    def load(self, golden_version_id: str) -> list[GoldenItem]:
        rows = self.session.execute(text("""
            SELECT i.object_key, i.sha256, ca.class_version_id, g.byte_hash
            FROM golden_set_item g
            JOIN image_object i ON i.image_id = g.image_id
            JOIN class_assignment ca ON ca.assignment_id = g.assignment_id
                AND ca.image_id = g.image_id
            WHERE g.golden_version_id = :version
            ORDER BY ca.class_version_id, i.sha256
        """), {"version": golden_version_id}).mappings().all()
        if not rows:
            raise ValueError(f"No Golden items for {golden_version_id}")
        if any(row["sha256"] != row["byte_hash"] for row in rows):
            raise ValueError("Golden manifest hash mismatch")
        repo = ConfigRepository(self.session)
        version = repo.latest("golden_set")
        config = {entry.key: entry.value for entry in repo.entries(version.version_id)} if version else {}
        minimum = config.get("min_items_per_class")
        if type(minimum) is not int or minimum < 1:
            raise ValueError("golden_set.min_items_per_class must be configured")
        counts = Counter(row["class_version_id"] for row in rows)
        if min(counts.values()) < minimum:
            raise ValueError("Golden class has fewer items than configured")
        return [GoldenItem(row["object_key"], row["sha256"], row["class_version_id"]) for row in rows]
