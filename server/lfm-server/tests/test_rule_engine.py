from app.isolation.rule_engine import IsolationRuleService

class Result:
    rowcount=1
    def mappings(self): return self
    def first(self): return {"rule_id":"r","query_spec":{"items":[{"isolation_id":"00000000-0000-0000-0000-000000000001","object_sha256":"a"*64}]},"max_items_per_execution":5,"approval_mode":MODE}
class Session:
    def __init__(self): self.calls=[]
    def execute(self,*args): self.calls.append(args); return Result()

def run(mode):
    global MODE
    MODE=mode; s=Session(); service=IsolationRuleService(s)
    execution=service.execute_rule("r","actor")
    return execution, s.calls

def test_execute_creates_manifest_and_auto_approves():
    _, calls=run("auto")
    assert any("isolation_bulk_manifest" in str(c[0]) and c[1].get("state") == "approved" for c in calls)

def test_operator_execution_waits_for_approval():
    _, calls=run("operator_required")
    assert any(c[1].get("status") == "awaiting_approval" for c in calls)

def test_create_rule_returns_id():
    class CreateSession:
        def execute(self,*args): return Result()
    assert len(IsolationRuleService(CreateSession()).create_rule("r",{},10,"auto","actor"))==36
