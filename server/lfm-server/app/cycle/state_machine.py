"""Cycle 전이 검증 및 표시 상태; Phase 2 §4.8, 쟁점-04, P5/P8."""
ALLOWED_TRANSITIONS = {
    "active": {"active", "paused", "completed", "failed", "cancelled"},
    "paused": {"active", "cancelled"},
    "completed": set(), "failed": set(), "cancelled": set(),
}


def validate_transition(from_state: str, to_state: str, from_phase: str | None = None, to_phase: str | None = None) -> None:
    """Phase 2의 5상태 전이 규칙과 phase 필수 조건을 확인한다."""
    if from_state not in ALLOWED_TRANSITIONS or to_state not in ALLOWED_TRANSITIONS[from_state]:
        raise ValueError(f"허용되지 않는 상태 전이입니다: {from_state} -> {to_state}")
    if from_state == "active" and from_phase is None:
        raise ValueError("active 상태에는 현재 phase가 필요합니다")
    if to_state == "active" and to_phase not in {"running_training", "waiting_data", "waiting_approval"}:
        raise ValueError("active 상태로 전이할 때 유효한 phase가 필요합니다")


def calculate_display_status(cycle: object) -> str:
    """cycle 상태 조합을 사용자에게 보여줄 한국어 문구로 변환한다."""
    state = cycle.state if hasattr(cycle, "state") else cycle["state"]
    get = (lambda name: getattr(cycle, name, None)) if not isinstance(cycle, dict) else cycle.get
    phase, reason, completion = get("active_phase"), get("pause_reason"), get("completion_reason")
    if state == "active":
        return {"waiting_data": "데이터 대기 중", "waiting_approval": "승인 대기 중", "running_training": "학습 실행 중"}.get(phase, "진행 중")
    if state == "paused":
        return {"operator": "운영자 일시정지", "timeout_data": "데이터 대기 시간 초과로 일시정지", "timeout_approval": "승인 대기 시간 초과로 일시정지"}.get(reason, "일시정지")
    if state == "completed":
        return "목표 품질 달성 완료" if completion == "quality_reached" else "최대 반복 횟수 완료"
    return {"failed": "실패", "cancelled": "취소됨"}.get(state, "알 수 없는 상태")
