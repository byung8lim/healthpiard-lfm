import pytest
from app.cycle.state_machine import validate_transition, calculate_display_status
from app.cycle.repository import CycleRepository, ConflictError

def test_allowed_and_blocked_transitions():
    validate_transition("active","paused","waiting_data")
    with pytest.raises(ValueError): validate_transition("completed","active")

def test_optimistic_lock_conflict():
    class Result: rowcount=0
    class Session:
        def execute(self,*args): return Result()
    with pytest.raises(ConflictError): CycleRepository(Session()).transition("c",0,{})

def test_display_status():
    assert calculate_display_status({"state":"active","active_phase":"waiting_data"})=="데이터 대기 중"
    assert calculate_display_status({"state":"paused","pause_reason":"operator"})=="운영자 일시정지"
