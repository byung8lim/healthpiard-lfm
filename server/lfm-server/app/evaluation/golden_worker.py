"""Run Golden inference and persist evidence for a queued TFLite evaluation."""
import hashlib
from io import BytesIO
import json
from uuid import uuid4

import numpy as np
from PIL import Image
from sqlalchemy import text

from app.config.repository import ConfigRepository
from .golden_runner import record_golden_predictions
from .preprocess_contract import input_dimensions, verify_contract_match
from .repository import EvaluationRepository
from .tflite_validation import infer_float32_models, record_golden_comparison


def run_golden_evaluation(session, storage, evaluation_id, golden_version_id, model_path, class_ids):
    """Consume a trusted training artifact and the approved immutable Golden manifest."""
    job = session.execute(text("""
        SELECT e.training_run_id, e.config_version_id, r.model_artifact_hash,
               r.target_class_version_ids, r.trigger_reason, r.snapshot_id,
               p.contract_id, p.spec_hash, p.spec_json
        FROM evaluation_run e
        JOIN training_run r ON r.run_id=e.training_run_id
        JOIN dataset_snapshot s ON s.snapshot_id=r.snapshot_id
        JOIN preprocess_contract p ON p.contract_id=s.preprocess_contract_id
        WHERE e.evaluation_id=:id AND e.evaluation_type='tflite_consistency'
          AND e.status='queued' AND r.status IN ('succeeded','evaluated') FOR UPDATE
    """), {"id": evaluation_id}).mappings().first()
    if not job:
        raise ValueError("a queued evaluation for a completed training run is required")
    with open(model_path, "rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != job["model_artifact_hash"]:
            raise ValueError("training artifact checksum mismatch")
    class_ids = tuple(class_ids)
    targets = job["target_class_version_ids"]
    if isinstance(targets, str):
        targets = json.loads(targets)
    if len(class_ids) != len(set(class_ids)) or set(class_ids) != set(targets):
        raise ValueError("the ordered model label map must cover the training targets")
    manifest = session.execute(text("""
        SELECT o.object_key, i.byte_hash, a.class_version_id, i.label_verification_state,
               g.preprocess_contract_hash
        FROM golden_set_item i
        JOIN golden_set_version g ON g.golden_version_id=i.golden_version_id
        JOIN image_object o ON o.image_id=i.image_id
        JOIN class_assignment a ON a.assignment_id=i.assignment_id
        WHERE g.golden_version_id=:golden AND g.state='approved'
          AND g.preprocess_contract_hash=:contract
        ORDER BY i.golden_item_id
    """), {"golden": golden_version_id, "contract": job["spec_hash"]}).mappings().all()
    samples = [item for item in manifest if item["class_version_id"] in class_ids]
    if len(samples) != len(manifest) and job["trigger_reason"] != "bleed_exclusion":
        raise ValueError("the model label map does not cover the Golden manifest")
    if not samples or any(item["label_verification_state"] != "verified" for item in manifest):
        raise ValueError("an approved, verified Golden manifest is required")
    spec = job["spec_json"]
    if isinstance(spec, str):
        spec = json.loads(spec)
    verify_contract_match(spec, job["spec_hash"], manifest[0]["preprocess_contract_hash"])

    release_config = ConfigRepository(session).latest("release")
    if release_config:
        session.execute(text("""
            UPDATE evaluation_run SET config_version_id=:config WHERE evaluation_id=:id
        """), {"config": release_config.version_id, "id": evaluation_id})

    def load_samples():
        for item in samples:
            data = storage.get(item["object_key"])
            if hashlib.sha256(data).hexdigest() != item["byte_hash"]:
                raise ValueError("Golden image checksum mismatch")
            yield item["class_version_id"], preprocess_golden_image(data, spec)

    try:
        artifact, truth, original, converted = infer_float32_models(model_path, class_ids, load_samples())
    except (ImportError, AttributeError, RuntimeError, ValueError, OSError):
        session.execute(text("""
            UPDATE evaluation_run SET status='failed', error_code='ERR_TFLITE',
                finished_at=CURRENT_TIMESTAMP WHERE evaluation_id=:id
        """), {"id": evaluation_id})
        return {"evaluation_id": evaluation_id, "status": "failed", "error_code": "ERR_TFLITE"}

    artifact_hash = hashlib.sha256(artifact).hexdigest()
    label_map = json.dumps(class_ids, separators=(",", ":")).encode()
    label_hash = hashlib.sha256(label_map).hexdigest()
    storage.put(f"objects/models/{artifact_hash}.tflite", artifact)
    storage.put(f"objects/models/{label_hash}.labels.json", label_map)
    session.execute(text("""
        INSERT INTO model_meta (model_meta_id, artifact_hash, preprocess_contract_id,
            preprocess_contract_hash, class_map_hash, runtime_requirements)
        VALUES (:id,:artifact,:contract,:spec,:labels,:runtime)
    """), {"id": str(uuid4()), "artifact": artifact_hash, "contract": job["contract_id"],
           "spec": job["spec_hash"], "labels": label_hash, "runtime": '{"dtype":"float32"}'})
    golden_id = str(uuid4())
    repository = EvaluationRepository(session)
    repository.create({"id": golden_id, "run": job["training_run_id"], "release": None,
                       "type": "golden", "trigger": "golden_worker", "config": job["config_version_id"]})
    result = record_golden_comparison(
        session, evaluation_id, golden_version_id, artifact_hash, truth, class_ids, original, converted,
        golden_evaluation_id=golden_id,
    )
    predictions = [(label, class_ids[max(range(len(scores)), key=scores.__getitem__)])
                   for label, scores in zip(truth, original, strict=True)]
    record_golden_predictions(session, golden_id, golden_version_id, predictions, class_ids)
    for entry in result["tflite"]["confusion_matrix"]:
        repository.add_matrix({"id": str(uuid4()), "evaluation": evaluation_id, "scope_type": "snapshot",
                               "scope_id": job["snapshot_id"], "true": entry.true_class_version_id,
                               "predicted": entry.predicted_class_version_id, "count": entry.count,
                               "sample": None})
    return {"evaluation_id": evaluation_id, "status": "succeeded", **result}


def preprocess_golden_image(data, spec):
    """Apply the stored RGB resize and normalization contract."""
    width, height = input_dimensions(spec)
    with Image.open(BytesIO(data)) as image:
        resized = image.convert("RGB").resize((width, height), Image.Resampling.BILINEAR)
        return np.asarray(resized, dtype=np.float32) / np.float32(255)


def main():
    import argparse
    from os import environ
    from pathlib import Path

    from app.db.session import create_db_engine
    from app.db.transactions import transaction
    from app.storage.adapter import LocalFileSystemAdapter

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evaluation_id")
    parser.add_argument("golden_version_id")
    parser.add_argument("model_path", type=Path)
    parser.add_argument("label_map", type=Path, help="JSON array of class version IDs in model output order")
    arguments = parser.parse_args()
    storage = LocalFileSystemAdapter(environ["LFM_STORAGE_ROOT"])
    labels = json.loads(arguments.label_map.read_text(encoding="utf-8"))
    if not isinstance(labels, list) or not all(isinstance(label, str) for label in labels):
        parser.error("label_map must contain a JSON array of class version IDs")
    engine = create_db_engine()
    try:
        with transaction(engine) as session:
            result = run_golden_evaluation(
                session, storage, arguments.evaluation_id, arguments.golden_version_id,
                arguments.model_path, labels,
            )
    finally:
        engine.dispose()
    print(json.dumps({key: result[key] for key in ("evaluation_id", "status")}))
    return int(result["status"] != "succeeded")


if __name__ == "__main__":
    raise SystemExit(main())
