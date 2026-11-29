"""Human-Readable Storage Hierarchy, Perceptual Hash, CLI Reconcile & Disk GC (LFM v3)."""
from __future__ import annotations
import csv
import hashlib
import io
import os
import re
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from sqlalchemy import text

BUCKET_SIZE = 100
SLUG_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
_KOR_TO_ENG_CACHE: dict[str, str] | None = None


def _load_food_csv_map() -> dict[str, str]:
    global _KOR_TO_ENG_CACHE
    if _KOR_TO_ENG_CACHE is not None:
        return _KOR_TO_ENG_CACHE
    mapping: dict[str, str] = {}
    candidates = [
        Path(os.getenv("FOOD_INFO_CSV", "")),
        Path(__file__).resolve().parents[3] / "data" / "food_info_list.csv",
        Path("/data/food_info_list.csv"),
    ]
    for p in candidates:
        if p and p.is_file():
            raw = p.read_bytes()
            for enc in ("utf-8-sig", "cp949", "euc-kr"):
                try:
                    reader = csv.DictReader(io.StringIO(raw.decode(enc)))
                    for row in reader:
                        kor = (row.get("food_name_kor") or row.get("foodName") or "").strip()
                        eng = (row.get("food_key") or row.get("classCode") or "").strip().lower()
                        if kor and eng:
                            slug = re.sub(r"[^a-z0-9_]+", "_", eng).strip("_")
                            if SLUG_RE.match(slug):
                                mapping[kor] = slug
                    break
                except Exception:
                    continue
            if mapping:
                break
    _KOR_TO_ENG_CACHE = mapping
    return mapping


def resolve_eng_class_code(food_name: str, requested_code: str | None = None) -> str:
    """1-Depth 폴더명 및 파일명 접두어로 사용할 안전한 영문 음식명(food_eng_name) 결정."""
    csv_map = _load_food_csv_map()
    if food_name in csv_map:
        return csv_map[food_name]
    if requested_code:
        cleaned = re.sub(r"[^a-z0-9_]+", "_", requested_code.strip().lower()).strip("_")
        if SLUG_RE.match(cleaned) and not cleaned.startswith("food_"):
            return cleaned
    return "food_" + hashlib.sha256(food_name.encode("utf-8")).hexdigest()[:12]


def build_human_storage_key(eng_code: str, seq_no: int, ext: str) -> tuple[str, str, str]:
    """
    1-Depth: {eng_code}
    2-Depth: b{bucket:02d} (100장 단위 균등 분산)
    파일명 : {eng_code}_{seq_no:05d}.{ext}
    """
    clean_ext = ext.lower().lstrip(".")
    bucket_idx = max(0, (int(seq_no) - 1) // BUCKET_SIZE)
    shard_bucket = f"b{bucket_idx:02d}"
    file_name = f"{eng_code}_{int(seq_no):05d}.{clean_ext}"
    storage_key = f"{eng_code}/{shard_bucket}/{file_name}"
    return shard_bucket, file_name, storage_key


def compute_image_metrics(payload: bytes) -> dict:
    """단 1회 디코딩으로 해상도, 평균 휘도(Luma), 선명도(Laplacian Variance), 64-bit pHash 산출."""
    with Image.open(io.BytesIO(payload)) as im:
        im = ImageOps.exif_transpose(im)
        gray = im.convert("L")
        w, h = gray.size
        arr = np.asarray(gray, dtype=np.float32)
        luma = float(arr.mean())
        if w >= 3 and h >= 3:
            lap = (
                -4.0 * arr[1:-1, 1:-1]
                + arr[:-2, 1:-1]
                + arr[2:, 1:-1]
                + arr[1:-1, :-2]
                + arr[1:-1, 2:]
            )
            blur_score = float(lap.var())
        else:
            blur_score = 0.0
        small = np.asarray(gray.resize((8, 8), Image.Resampling.BILINEAR), dtype=np.float32)
        bits = (small >= small.mean()).flatten()
        phash = int(sum((1 << i) for i, b in enumerate(bits) if b))
    return {
        "width": w,
        "height": h,
        "luma": round(luma, 2),
        "blur_score": round(blur_score, 2),
        "phash": phash,
    }


def hamming_distance(h1: int | None, h2: int | None) -> int:
    if h1 is None or h2 is None:
        return 64
    return int((int(h1) ^ int(h2)).bit_count())


def refresh_class_counts(conn, class_id: int | None = None) -> None:
    """클래스별 유효 PASS 이미지 수(pass_count) 및 DRAFT/ACTIVE 상태 동기화."""
    where_clause = "WHERE f.id = :cid" if class_id is not None else ""
    params = {"cid": class_id} if class_id is not None else {}
    conn.execute(
        text(f"""
        UPDATE food_class f
        SET pass_count = (
            SELECT COUNT(*)
            FROM class_assignment a
            JOIN image_object i ON i.id = a.image_id
            JOIN image_quality q ON q.image_id = i.id
            WHERE a.food_class_id = f.id
              AND q.status = 'PASS'
              AND i.file_exists = TRUE
        )
        {where_clause}
        """),
        params,
    )
    min_imgs_row = conn.execute(
        text("SELECT min_images_per_class FROM pipeline_policy WHERE id = 1")
    ).first()
    min_imgs = int(min_imgs_row[0]) if min_imgs_row else 50
    conn.execute(
        text(f"""
        UPDATE food_class f
        SET status = CASE WHEN pass_count >= :min_imgs THEN 'ACTIVE' ELSE 'DRAFT' END
        WHERE status IN ('DRAFT', 'ACTIVE')
        {"AND f.id = :cid" if class_id is not None else ""}
        """),
        {**params, "min_imgs": min_imgs},
    )


def reconcile_filesystem(conn, object_root: Path, class_code: str | None = None) -> dict:
    """오퍼레이터가 리눅스 CLI(rm, mv)로 직접 삭제한 파일을 감지하여 DB와 즉시 동기화."""
    filt = "AND f.class_code = :code" if class_code else ""
    params = {"code": class_code} if class_code else {}
    rows = conn.execute(
        text(f"""
        SELECT i.id AS image_id, i.storage_key, a.food_class_id
        FROM image_object i
        JOIN class_assignment a ON a.image_id = i.id
        JOIN food_class f ON f.id = a.food_class_id
        WHERE i.file_exists = TRUE {filt}
        """),
        params,
    ).mappings().all()

    cli_deleted = 0
    for r in rows:
        abs_path = (object_root / r["storage_key"]).resolve()
        if not abs_path.is_file():
            cli_deleted += 1
            conn.execute(
                text("UPDATE image_object SET file_exists = FALSE WHERE id = :id"),
                {"id": r["image_id"]},
            )
            conn.execute(
                text("""
                UPDATE image_quality
                SET status = 'REJECT', reason_code = 'CLI_DELETED', checked_at = UTC_TIMESTAMP(6)
                WHERE image_id = :id AND status <> 'REJECT'
                """),
                {"id": r["image_id"]},
            )
    refresh_class_counts(conn)
    return {"checkedFiles": len(rows), "cliDeletedSynced": cli_deleted}


def run_storage_gc(conn, object_root: Path, cache_root: Path | None = None) -> dict:
    """
    서버 디스크 공간 최소화(Storage Diet):
    1) 스냅샷에 묶이지 않은 REJECT 이미지 물리 파일 즉시 삭제 (DB sha256은 남겨 재유입 차단)
    2) 유휴 시 거대한 임시 NPY 텐서 캐시 디렉터리 정리
    """
    reject_rows = conn.execute(
        text("""
        SELECT i.id, i.storage_key
        FROM image_object i
        JOIN image_quality q ON q.image_id = i.id
        LEFT JOIN dataset_snapshot_item s ON s.image_id = i.id
        WHERE q.status = 'REJECT'
          AND i.file_exists = TRUE
          AND s.image_id IS NULL
        """)
    ).mappings().all()

    purged_files = 0
    freed_bytes = 0
    for r in reject_rows:
        p = (object_root / r["storage_key"]).resolve()
        if p.is_relative_to(object_root) and p.is_file():
            try:
                freed_bytes += p.stat().st_size
                p.unlink()
                purged_files += 1
            except OSError:
                pass
        conn.execute(
            text("UPDATE image_object SET file_exists = FALSE WHERE id = :id"),
            {"id": r["id"]},
        )

    cache_cleaned = 0
    active_job = conn.execute(
        text("SELECT id FROM training_job WHERE status IN ('QUEUED','RUNNING') LIMIT 1")
    ).first()
    if not active_job and cache_root and cache_root.is_dir():
        for child in cache_root.iterdir():
            if child.is_dir():
                shutil.rmtree(child, ignore_errors=True)
                cache_cleaned += 1

    refresh_class_counts(conn)
    return {
        "purgedRejectFiles": purged_files,
        "freedBytes": freed_bytes,
        "cleanedTensorCacheDirs": cache_cleaned,
    }
