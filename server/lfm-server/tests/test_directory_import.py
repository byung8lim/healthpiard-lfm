"""TC-INGEST-02: import a directory archive and map its valid images."""
from io import BytesIO
from contextlib import nullcontext
from uuid import uuid4
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.main import app
from app.api.routes import images
from app.pipeline.loading import LoadingService
from app.storage.adapter import LocalFileSystemAdapter


def test_import_zip_maps_valid_images(monkeypatch):
    # Given an authenticated curator and a ZIP with one valid and one invalid file
    picture = BytesIO()
    Image.new("RGB", (2, 2)).save(picture, "PNG")
    archive = BytesIO()
    with ZipFile(archive, "w") as zf:
        zf.writestr("folder/valid.png", picture.getvalue())
        zf.writestr("folder/invalid.txt", "invalid")
    captured = []

    class Loader:
        def __init__(self, session, storage):
            pass

        def import_images(self, class_version_id, images, duplicate_policy):
            captured.extend(images)
            assert class_version_id == target
            assert duplicate_policy == "skip"
            return {"imported": 1, "duplicates": 0}

    target = str(uuid4())
    monkeypatch.setattr(images, "LoadingService", Loader)
    monkeypatch.setattr(images, "transaction", lambda _: nullcontext())
    monkeypatch.setattr(app.state, "services", {
        "verify_token": lambda _: "curator",
        "capability_resolver": lambda actor, capability, scope: capability == "image.write",
        "engine": object(),
        "storage": object(),
    })

    # When the directory archive is submitted through the public endpoint
    response = TestClient(app).post(
        "/api/v1/images/import",
        headers={"Authorization": "Bearer test"},
        data={"class_version_id": target},
        files={"files": ("folder.zip", archive.getvalue(), "application/zip")},
    )

    # Then only the valid image is passed to the loader and the rejection is visible
    assert response.status_code == 201
    assert response.json()["imported"] == 1
    assert response.json()["rejected"] == [{"name": "folder/invalid.txt", "reason": "unsupported_image"}]
    assert captured == [{"bytes": picture.getvalue(), "mime_type": "image/png", "source_type": "directory"}]


def test_directory_import_persists_assignments_and_deduplicates(tmp_path):
    # Given ten input images and an active class in the database
    engine = create_engine("sqlite://")
    class_version_id = str(uuid4())
    with Session(engine) as session, session.begin():
        for ddl in (
            "CREATE TABLE food_class (class_id TEXT, current_version_id TEXT, lifecycle_state TEXT)",
            "CREATE TABLE image_object (image_id TEXT PRIMARY KEY, sha256 TEXT UNIQUE, object_key TEXT, "
            "source_type TEXT, mime_type TEXT, byte_size INT, capture_metadata TEXT)",
            "CREATE TABLE class_assignment (assignment_id TEXT PRIMARY KEY, image_id TEXT, "
            "class_version_id TEXT, valid_from DATETIME, valid_to DATETIME, label_source TEXT)",
            "CREATE TABLE pipeline_run_ledger (ledger_id TEXT, run_id TEXT, entity_type TEXT, "
            "entity_id TEXT, from_state TEXT, to_state TEXT, actor_type TEXT, trigger_name TEXT, "
            "occurred_at DATETIME, idempotency_key TEXT)",
        ):
            session.execute(text(ddl))
        session.execute(text("INSERT INTO food_class VALUES ('class', :version, 'active')"),
                        {"version": class_version_id})
        payload = []
        for shade in range(10):
            encoded = BytesIO()
            Image.new("L", (2, 2), shade).save(encoded, "PNG")
            payload.append({"bytes": encoded.getvalue(), "mime_type": "image/png",
                            "source_type": "directory"})
        store = LocalFileSystemAdapter(tmp_path)
        loader = LoadingService(session, store)

        # When the same directory is imported twice
        assert loader.import_images(class_version_id, payload, "skip")["imported"] == 10
        assert loader.import_images(class_version_id, payload, "skip")["duplicates"] == 10

        # Then files, image IDs and active assignments are deduplicated
        assert session.execute(text("SELECT COUNT(*) FROM image_object")).scalar_one() == 10
        assert session.execute(text(
            "SELECT COUNT(*) FROM class_assignment WHERE class_version_id=:version AND valid_to IS NULL"
        ), {"version": class_version_id}).scalar_one() == 10
        assert sum(path.is_file() for path in tmp_path.rglob("*")) == 10
