"""Phase 3 §10.3 fallback using SQLite and real local storage."""
import json
import sqlite3
from datetime import datetime
from io import BytesIO
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, event, text
from sqlalchemy.pool import StaticPool

from app.db.transactions import transaction
from app.evaluation.golden_runner import record_golden_predictions
from app.main import app
from app.snapshot.service import create_snapshot, freeze
from app.storage.adapter import LocalFileSystemAdapter


@pytest.fixture
def pipeline(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    engine = create_engine("sqlite://", poolclass=StaticPool,
                           connect_args={"check_same_thread": False,
                                         "detect_types": sqlite3.PARSE_DECLTYPES})

    @event.listens_for(engine, "before_cursor_execute", retval=True)
    def sqlite_statement(conn, cursor, statement, parameters, context, executemany):
        # Tests are single writer. MySQL row locks require separate integration coverage.
        return statement.rstrip().removesuffix(" FOR UPDATE"), parameters

    schema = (
        "food_class (class_id TEXT, current_version_id TEXT, lifecycle_state TEXT)",
        "image_object (image_id TEXT PRIMARY KEY, sha256 TEXT UNIQUE, object_key TEXT, "
        "source_type TEXT, mime_type TEXT, byte_size INT, capture_metadata TEXT)",
        "class_assignment (assignment_id TEXT PRIMARY KEY, image_id TEXT, class_version_id TEXT, "
        "valid_from DATETIME, valid_to DATETIME, label_source TEXT)",
        "pipeline_run_ledger (ledger_id TEXT PRIMARY KEY, run_id TEXT, entity_type TEXT, "
        "entity_id TEXT, from_state TEXT, to_state TEXT, actor_type TEXT, trigger_name TEXT, "
        "occurred_at DATETIME, idempotency_key TEXT UNIQUE, event_type TEXT, trigger_reason TEXT)",
        "dataset_snapshot (snapshot_id TEXT PRIMARY KEY, state TEXT, split_seed INT, "
        "config_version_id TEXT, preprocess_contract_id TEXT, class_map_hash TEXT, "
        "item_count INT, created_by TEXT, state_changed_at DATETIME, manifest_hash TEXT)",
        "dataset_snapshot_item (item_id TEXT PRIMARY KEY, snapshot_id TEXT, image_id TEXT, "
        "assignment_id TEXT, split TEXT, item_hash TEXT)",
        "dynamic_config_version (version_id TEXT PRIMARY KEY, namespace TEXT, version_no INT, "
        "base_version_id TEXT, state TEXT, content_hash TEXT, published_at TIMESTAMP)",
        "dynamic_config_entry (entry_id TEXT PRIMARY KEY, namespace TEXT, key TEXT, "
        "value_json TEXT, type TEXT, version_id TEXT)",
        "training_run (run_id TEXT PRIMARY KEY, snapshot_id TEXT, config_version_id TEXT, "
        "config_version_bound_at DATETIME, cycle_id TEXT, iteration_no INT, parent_run_id TEXT, "
        "phase_statuses TEXT, checkpoint_refs TEXT, status TEXT, phase_plan TEXT, trigger_reason TEXT, "
        "source_run_id TEXT, source_artifact_hash TEXT, backbone_hash TEXT, "
        "exclusion_approval_event_id TEXT, target_class_version_ids TEXT, "
        "source_merge_version_id TEXT, source_impact_report_id TEXT)",
        "config_version_propagation_sample (sample_id TEXT PRIMARY KEY, version_id TEXT, "
        "consumer_type TEXT, bound_at DATETIME, propagation_seconds REAL)",
        "golden_set_version (golden_version_id TEXT PRIMARY KEY)",
        "evaluation_run (evaluation_id TEXT PRIMARY KEY, training_run_id TEXT, release_id TEXT, "
        "evaluation_type TEXT, status TEXT, config_version_id TEXT, finished_at DATETIME)",
        "confusion_matrix_entry (entry_id TEXT PRIMARY KEY, evaluation_id TEXT, scope_type TEXT, "
        "scope_id TEXT, true_class_version_id TEXT, predicted_class_version_id TEXT, "
        "count INT, sample_ref_hash TEXT)",
        "bleed_candidate (candidate_id TEXT PRIMARY KEY, evaluation_id TEXT, class_version_id TEXT, "
        "formula_version TEXT, score_f REAL, contributing_classes TEXT, operator_decision TEXT)",
        "tflite_evaluation_result (evaluation_id TEXT PRIMARY KEY, golden_version_id TEXT, "
        "golden_evaluation_id TEXT, artifact_hash TEXT, per_class TEXT)",
        "model_meta (artifact_hash TEXT PRIMARY KEY, preprocess_contract_hash TEXT, class_map_hash TEXT)",
        "device_certification_matrix (matrix_version INT, state TEXT)",
        "model_release (release_id TEXT PRIMARY KEY, training_run_id TEXT, golden_version_id TEXT, "
        "artifact_hash TEXT UNIQUE, status TEXT, created_at DATETIME)",
        "release_meta (release_id TEXT PRIMARY KEY, preprocess_contract_hash TEXT, label_map_hash TEXT, "
        "device_matrix_version INT, gate_flags TEXT, policy_version INT, exception_scope TEXT)",
        "approval_event (approval_event_id TEXT PRIMARY KEY, approval_type TEXT, subject_type TEXT, "
        "subject_id TEXT, actor_id TEXT, decision TEXT, reason TEXT, evidence_refs TEXT, created_at DATETIME)",
        "release_approval (release_approval_id TEXT PRIMARY KEY, release_id TEXT, approval_event_id TEXT, "
        "decision TEXT, exception_scope TEXT, exclusion_strategy TEXT, exclusion_target_class_ids TEXT, "
        "created_at DATETIME)",
        "release_activation_lock (lock_id INT PRIMARY KEY)",
    )
    with engine.begin() as conn:
        for table in schema:
            conn.execute(text(f"CREATE TABLE {table}"))

    monkeypatch.setattr(app.state, "services", {
        "engine": engine,
        "storage": LocalFileSystemAdapter(tmp_path),
        "verify_token": lambda _: "cycle-1-operator",
        "capability_resolver": lambda actor, capability, scope: True,
    })
    try:
        with TestClient(app, headers={"Authorization": "Bearer cycle-1-fixture"}) as client:
            yield client, engine, tmp_path
    finally:
        engine.dispose()


def test_upload_freeze_and_queue_training(pipeline):
    client, engine, storage_path = pipeline
    class_id, class_version, config, contract = (str(uuid4()) for _ in range(4))
    with transaction(engine) as session:
        session.execute(text("INSERT INTO food_class VALUES (:id, :version, 'active')"),
                        {"id": class_id, "version": class_version})
        session.execute(text("""
            INSERT INTO dynamic_config_version (version_id, namespace, state, published_at)
            VALUES (:id, 'training', 'published', :now)
        """), {"id": config, "now": datetime(2026, 1, 1)})

    files = []
    for shade in range(10):
        encoded = BytesIO()
        Image.new("L", (2, 2), shade).save(encoded, "PNG")
        files.append(("files", (f"{shade}.png", encoded.getvalue(), "image/png")))
    imported = client.post("/api/v1/images/import", data={"class_version_id": class_version}, files=files)
    assert imported.status_code == 201, imported.text
    assert imported.json()["imported"] == 10
    assert sum(path.is_file() for path in storage_path.rglob("*")) == 10

    # No snapshot route currently exposes the production snapshot service.
    with transaction(engine) as session:
        assert session.execute(text("""
            SELECT COUNT(*) FROM class_assignment WHERE class_version_id=:id AND valid_to IS NULL
        """), {"id": class_version}).scalar_one() == 10
        snapshot = create_snapshot(
            session, [class_id], [class_version], 42, {}, config, contract,
            "training", "cycle-1-operator",
        )
        manifest = freeze(session, snapshot)
    with transaction(engine) as session:
        assert len(manifest) == 64
        assert freeze(session, snapshot) == manifest
        assert dict(session.execute(text("""
            SELECT split, COUNT(*) FROM dataset_snapshot_item WHERE snapshot_id=:id GROUP BY split
        """), {"id": snapshot}).all()) == {"train": 8, "validation": 1, "test": 1}

    response = client.post("/api/v1/training", json={
        "snapshot_id": snapshot,
        "config_version_id": config,
        "phase_plan": "classifier_only_finetune",
        "trigger_reason": "user_request",
    })
    assert response.status_code == 201, response.text
    run_id = response.json()["run_id"]
    with transaction(engine) as session:
        assert session.execute(text("""
            SELECT status FROM training_run WHERE run_id=:id
        """), {"id": run_id}).scalar_one() == "queued"
        assert session.execute(text("""
            SELECT to_state FROM pipeline_run_ledger WHERE entity_id=:id AND event_type='run_created'
        """), {"id": run_id}).scalar_one() == "queued"


def test_release_build_applies_published_config_and_activation_requires_evidence(pipeline):
    client, engine, _ = pipeline
    # Two separate artifacts use the same quality evidence to isolate the config change.
    metrics = json.dumps({label: {"support": 5, "f1": 0.77, "accuracy_drop": 0.0}
                          for label in ("a", "b")})
    with transaction(engine) as session:
        session.execute(text("INSERT INTO golden_set_version VALUES ('golden')"))
        session.execute(text("INSERT INTO device_certification_matrix VALUES (1, 'certified')"))
        session.execute(text("INSERT INTO release_activation_lock VALUES (1)"))
        for run in ("before", "after"):
            params = {"run": run, "golden_eval": f"{run}-golden", "tflite_eval": f"{run}-tflite",
                      "artifact": f"{run}-artifact", "metrics": metrics}
            session.execute(text("""
                INSERT INTO training_run (run_id,status,trigger_reason)
                VALUES (:run,'succeeded','user_request')
            """), params)
            session.execute(text("""
                INSERT INTO evaluation_run (evaluation_id,training_run_id,evaluation_type,status)
                VALUES (:golden_eval,:run,'golden','queued'),
                       (:tflite_eval,:run,'tflite_consistency','succeeded')
            """), params)
            record_golden_predictions(session, params["golden_eval"], "golden",
                                      [("a", "a")] * 5 + [("b", "b")] * 5, ["a", "b"])
            assert session.execute(text("""
                SELECT SUM(count) FROM confusion_matrix_entry WHERE evaluation_id=:golden_eval
            """), params).scalar_one() == 10
            session.execute(text("""
                INSERT INTO tflite_evaluation_result VALUES (:tflite_eval,'golden',:golden_eval,:artifact,:metrics)
            """), params)
            session.execute(text("INSERT INTO model_meta VALUES (:artifact,'contract','labels')"), params)

    before = client.post("/api/v1/releases/build", json={
        "training_run_id": "before", "golden_version_id": "golden",
    })
    assert before.status_code == 201, before.text
    assert before.json()["status"] == "blocked"
    assert before.json()["gate_flags"]["c1_passed"] is False

    config = client.put("/api/v1/config/release", json={
        "base_version_id": None, "values": {"min_class_accuracy": 0.75},
    })
    assert config.status_code == 200, config.text
    after = client.post("/api/v1/releases/build", json={
        "training_run_id": "after", "golden_version_id": "golden",
    })
    assert after.status_code == 201, after.text
    assert after.json()["status"] == "candidate"
    assert after.json()["gate_flags"]["c1_passed"] is True
    release_id = after.json()["release_id"]
    with transaction(engine) as session:
        flags = session.execute(text("SELECT gate_flags FROM release_meta WHERE release_id=:id"),
                                {"id": release_id}).scalar_one()
        assert json.loads(flags)["config_version_id"] == config.json()["version_id"]

    approval = client.post(f"/admin-api/releases/{release_id}/approve",
                           json={"decision": "approve", "reason": "Cycle 1 fixture"})
    assert approval.status_code == 201, approval.text
    activation = client.post(f"/admin-api/releases/{release_id}/activate",
                             json={"approval_event_id": approval.json()["approval_event_id"]})
    assert activation.status_code == 400
    with transaction(engine) as session:
        assert session.execute(text("SELECT status FROM model_release WHERE release_id=:id"),
                               {"id": release_id}).scalar_one() == "approved"
    applicability = client.get(f"/api/v1/releases/{release_id}/applicability?device_cert_id=fixture")
    assert applicability.status_code == 200, applicability.text
    assert applicability.json()["status"] == "approved"
    assert client.get(
        f"/api/v1/releases/{release_id}/applicability?device_cert_id=fixture",
        headers={"If-None-Match": applicability.headers["ETag"]},
    ).status_code == 304


def test_golden_evaluation_persists_bleed_candidate(pipeline):
    _, engine, _ = pipeline
    with transaction(engine) as session:
        session.execute(text("INSERT INTO golden_set_version VALUES ('golden')"))
        session.execute(text("""
            INSERT INTO evaluation_run (evaluation_id,evaluation_type,status)
            VALUES ('eval','golden','queued')
        """))
        record_golden_predictions(session, "eval", "golden",
                                  [("a", "a")] * 10 + [("b", "a")] * 5 + [("c", "a")] * 5,
                                  ["a", "b", "c"])

    with transaction(engine) as session:
        candidate = session.execute(text("""
            SELECT class_version_id, operator_decision, contributing_classes, score_f
            FROM bleed_candidate WHERE evaluation_id='eval'
        """)).mappings().one()
    assert candidate["class_version_id"] == "a"
    assert candidate["operator_decision"] == "pending"
    assert json.loads(candidate["contributing_classes"]) == ["b", "c"]
    assert candidate["score_f"] == pytest.approx(0.5)
