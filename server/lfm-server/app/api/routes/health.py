"""상태 확인 endpoint; Phase 2 §2.6, P8."""
from fastapi import APIRouter
router = APIRouter()
@router.get("/health")
def health(): return {"status": "ok"}
