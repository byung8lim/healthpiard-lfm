"""Train queued v4 runs and publish immutable Keras artifacts (P1, P2, P8)."""
from __future__ import annotations

import json
import logging
import os
import time
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import numpy as np
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from app.config.repository import ConfigRepository
from app.db.session import create_db_engine
from app.evaluation.orchestration import on_training_run_succeeded
from app.evaluation.preprocess_contract import preprocess_image, validate_contract
from app.golden.manifest_reader import GoldenItem
from app.storage.adapter import LocalFileSystemAdapter, StorageAdapter

try:
    import tensorflow as tf
except ImportError:
    tf = None

logger = logging.getLogger(__name__)


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def transition(session, run_id, previous, status, detail=None):
    session.execute(text("""
        INSERT INTO pipeline_run_ledger
            (ledger_id, run_id, entity_type, entity_id, from_state, to_state,
             actor_type, trigger_name, occurred_at, detail)
        VALUES (:id, :run, 'training_run', :run, :previous, :status,
                'system', 'training_worker', CURRENT_TIMESTAMP, :detail)
    """), {
        "id": str(uuid4()), "run": run_id, "previous": previous,
        "status": status, "detail": None if detail is None else canonical(detail).decode(),
    })


class TrainingWorker:
    def __init__(self, sessions, storage: StorageAdapter):
        self.sessions = sessions
        self.storage = storage

    def run_once(self) -> bool:
        with self.sessions.begin() as session:
            run = session.execute(text("""
                SELECT * FROM training_run WHERE status = 'queued'
                ORDER BY config_version_bound_at, run_id LIMIT 1 FOR UPDATE SKIP LOCKED
            """)).mappings().first()
            if run is None:
                return False
            run_id = run["run_id"]
            session.execute(text("""
                UPDATE training_run SET status = 'running', started_at = CURRENT_TIMESTAMP
                WHERE run_id = :run
            """), {"run": run_id})
            transition(session, run_id, "queued", "running")

        try:
            artifact = self.train(run)
            with self.sessions.begin() as session:
                session.execute(text("""
                    INSERT INTO model_meta
                        (model_meta_id, artifact_hash, preprocess_contract_id,
                         preprocess_contract_hash, class_map_hash, runtime_requirements)
                    VALUES (:meta_id, :artifact_hash, :contract_id,
                            :spec_hash, :class_map_hash, :runtime)
                """), artifact)
                updated = session.execute(text("""
                    UPDATE training_run SET status = 'succeeded', finished_at = CURRENT_TIMESTAMP,
                        model_artifact_hash = :artifact_hash, phase_statuses = :phases,
                        checkpoint_refs = :checkpoints
                    WHERE run_id = :run AND status = 'running'
                """), {**artifact, "run": run_id})
                if updated.rowcount != 1:
                    raise RuntimeError("Training run is no longer running")
                on_training_run_succeeded(session, run_id, artifact["evaluation_config_version_id"])
                transition(session, run_id, "running", "succeeded", {
                    "model_meta_id": artifact["meta_id"], "artifact_hash": artifact["artifact_hash"],
                })
        except Exception as error:
            logger.exception("Training run %s failed", run_id)
            with self.sessions.begin() as session:
                updated = session.execute(text("""
                    UPDATE training_run SET status = 'failed', finished_at = CURRENT_TIMESTAMP,
                        failure_code = :code WHERE run_id = :run AND status = 'running'
                """), {"run": run_id, "code": type(error).__name__[:80]})
                if updated.rowcount:
                    transition(session, run_id, "running", "failed", {"error": str(error)})
        return True

    def train(self, run) -> dict:
        if tf is None or not hasattr(tf, "keras"):
            raise RuntimeError("tensorflow-cpu is required for training")
        with self.sessions() as session:
            repo = ConfigRepository(session)
            settings = {
                entry.key: entry.value for entry in repo.entries(run["config_version_id"])
                if entry.namespace == "train"
            }
            quality_version = repo.latest("evaluation")
            if quality_version is None:
                raise ValueError("Published evaluation configuration is required")
            quality = {entry.key: entry.value for entry in repo.entries(quality_version.version_id)}
            thresholds = {
                key: quality[key] for key in ("min_top1_agreement", "min_accuracy", "min_top3")
            }
            snapshot = session.execute(text("""
                SELECT ds.split_seed, pc.contract_id, pc.spec_json, pc.spec_hash
                FROM dataset_snapshot ds JOIN preprocess_contract pc
                    ON pc.contract_id = ds.preprocess_contract_id
                WHERE ds.snapshot_id = :snapshot AND ds.state = 'frozen'
            """), {"snapshot": run["snapshot_id"]}).mappings().one()
            rows = session.execute(text("""
                SELECT i.object_key, i.sha256, ca.class_version_id
                FROM dataset_snapshot_item dsi
                JOIN image_object i ON i.image_id = dsi.image_id
                JOIN class_assignment ca ON ca.assignment_id = dsi.assignment_id
                    AND ca.image_id = dsi.image_id
                WHERE dsi.snapshot_id = :snapshot AND dsi.split = 'train'
                ORDER BY ca.class_version_id, i.sha256
            """), {"snapshot": run["snapshot_id"]}).mappings().all()

        spec = snapshot["spec_json"]
        if isinstance(spec, str):
            spec = json.loads(spec)
        if not validate_contract(spec, snapshot["spec_hash"])["valid"]:
            raise ValueError("Invalid preprocessing contract")
        classes = sorted({row["class_version_id"] for row in rows})
        if not classes:
            raise ValueError("Snapshot has no training images")
        targets = run["target_class_version_ids"]
        if isinstance(targets, str):
            targets = json.loads(targets)
        if targets:
            if not set(targets).issubset(classes):
                raise ValueError("Target class has no training images")
            classes = sorted(set(targets))
        class_indices = {name: index for index, name in enumerate(classes)}
        epochs = settings["epochs"]
        learning_rate = settings["learning_rate"]
        if type(epochs) is not int or epochs <= 0 or not np.isfinite(learning_rate) or learning_rate <= 0:
            raise ValueError("Invalid training epochs or learning rate")
        samples = [GoldenItem(**dict(row)) for row in rows if row["class_version_id"] in class_indices]
        features = np.stack([preprocess_image(item.read(self.storage), spec) for item in samples])
        labels = np.asarray([class_indices[item.class_version_id] for item in samples])
        tf.keras.utils.set_random_seed(snapshot["split_seed"])

        with TemporaryDirectory() as directory:
            path = Path(directory) / "model.keras"
            if run["phase_plan"] == "classifier_only_finetune":
                source = run["source_artifact_hash"]
                if not source:
                    raise ValueError("Classifier-only training requires a source artifact")
                source_key = f"models/{source}.keras"
                source_path = Path(directory) / "source.keras"
                source_path.write_bytes(GoldenItem(source_key, source, "").read(self.storage))
                source_metadata = json.loads(self.storage.get(f"{source_key}.json"))
                if spec != source_metadata["preprocess_contract"]:
                    raise ValueError("Source model preprocessing contract differs")
                old = tf.keras.models.load_model(source_path, compile=False)
                backbone = old.get_layer("backbone")
                backbone.trainable = False
            else:
                layers = tf.keras.layers
                backbone = tf.keras.Sequential([
                    layers.Input(shape=features.shape[1:]),
                    layers.Conv2D(32, 3, padding="same", activation="relu"),
                    layers.MaxPooling2D(),
                    layers.Conv2D(64, 3, padding="same", activation="relu"),
                    layers.GlobalAveragePooling2D(),
                ], name="backbone")

            inputs = tf.keras.Input(shape=features.shape[1:])
            classifier = tf.keras.layers.Dense(len(classes), activation="softmax", name="classifier")
            model = tf.keras.Model(inputs, classifier(backbone(inputs)))
            if run["phase_plan"] == "classifier_only_finetune":
                old_weights, old_bias = old.get_layer("classifier").get_weights()
                weights, bias = classifier.get_weights()
                old_indices = {name: index for index, name in enumerate(source_metadata["class_version_ids"])}
                for name in class_indices.keys() & old_indices.keys():
                    index, old_index = class_indices[name], old_indices[name]
                    weights[:, index], bias[index] = old_weights[:, old_index], old_bias[old_index]
                classifier.set_weights([weights, bias])

            def fit(current_model, phase_epochs):
                current_model.compile(
                    optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
                    loss="sparse_categorical_crossentropy",
                )
                current_model.fit(features, labels, epochs=phase_epochs, verbose=0)

            phases = {}
            if run["phase_plan"] == "full_pretrain_then_integrate":
                # Pretrain binary class heads on shared features, then integrate via softmax.
                pretrain = tf.keras.Model(
                    inputs, tf.keras.layers.Dense(len(classes), activation="sigmoid")(backbone(inputs))
                )
                pretrain.compile(
                    optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
                    loss="binary_crossentropy",
                )
                pretrain.fit(features, tf.one_hot(labels, len(classes)), epochs=epochs, verbose=0)
                phases["pretrain"] = "succeeded"
            fit(model, epochs)
            phases["classifier" if run["phase_plan"] == "classifier_only_finetune" else "integrate"] = "succeeded"
            model.save(path)
            data = path.read_bytes()

        artifact_hash = sha256(data).hexdigest()
        object_key = f"models/{artifact_hash}.keras"
        metadata = {
            "class_version_ids": classes, "preprocess_contract": spec,
            "output_kind": "probabilities",
        }
        self.storage.put(object_key, data)
        self.storage.put(f"{object_key}.json", canonical(metadata))
        return {
            "meta_id": str(uuid4()), "artifact_hash": artifact_hash,
            "evaluation_config_version_id": quality_version.version_id,
            "contract_id": snapshot["contract_id"], "spec_hash": snapshot["spec_hash"],
            "class_map_hash": sha256(canonical(classes)).hexdigest(),
            "runtime": canonical({
                **metadata, "object_key": object_key, "tensorflow": tf.__version__,
                "evaluation_config_version_id": quality_version.version_id,
                "evaluation_thresholds": thresholds,
            }).decode(),
            "phases": canonical(phases).decode(),
            "checkpoints": canonical({"keras": object_key, "metadata": f"{object_key}.json"}).decode(),
        }


def main():
    logging.basicConfig(level=logging.INFO)
    worker = TrainingWorker(
        sessionmaker(create_db_engine(), expire_on_commit=False),
        LocalFileSystemAdapter(os.environ["LFM_STORAGE_ROOT"]),
    )
    interval = float(os.environ.get("TRAINING_POLL_SECONDS", "5"))
    if interval <= 0:
        raise ValueError("TRAINING_POLL_SECONDS must be positive")
    while True:
        try:
            if worker.run_once():
                continue
        except OperationalError:
            logger.exception("Training queue database unavailable")
        time.sleep(interval)


if __name__ == "__main__":
    main()
