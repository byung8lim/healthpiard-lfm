#!/usr/bin/env python3
"""Migrate legacy sha256/xx/yy/hash.jpg files into {class_code}/b{bucket}/{class_code}_{seq:05d}.{ext}."""
from __future__ import annotations
import shutil
from pathlib import Path
from sqlalchemy import text
from app.main import engine, OBJECT_ROOT
from app.storage_layout import (
    build_human_storage_key,
    compute_image_metrics,
    refresh_class_counts,
    resolve_eng_class_code,
)


def migrate_all() -> dict:
    moved = 0
    with engine.begin() as conn:
        classes = conn.execute(text("SELECT id, class_code, food_name FROM food_class ORDER BY id")).mappings().all()
        used_codes: set[str] = set()
        for cls in classes:
            cid = int(cls["id"])
            base_slug = resolve_eng_class_code(cls["food_name"], cls["class_code"])
            slug = base_slug if base_slug not in used_codes else f"{base_slug}_{cid}"
            used_codes.add(slug)
            conn.execute(text("UPDATE food_class SET class_code = :c WHERE id = :id"), {"c": slug, "id": cid})

            imgs = conn.execute(
                text("""
                SELECT i.id, i.storage_key FROM image_object i
                JOIN class_assignment a ON a.image_id = i.id
                WHERE a.food_class_id = :cid ORDER BY i.id ASC
                """),
                {"cid": cid},
            ).mappings().all()
            seq = 0
            for im in imgs:
                old_file = (OBJECT_ROOT / im["storage_key"]).resolve()
                if not old_file.is_file():
                    conn.execute(text("UPDATE image_object SET file_exists = FALSE WHERE id = :id"), {"id": im["id"]})
                    continue
                seq += 1
                ext = old_file.suffix.lstrip(".") or "jpg"
                bucket, _, new_key = build_human_storage_key(slug, seq, ext)
                new_file = (OBJECT_ROOT / new_key).resolve()
                if old_file != new_file:
                    new_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(old_file), str(new_file))
                    moved += 1
                metrics = compute_image_metrics(new_file.read_bytes())
                conn.execute(
                    text("""
                    UPDATE image_object
                    SET storage_key = :k, seq_no = :s, shard_bucket = :b,
                        phash = :ph, blur_score = :bl, file_exists = TRUE
                    WHERE id = :id
                    """),
                    {
                        "k": new_key,
                        "s": seq,
                        "b": bucket,
                        "ph": metrics["phash"],
                        "bl": metrics["blur_score"],
                        "id": im["id"],
                    },
                )
            conn.execute(text("UPDATE food_class SET last_seq = :s WHERE id = :id"), {"s": seq, "id": cid})
        refresh_class_counts(conn)
    return {"migratedClasses": len(classes), "movedFiles": moved}


if __name__ == "__main__":
    print(migrate_all())
