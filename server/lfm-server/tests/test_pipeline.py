"""Cycle 3 pipeline 경량 테스트; Phase 2 §2/§3, P5/P8."""
from app.pipeline.orchestrator import PipelineOrchestrator

class Store:
    def put(self,key,data): return {"sha256":"hash","byte_size":len(data)}
class Session:
    def __init__(self): self.calls=0
    def execute(self,*args,**kwargs):
        self.calls+=1
        class Result:
            def scalar(self): return None
        return Result()

def test_loading_adapter_wiring():
    result=PipelineOrchestrator(Session(),Store()).ingest_image({"bytes":b"abc","mime_type":"image/jpeg"})
    assert result["object_key"].endswith("hash") is False
    assert result["byte_size"]==3

def test_processing_rejects_unknown_decision():
    from app.pipeline.processing import ProcessingService
    import pytest
    with pytest.raises(ValueError): ProcessingService(Session()).evaluate_quality("i","v",{},"unknown",[])

def test_upload_requires_bytes_key():
    import pytest
    with pytest.raises(KeyError): PipelineOrchestrator(Session(),Store()).ingest_image({"mime_type":"image/jpeg"})

def test_upload_digest_path_is_content_addressed():
    result=PipelineOrchestrator(Session(),Store()).ingest_image({"bytes":b"abc","mime_type":"image/jpeg"})
    assert result["object_key"].startswith("objects/images/ba/")
