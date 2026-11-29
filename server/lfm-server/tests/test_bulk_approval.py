import pytest
from app.isolation.bulk_approval import BulkApprovalService, ConflictError

I = "00000000-0000-0000-0000-000000000001"
class Result:
    rowcount = 1
    def scalar_one(self): return 1
class Session:
    def __init__(self): self.calls=[]
    def execute(self, *args): self.calls.append(args); return Result()

def test_three_approval_modes():
    s=Session(); svc=BulkApprovalService(s); items=[{"isolation_id":I,"object_sha256":"a"*64,"content_sha256":"b"*64}]
    out=svc.create("hash",{"items":items,"scope_hash":__import__('app.isolation.scope_hash',fromlist=['compute_scope_hash']).compute_scope_hash(items)[0],"expected_count":1,"actor_id":"a"},"review","key")
    assert out["processed_ids_count"]==1
    assert svc.create("ids",{"items":items,"actor_id":"a"},"review","key2")["scope_item_count"]==1
    assert svc.create("manifest_ref",{"manifest_id":"m"},"review","key3")["manifest_id"]=="m"

def test_hash_mismatch_and_limit():
    svc=BulkApprovalService(Session()); item={"isolation_id":I,"object_sha256":"a"*64}
    with pytest.raises(ConflictError): svc.create("hash",{"items":[item],"scope_hash":"0","expected_count":1,"actor_id":"a"},"r","k")
    with pytest.raises(ValueError): svc.create("ids",{"items":[item]*1001,"actor_id":"a"},"r","k")
