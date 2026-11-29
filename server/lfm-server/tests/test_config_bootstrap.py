"""Cycle 3 config bootstrap idempotency tests; Phase 2 §2.6/§9.1, P2."""
from app.config import defaults
from scripts import bootstrap_config as bootstrap_module

def test_namespace_definitions_are_unique():
    all_keys=(*defaults.CYCLE1_DEFAULT_KEYS,*defaults.CYCLE2_DEFAULT_KEYS,*defaults.CYCLE2_DOMAIN_KEYS,*defaults.PIPELINE_QUALITY_KEYS)
    pairs=[(x["namespace"],x["key_name"]) for x in all_keys]
    assert len(pairs)==len(set(pairs))

def test_cycle1_defaults_are_available():
    keys={(x["namespace"],x["key_name"]) for x in (*defaults.CYCLE2_DOMAIN_KEYS,*defaults.CYCLE1_DEFAULT_KEYS)}
    assert {("class","min_accuracy"),("class","min_image_count"),("release","min_class_count")} <= keys

def test_bootstrap_is_idempotent(monkeypatch):
    published=[]
    class Repo:
        def __init__(self,session): pass
        def latest(self,namespace): return Version(namespace) if namespace in published else None
    class Version:
        def __init__(self,version_id): self.version_id=version_id
    def publish(session,namespace,base,values):
        assert namespace not in published
        published.append(namespace)
        return Version(namespace)
    monkeypatch.setattr(bootstrap_module,"ConfigRepository",Repo)
    monkeypatch.setattr(bootstrap_module,"publish_namespace",publish)
    first=bootstrap_module.bootstrap_config(object())
    second=bootstrap_module.bootstrap_config(object())
    assert first==second
    assert len(published)==len(set(published))

def test_bootstrap_publishes_namespace_groups(monkeypatch):
    seen=[]
    class Repo:
        def __init__(self,session): pass
        def latest(self,namespace): return None
    class Version:
        def __init__(self,version_id): self.version_id=version_id
    monkeypatch.setattr(bootstrap_module,"ConfigRepository",Repo)
    monkeypatch.setattr(bootstrap_module,"publish_namespace",lambda s,n,b,v:(seen.append((n,v)) or Version(n)))
    result=bootstrap_module.bootstrap_config(object())
    assert set(result)=={n for n,_ in seen}
    assert all(len(values)>0 for _,values in seen)
