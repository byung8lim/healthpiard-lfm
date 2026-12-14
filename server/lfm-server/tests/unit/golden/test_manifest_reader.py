import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.golden.manifest_reader import GoldenItem, GoldenManifestReader


@pytest.mark.parametrize("minimum, byte_hash", [(1, "abc"), (2, "abc"), (1, "wrong")])
def test_read_manifest_using_joined_schema(minimum, byte_hash):
    with Session(create_engine("sqlite://")) as session:
        for statement in (
            "CREATE TABLE golden_set_item (golden_version_id, image_id, assignment_id, byte_hash)",
            "CREATE TABLE image_object (image_id, object_key, sha256)",
            "CREATE TABLE class_assignment (assignment_id, image_id, class_version_id)",
            "CREATE TABLE dynamic_config_version (version_id, namespace, version_no, base_version_id, state, content_hash, published_at)",
            "CREATE TABLE dynamic_config_entry (entry_id, namespace, key, value_json, type, version_id)",
            "INSERT INTO image_object VALUES ('image', 'objects/image', 'abc')",
            "INSERT INTO class_assignment VALUES ('assignment', 'image', 'class')",
            "INSERT INTO dynamic_config_version VALUES ('cfg', 'golden_set', 1, NULL, 'published', '', NULL)",
        ):
            session.execute(text(statement))
        session.execute(text("INSERT INTO golden_set_item VALUES ('v', 'image', 'assignment', :hash)"), {"hash": byte_hash})
        session.execute(text("""
            INSERT INTO dynamic_config_entry VALUES ('entry', 'golden_set', 'min_items_per_class', :min, 'int', 'cfg')
        """), {"min": str(minimum)})
        reader = GoldenManifestReader(session)
        if byte_hash != "abc" or minimum > 1:
            with pytest.raises(ValueError):
                reader.load("v")
        else:
            assert reader.load("v") == [GoldenItem("objects/image", "abc", "class")]
