"""Policy-Driven Autonomous Pipeline Orchestrator & Post-Training Self-Healing Pruner."""
from __future__ import annotations
import json
import os
from pathlib import Path
from sqlalchemy import text, bindparam
from app.storage_layout import (
    hamming_distance,
    reconcile_filesystem,
    refresh_class_counts,
    run_storage_gc,
)

DEFAULT_POLICY = {
    "id": 1,
    "auto_pipeline_enabled": True,
    "min_resolution_px": 160,
    "min_blur_score": 45.0,
    "min_luma": 20,
    "max_luma": 240,
    "max_phash_hamming": 4,
    "min_images_per_class": 50,
    "min_initial_classes": 100,
    "class_delta_trigger": 5,
    "image_delta_trigger": 300,
    "min_release_top1": 0.85,
    "min_release_top3": 0.95,
    "min_class_accuracy": 0.75,
    "prune_min_loss": 2.20,
    "prune_max_confidence": 0.15,
    "max_prune_ratio": 0.15,
    "max_auto_prune_rounds": 2,
    "auto_activate_release": True,
    "quarantine_retention_days": 3,
}


def get_policy(conn) -> dict:
    try:
        row = conn.execute(text("SELECT * FROM pipeline_policy WHERE id = 1")).mappings().first()
        if row:
            return {**DEFAULT_POLICY, **{k: (float(v) if hasattr(v, "as_tuple") else v) for k, v in dict(row).items()}}
    except Exception:
        pass
    return dict(DEFAULT_POLICY)


def update_policy(conn, updates: dict, actor: str = "admin") -> dict:
    allowed = set(DEFAULT_POLICY.keys()) - {"id"}
    clean = {k: v for k, v in updates.items() if k in allowed}
    if clean:
        set_expr = ", ".join(f"{k} = :{k}" for k in clean)
        conn.execute(
            text(f"UPDATE pipeline_policy SET {set_expr}, updated_by = :actor WHERE id = 1"),
            {**clean, "actor": actor},
        )
    refresh_class_counts(conn)
    return get_policy(conn)


def evaluate_ingest_gate(conn, class_id: int, metrics: dict, policy: dict | None = None) -> tuple[str, str]:
    p = policy or get_policy(conn)
    if not p.get("auto_pipeline_enabled", True):
        return "PENDING", "MANUAL_MODE"

    if min(int(metrics["width"]), int(metrics["height"])) < int(p["min_resolution_px"]):
        return "REJECT", "AUTO_LOW_RESOLUTION"
    if float(metrics["luma"]) < float(p["min_luma"]) or float(metrics["luma"]) > float(p["max_luma"]):
        return "REJECT", "AUTO_BAD_EXPOSURE"
    if float(metrics["blur_score"]) < float(p["min_blur_score"]):
        return "REJECT", "AUTO_BLURRY_IMAGE"

    max_dist = int(p["max_phash_hamming"])
    if max_dist >= 0 and metrics.get("phash") is not None:
        existing = conn.execute(
            text("""
            SELECT i.phash FROM image_object i
            JOIN class_assignment a ON a.image_id = i.id
            JOIN image_quality q ON q.image_id = i.id
            WHERE a.food_class_id = :cid AND q.status = 'PASS' AND i.phash IS NOT NULL
            """),
            {"cid": class_id},
        ).scalars().all()
        for old_h in existing:
            if hamming_distance(metrics["phash"], old_h) <= max_dist:
                return "REJECT", "AUTO_DUPLICATE_PHASH"

    return "PASS", "AUTO_GATE_PASSED"


def preprocess_single_class(conn, class_id: int, object_root: Path) -> dict:
    policy = get_policy(conn)
    rows = conn.execute(
        text("""
        SELECT i.id, i.storage_key, i.width_px, i.height_px, i.phash, i.blur_score, q.status
        FROM image_object i
        JOIN class_assignment a ON a.image_id = i.id
        JOIN image_quality q ON q.image_id = i.id
        WHERE a.food_class_id = :cid AND i.file_exists = TRUE
        ORDER BY i.id ASC
        """),
        {"cid": class_id},
    ).mappings().all()

    seen_phashes: list[int] = []
    rejected = 0
    approved = 0
    for r in rows:
        if r["status"] == "REJECT":
            continue
        reason = None
        if min(int(r["width_px"]), int(r["height_px"])) < int(policy["min_resolution_px"]):
            reason = "AUTO_LOW_RESOLUTION"
        elif r["blur_score"] is not None and float(r["blur_score"]) < float(policy["min_blur_score"]):
            reason = "AUTO_BLURRY_IMAGE"
        elif r["phash"] is not None:
            for prev_h in seen_phashes:
                if hamming_distance(int(r["phash"]), prev_h) <= int(policy["max_phash_hamming"]):
                    reason = "AUTO_DUPLICATE_PHASH"
                    break
        if reason:
            rejected += 1
            conn.execute(
                text("UPDATE image_quality SET status='REJECT', reason_code=:rc, checked_at=UTC_TIMESTAMP(6) WHERE image_id=:id"),
                {"rc": reason, "id": r["id"]},
            )
        else:
            if r["phash"] is not None:
                seen_phashes.append(int(r["phash"]))
            if r["status"] != "PASS":
                approved += 1
                conn.execute(
                    text("UPDATE image_quality SET status='PASS', reason_code='CLASS_PREPROCESSED', checked_at=UTC_TIMESTAMP(6) WHERE image_id=:id"),
                    {"id": r["id"]},
                )
    refresh_class_counts(conn, class_id)
    return {"classId": class_id, "scanned": len(rows), "newlyApproved": approved, "rejected": rejected}


def maybe_trigger_auto_snapshot_and_job(engine, object_root: Path) -> dict:
    with engine.begin() as conn:
        policy = get_policy(conn)
        if not policy.get("auto_pipeline_enabled", True):
            return {"triggered": False, "reason": "AUTO_PIPELINE_DISABLED"}

        reconcile_filesystem(conn, object_root)

        running = conn.execute(
            text("SELECT id FROM training_job WHERE status IN ('QUEUED','RUNNING') LIMIT 1")
        ).scalar_one_or_none()
        if running:
            return {"triggered": False, "reason": "JOB_IN_PROGRESS", "jobId": int(running)}

        stats = conn.execute(
            text("""
            SELECT COUNT(*) AS active_cls, COALESCE(SUM(pass_count), 0) AS total_pass
            FROM food_class WHERE status = 'ACTIVE'
            """)
        ).mappings().one()
        active_cls = int(stats["active_cls"] or 0)
        total_pass = int(stats["total_pass"] or 0)

        if active_cls < int(policy["min_initial_classes"]):
            return {
                "triggered": False,
                "reason": "WAITING_INITIAL_CLASSES",
                "activeClasses": active_cls,
                "requiredClasses": int(policy["min_initial_classes"]),
            }

        last_snap = conn.execute(
            text("""
            SELECT s.id, s.image_count, COUNT(DISTINCT si.food_class_id) AS cls_cnt
            FROM dataset_snapshot s
            LEFT JOIN dataset_snapshot_item si ON si.snapshot_id = s.id
            WHERE s.status = 'COMPLETED'
            GROUP BY s.id, s.image_count
            ORDER BY s.id DESC LIMIT 1
            """)
        ).mappings().first()

        should_trigger = False
        if not last_snap:
            should_trigger = True
        else:
            cls_delta = active_cls - int(last_snap["cls_cnt"] or 0)
            img_delta = total_pass - int(last_snap["image_count"] or 0)
            if cls_delta >= int(policy["class_delta_trigger"]) or img_delta >= int(policy["image_delta_trigger"]):
                should_trigger = True

        if not should_trigger:
            return {"triggered": False, "reason": "DELTA_THRESHOLD_NOT_MET"}

    from app.platform import create_snapshot, SnapshotCreate
    token_hdr = "Bearer " + os.getenv("ADMIN_TOKEN", "")
    snap = create_snapshot(
        SnapshotCreate(
            name=f"auto-v3-{active_cls}cls-{total_pass}imgs",
            splitSeed=42,
            trainRatio=0.8,
            validationRatio=0.1,
            actor="auto_orchestrator",
            onlyActiveClasses=True,
        ),
        authorization=token_hdr,
    )
    with engine.begin() as conn:
        cfg = json.dumps({"epochs": 30, "batchSize": 16, "imageSize": 224, "finetuneLearningRate": 1e-4})
        res = conn.execute(
            text("""
            INSERT INTO training_job
            (snapshot_id, model_family, config_json, status, requested_by, max_attempts, prune_round)
            VALUES (:sid, 'efficientnet_lite0', :cfg, 'QUEUED', 'auto_orchestrator', 3, 0)
            """),
            {"sid": snap["snapshotId"], "cfg": cfg},
        )
        return {"triggered": True, "snapshotId": snap["snapshotId"], "jobId": res.lastrowid}


def handle_post_training_lifecycle(
    engine,
    job_id: int,
    keras_model_path: str,
    tflite_model_path: str,
    validation: dict,
    object_root: Path,
    cache_root: Path | None = None,
) -> dict:
    with engine.begin() as conn:
        policy = get_policy(conn)
        job = conn.execute(text("SELECT * FROM training_job WHERE id = :id"), {"id": job_id}).mappings().one()
        sid = int(job["snapshot_id"])
        prune_round = int(job.get("prune_round") or 0)

        cls_rows = conn.execute(
            text("""
            SELECT DISTINCT food_class_id FROM dataset_snapshot_item
            WHERE snapshot_id = :sid ORDER BY food_class_id
            """),
            {"sid": sid},
        ).scalars().all()
        idx_to_cid = {idx: int(cid) for idx, cid in enumerate(cls_rows)}

        per_class = validation.get("perClass") or {}
        min_cls_acc = float(policy["min_class_accuracy"])
        weak_cids: list[int] = []

        for idx_str, stat in per_class.items():
            cid = idx_to_cid.get(int(idx_str))
            acc = float(stat.get("accuracy", 0.0))
            if cid is not None:
                conn.execute(
                    text("UPDATE food_class SET last_accuracy = :acc WHERE id = :cid"),
                    {"acc": round(acc, 4), "cid": cid},
                )
                if acc < min_cls_acc:
                    weak_cids.append(cid)

        overall_top1 = float(validation.get("holdoutAccuracy", 0.0))
        overall_top3 = float(validation.get("top3Accuracy", 0.0))
        gate_ok = (
            bool(validation.get("numericConversionPassed", True))
            and overall_top1 >= float(policy["min_release_top1"])
            and overall_top3 >= float(policy["min_release_top3"])
            and len(weak_cids) == 0
        )

    if gate_ok or not policy.get("auto_pipeline_enabled", True):
        if validation.get("passed"):
            try:
                from app.release_builder import publish
                ver_tag = f"v3.{len(cls_rows)}.{job_id}"
                rel = publish(job_id, ver_tag, tflite_model_path, validation)
                with engine.begin() as conn:
                    if policy.get("auto_activate_release", True):
                        conn.execute(
                            text("UPDATE model_release SET status='APPROVED', approved_by='auto_orchestrator' WHERE id=:id"),
                            {"id": rel["releaseId"]},
                        )
                        ch = conn.execute(
                            text("SELECT active_release_id FROM release_channel WHERE channel_name='stable' FOR UPDATE")
                        ).mappings().first()
                        conn.execute(
                            text("""
                            UPDATE release_channel
                            SET active_release_id=:id, revision=revision+1, updated_by='auto_orchestrator', updated_at=UTC_TIMESTAMP(6)
                            WHERE channel_name='stable'
                            """),
                            {"id": rel["releaseId"]},
                        )
                        conn.execute(
                            text("""
                            INSERT INTO release_activation_event (channel_name, from_release_id, to_release_id, actor)
                            VALUES ('stable', :old, :new, 'auto_orchestrator')
                            """),
                            {"old": ch["active_release_id"] if ch else None, "new": rel["releaseId"]},
                        )
                    gc_res = run_storage_gc(conn, object_root, cache_root)
                return {"lifecycleAction": "AUTO_RELEASED", "release": rel, "gc": gc_res}
            except Exception as ex:
                return {"lifecycleAction": "RELEASE_SKIPPED", "error": str(ex)}
        return {"lifecycleAction": "COMPLETED_WITHOUT_AUTO_RELEASE"}

    if prune_round >= int(policy["max_auto_prune_rounds"]):
        return {"lifecycleAction": "MAX_PRUNE_ROUNDS_EXCEEDED", "weakClassIds": weak_cids}

    pruned_info = _auto_prune_noisy_images(
        engine, job_id, keras_model_path, weak_cids, idx_to_cid, object_root, policy
    )

    from app.platform import create_snapshot, SnapshotCreate
    token_hdr = "Bearer " + os.getenv("ADMIN_TOKEN", "")
    new_snap = create_snapshot(
        SnapshotCreate(
            name=f"auto-clean-job{job_id}-r{prune_round + 1}",
            splitSeed=42 + prune_round + 1,
            trainRatio=0.8,
            validationRatio=0.1,
            actor="auto_pruner",
            onlyActiveClasses=True,
        ),
        authorization=token_hdr,
    )
    with engine.begin() as conn:
        res = conn.execute(
            text("""
            INSERT INTO training_job
            (snapshot_id, model_family, config_json, status, requested_by, max_attempts, prune_round, parent_job_id)
            VALUES (:sid, :fam, :cfg, 'QUEUED', 'auto_pruner', 3, :pr, :pjid)
            """),
            {
                "sid": new_snap["snapshotId"],
                "fam": job["model_family"],
                "cfg": job["config_json"] if isinstance(job["config_json"], str) else json.dumps(job["config_json"]),
                "pr": prune_round + 1,
                "pjid": job_id,
            },
        )
        run_storage_gc(conn, object_root, None)
        return {
            "lifecycleAction": "AUTO_PRUNED_AND_REQUEUED",
            "pruned": pruned_info,
            "newSnapshotId": new_snap["snapshotId"],
            "newJobId": res.lastrowid,
        }


def _auto_prune_noisy_images(
    engine,
    job_id: int,
    keras_model_path: str,
    weak_cids: list[int],
    idx_to_cid: dict[int, int],
    object_root: Path,
    policy: dict,
) -> dict:
    if not weak_cids or not Path(keras_model_path).is_file():
        return {"prunedCount": 0}

    import numpy as np
    import tensorflow as tf
    from app.inference_contract import preprocess_image

    cid_to_idx = {cid: idx for idx, cid in idx_to_cid.items()}
    model = tf.keras.models.load_model(str(keras_model_path), compile=False)
    img_size = int(model.input_shape[1])

    max_conf = float(policy["prune_max_confidence"])
    min_loss = float(policy["prune_min_loss"])
    max_ratio = float(policy["max_prune_ratio"])

    total_pruned = 0
    with engine.begin() as conn:
        for cid in weak_cids:
            target_idx = cid_to_idx.get(cid)
            if target_idx is None:
                continue
            rows = conn.execute(
                text("""
                SELECT i.id, i.storage_key
                FROM image_object i
                JOIN class_assignment a ON a.image_id = i.id
                JOIN image_quality q ON q.image_id = i.id
                WHERE a.food_class_id = :cid AND q.status = 'PASS' AND i.file_exists = TRUE
                """),
                {"cid": cid},
            ).mappings().all()

            candidates = []
            for r in rows:
                p = (object_root / r["storage_key"]).resolve()
                if not p.is_file():
                    continue
                try:
                    arr = preprocess_image(p.read_bytes(), img_size)[None, ...]
                    probs = np.asarray(model(arr, training=False))[0]
                    target_prob = float(np.clip(probs[target_idx], 1e-7, 1.0))
                    loss = float(-np.log(target_prob))
                    pred_idx = int(np.argmax(probs))
                    pred_cid = idx_to_cid.get(pred_idx, cid)
                    is_noisy = (pred_idx != target_idx) and (target_prob < max_conf) and (loss >= min_loss)

                    conn.execute(
                        text("""
                        UPDATE image_quality
                        SET last_job_id = :jid, last_loss = :loss, last_confidence = :conf,
                            pred_class_id = :pcid, is_noisy_suspect = :noisy
                        WHERE image_id = :iid
                        """),
                        {
                            "jid": job_id,
                            "loss": round(loss, 5),
                            "conf": round(target_prob, 4),
                            "pcid": pred_cid,
                            "noisy": is_noisy,
                            "iid": r["id"],
                        },
                    )
                    if is_noisy:
                        candidates.append((loss, int(r["id"])))
                except Exception:
                    continue

            candidates.sort(reverse=True)
            cap = max(1, int(len(rows) * max_ratio))
            to_reject = [iid for _, iid in candidates[:cap]]
            if to_reject:
                conn.execute(
                    text("""
                    UPDATE image_quality
                    SET status = 'REJECT', reason_code = 'AUTO_PRUNED_HIGH_LOSS', checked_at = UTC_TIMESTAMP(6)
                    WHERE image_id IN :ids
                    """).bindparams(bindparam("ids", expanding=True)),
                    {"ids": to_reject},
                )
                total_pruned += len(to_reject)

        refresh_class_counts(conn)
    return {"prunedCount": total_pruned, "evaluatedWeakClasses": len(weak_cids)}
