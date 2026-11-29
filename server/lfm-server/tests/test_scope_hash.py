import pytest
from app.isolation.scope_hash import compute_scope_hash, compute_content_manifest_hash

I1 = "00000000-0000-0000-0000-000000000001"
I2 = "00000000-0000-0000-0000-000000000002"

def test_hash_is_reproducible_and_sorted():
    a = [{"isolation_id": I2, "object_sha256": "B" * 64}, {"isolation_id": I1.upper(), "object_sha256": "a" * 64}]
    b = list(reversed(a))
    assert compute_scope_hash(a) == compute_scope_hash(b)
    assert compute_scope_hash(a)[1] == 2

def test_duplicate_and_empty_are_rejected():
    item = {"isolation_id": I1, "object_sha256": "a" * 64}
    with pytest.raises(ValueError): compute_scope_hash([])
    with pytest.raises(ValueError): compute_scope_hash([item, item])

def test_invalid_uuid_and_content_hash():
    with pytest.raises(ValueError): compute_scope_hash([{"isolation_id": "bad", "object_sha256": "a" * 64}])
    with pytest.raises(ValueError): compute_content_manifest_hash([{"isolation_id": I1, "content_sha256": "x"}])
