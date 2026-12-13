"""Golden Set 버전에서 (label, pixel_data) 샘플 목록을 로드한다. Phase 3 §C1, P1."""
from sqlalchemy import text


class GoldenManifestReader:
    def __init__(self, session):
        self._session = session

    def load(self, golden_version_id: str) -> list[tuple[str, list]]:
        """golden_version_id 에 속한 샘플을 [(label, pixel_list), ...] 로 반환한다."""
        exists = self._session.execute(
            text("SELECT 1 FROM golden_set_version WHERE golden_version_id=:id"),
            {"id": golden_version_id},
        ).scalar()
        if not exists:
            raise ValueError(f"Golden version not found: {golden_version_id}")

        rows = self._session.execute(
            text("""
                SELECT cv.label, gi.pixel_data
                FROM golden_image gi
                JOIN class_version cv ON cv.class_version_id = gi.class_version_id
                WHERE gi.golden_version_id = :vid
                ORDER BY gi.golden_image_id
            """),
            {"vid": golden_version_id},
        ).fetchall()

        return [(row.label, row.pixel_data) for row in rows]
