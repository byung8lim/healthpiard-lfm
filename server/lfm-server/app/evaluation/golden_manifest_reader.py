"""Golden 버전 DB 조회 → storage 바이트 → (array, label_index) 이터레이터; Phase 2 §4.1, P1."""
from __future__ import annotations
from typing import Iterable, Callable, Any
import io
import numpy as np
from sqlalchemy import text
from sqlalchemy.orm import Session

_SQL_GOLDEN_ITEMS = text("""
    SELECT
        gsi.image_id,
        gsi.assignment_id,
        io.image_path,
        io.sha256,
        ca.class_version_id,
        COALESCE(fcv.display_index, 0) AS label_index
    FROM golden_set_item gsi
    JOIN image_object io ON io.image_id = gsi.image_id
    JOIN class_assignment ca ON ca.assignment_id = gsi.assignment_id
    JOIN food_class_version fcv ON fcv.version_id = ca.class_version_id
    WHERE gsi.golden_version_id = :version_id
    ORDER BY ca.class_version_id, io.sha256
""")


def _default_preprocess(raw: bytes, image_size: int) -> np.ndarray:
    """PIL로 디코딩 → resize → float32 [0,1] normalize."""
    try:
        from PIL import Image
    except ImportError as e:
        raise ImportError("Pillow가 필요합니다: pip install Pillow") from e
    img = Image.open(io.BytesIO(raw)).convert("RGB").resize((image_size, image_size))
    return np.asarray(img, dtype=np.float32) / 255.0


def iter_golden_samples(
    session: Session,
    golden_version_id: str,
    image_size: int,
    storage: Any,
    preprocess_fn: Callable[[bytes, int], np.ndarray] | None = None,
) -> Iterable[tuple[np.ndarray, int]]:
    """golden_set_item 행마다 storage.read_bytes → 전처리 → (array, label_index) 반환."""
    if preprocess_fn is None:
        preprocess_fn = _default_preprocess
    rows = session.execute(_SQL_GOLDEN_ITEMS, {"version_id": golden_version_id}).mappings().all()
    if not rows:
        raise ValueError(f"Golden 버전에 항목이 없습니다: {golden_version_id}")
    for row in rows:
        raw = storage.read_bytes(row["image_path"])
        arr = preprocess_fn(raw, image_size)
        if arr.shape != (image_size, image_size, 3):
            raise ValueError(
                f"전처리 결과 shape 오류: 기대 ({image_size},{image_size},3), 실제 {arr.shape}"
            )
        yield arr.astype(np.float32), int(row["label_index"])
