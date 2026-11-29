# 쟁점-04 — 검토 (Codex)

## A. 전체 평가 (3~5줄)

[잘된 점] 이 쟁점은 `finished_at`만으로는 데이터 대기, 승인 대기, 운영자 일시 정지를 구별할 수 없다는 운영상의 빈틈을 정확히 짚었다(Claude 분석 §1, §5).
[개선 필요점] Y의 4개 주 상태는 적절하지만 보조 필드의 허용 조합과 원장에 기록할 이벤트 계약이 정해져 있지 않다. `pipeline_run_ledger`가 이미 있다는 사실만으로 cycle 이력이 자동 완성되지는 않는다.
[개선 필요점] 72시간·48시간은 데이터와 운영 정책 근거가 제시되지 않은 초기 가정이다. 설정값으로 배포하는 것과 검증된 기본값으로 선언하는 것은 구분해야 한다.
[구체적 제안] Y를 채택하고, cycle의 현재 상태는 cycle 행에 두며 전이는 `pipeline_run_ledger`에 기록한다. 타임아웃은 비활성(미설정) 기본값 또는 명시된 조정 가능 초기 목표로 두고 Phase 3에서 운영 데이터를 보고 확정한다.

## B. 질문 1 — 상태 enum 개수

**판정: Y 권고.** X의 11개 상태명은 대시보드에서 즉시 읽기 쉽지만, 서로 다른 축의 의미를 하나의 enum에 섞는다. `waiting_for_data`와 `waiting_for_approval`은 진행 단계이고, `paused`는 운영 제어이며, `completed_quality_reached`와 `completed_max_iterations`는 종료 결과다. 하나의 필드에 이들을 넣으면 모든 조합을 상태값으로 열거하게 되고, 새 대기 종류나 종료 조건마다 스키마 변경이 생긴다. Claude 문서도 X의 상태 추가에 migration이 필요하다고 적었다(Claude 분석 §3 접근 X).

다만 “Y는 보조 필드 조합을 운영자가 해석해야 해서 불편하다”는 반론은 실제 UX 위험이다. API가 원시 필드만 노출하면 `active + waiting_data`의 뜻을 각 화면이 제각각 해석할 수 있다. 해법은 모든 조합을 enum으로 승격하는 것이 아니라, 조합 규칙을 문서화하고 API 응답에 `display_status` 같은 읽기 전용 요약값을 제공하는 것이다. 예: `active_phase=waiting_data`이면 화면에는 “데이터 대기”를 보여주고, 저장된 기준 상태는 `state=active`로 유지한다. 요약값은 원본 상태의 별도 진실 원천이 되지 않도록 서버가 계산한다.

산업의 상태 머신 설계에서 중요한 것은 enum 숫자 자체보다 상태가 서로 배타적이고, 전이가 검증되며, 전이 이력이 보존되는가다. 이 기준으로는 X/Y 모두 가능하지만, 수명주기(활성/일시정지/종료)와 현재 활동 단계(학습/데이터 대기/승인 대기)를 분리한 Y가 더 확장 가능하다. 단, Claude 최종안의 `completion_reason='aborted'`를 `completed`에 넣는 것은 부정확하다. 중단은 성공 완료와 다른 종결이므로 `state='failed'` 또는 별도 `cancelled` 종결 상태로 표현하고, 완료 사유 값과 실패/중단 사유를 분리해야 한다. 네 개 주 상태를 유지한다면 `failed`에 `failure_reason='operator_aborted'`를 둘 수 있다.

필수 제약은 다음과 같다. `state=active`일 때만 `active_phase`를 설정하고, `paused`일 때만 `pause_reason`과 일시정지 시각을 설정한다. 종결 상태에는 `active_phase`와 `waiting_since`를 비운다. 데이터/승인 대기 진입 시 `waiting_since`를 기록하고 대기 해제 시 비운다. 전이 시각 및 행 버전(`state_version`)을 사용해 동시 pause/resume나 워커 갱신이 오래된 상태를 덮지 않게 한다. 이 규칙을 §3.3 스키마와 §4.8 전이표에 함께 적어야 한다.

## C. 질문 2 — Z vs. pipeline_run_ledger

**판정: `cycle_activity_log`는 현재 제안 범위에서는 중복 가능성이 높다. 다만 cycle 전이를 원장에 넣는 설계가 선행되어야 하며, 지금 상태로 “이미 충분하다”고 단정할 수는 없다.** Phase 2 §2.1은 `pipeline_run_ledger`가 각 파이프라인 객체의 상태 전이를 기록한다고 설명하고, §3.4에는 `entity_type`, `entity_id`, `from_state`, `to_state`, 주체, 멱등 키, 승인 이벤트 필드가 있다. §4.8은 자동 반복 이력을 이 원장에서 읽는다고 서술한다. 그러므로 cycle의 상태 전이와 운영자 pause/resume, 데이터 대기 진입/해제, 종료를 동일 객체의 상태 전이로 넣으면 별도 log 테이블 없이 감사 이력과 현재 cycle 상태를 결합할 수 있다(Phase 2 Cycle 1 §2.1, §3.4, §4.8).

그러나 두 자료구조의 scope는 원칙상 다를 수 있다. 원장은 파이프라인 객체의 상태 전이 기록이고, Z 로그 예시에는 `iteration_started`, `quality_gate_passed`처럼 상태가 바뀌지 않는 도메인 활동까지 포함된다(Claude 분석 §3 접근 Z). 따라서 `pipeline_run_ledger`가 모든 이벤트 로그를 담도록 설계된 것은 아니다. Phase 2 필드 목록에는 `occurred_at`, `trigger`, `config_version_id` 같은 상세가 설명부에 있으나 표의 완전한 컬럼 계약이 불명확하다. 보고서에서 반복별 평가값, snapshot 해시, 학습 run 참조를 조회하는 것 역시 상태 전이 원장 하나만으로 충분하지 않다. 기존 §4.8의 반복별 `training_run`, `isolation_set_hash`, Golden 측정값이 그 도메인 사실을 보관해야 한다.

따라서 권고는 Z 전체 도입이 아니라 **원장 역할을 명확히 해 cycle 상태 전이도 기록**하는 것이다. `entity_type='auto_pretrain_cycle'`, `entity_id=cycle_id`, `from_state/to_state`, `actor_type/actor_id`, `trigger_reason`, `occurred_at`, `idempotency_key`, 관련 `approval_event_id`, 실행 `run_id`를 명시한다. 원장에 `event_type` 또는 전이 원인 필드가 없다면 그 필드를 §3.4에서 보강한다. iteration 시작/완료와 quality gate 결과는 해당 `training_run`/`evaluation_run` 상태 및 지표와 연결하고, 모든 세부 로그를 cycle 전이로 위장하지 않는다.

둘 다 필요한 경우는 원장의 보존·조회 요구와 별도의 이벤트 분석 요구가 달라지는 경우다. 예를 들어 원장이 현재 상태 전이만 보관하고 상세 이벤트를 짧은 보존 기간으로 다루거나, 대량 이벤트 분석/외부 스트리밍을 위한 별도 저장소가 필요하면 Z 또는 이벤트 버스가 유효하다. 지금 문서에는 그런 규모·보존 요구나 측정 근거가 없으므로 새 테이블을 선제 도입할 이유는 약하다. 대신 원장의 cycle 지원과 감사 필드를 명시하고, 실제 쿼리/보존 요구가 커질 때 별도 로그를 검토한다.

## D. 질문 3 — 타임아웃 기본값

**판정: 72/48시간을 검증된 config 기본값으로 확정하는 것은 부적절하다.** Phase 1·2에 초기 운영 목표 숫자를 둔 선례(p95 목표 등)가 있더라도, 그것은 지표의 목표치일 수 있다. 데이터가 도착하지 않아 자동 반복을 멈추는 시간이나 사람의 승인을 기다리는 시간은 운영 일정, 알림 체계, 데이터 유입 주기, 승인 담당 시간대에 따라 손실과 지연을 만든다. Claude 분석은 72/48의 근거나 실측을 제시하지 않았다(Claude 분석 §5–§7). 기존 선례만으로 이 값들이 정당화되지는 않는다.

선택지 ②를 기본으로 권고한다. Phase 2에는 `data_wait_timeout`과 `approval_wait_timeout`이 구성 가능한 정책 키라는 점, 초깃값은 `[Phase 3에서 확정]`이라는 점, 시간 초과 시 동작(알림, 자동 pause 여부, 재개 조건)을 명세한다. 미확정 상태에서 실행해야 한다면 안전한 초기 동작은 timeout을 적용하지 않고 계속 대기하되 `waiting_since`, 경과 시간, 경고/에스컬레이션을 노출하는 것이다. 운영자가 필요에 따라 설정을 넣을 수 있어야 한다. `0`을 “무제한”으로 쓸지 nullable로 둘지는 설정 규약과 맞춰 정한다.

선택지 ①도 가능하지만 조건부다. 값을 “초기 운영 목표”로 분명히 표시하고, 변경 가능한 config-registry 기본값으로 둔다. 출처는 근거가 아니라 명시적 정책 결정이어야 하며, 문서에 조정 주체, 적용 시점(새 cycle만/대기 중인 cycle 포함), 시간 초과 뒤 재시도·resume 흐름, 경보 시점을 적는다. Phase 3에서 일정 기간의 대기 시간 분포와 업무 응답 시간을 수집해 조정한다. 48시간 승인 만료가 승인 거절이나 자동 종료를 뜻하게 해서는 안 된다. 자동 종료는 안전성 및 업무 정책 승인이 따로 필요하다.

## E. Claude 추천 최종 판정

**부분 동의: 접근 Y + `pipeline_run_ledger` 활용을 채택하되, 보완 조건을 붙인다.** Y는 상태 수명주기와 진행 단계를 분리해 X보다 적은 스키마 변경으로 운영 상태를 표현한다. ledger 활용도 별도 `cycle_activity_log`의 중복을 줄인다. 하지만 “활용”을 선언하는 데 그치지 않고 §3.4에서 auto cycle을 원장 대상 객체로 포함하고, §4.8에서 허용 전이와 원자적 기록 규칙을 정해야 한다. 보조 필드 조합은 DB 제약 또는 서비스 검증 규칙으로 제한하고 UI용 상태 라벨은 서버가 계산한다. 타임아웃 값은 지금 확정하지 않고 Phase 3 측정 후 확정한다.

## F. 전달 사항

Phase 2 반영 시 누락하기 쉬운 필수 필드와 흐름은 다음과 같다.

- **상태 정합성:** `state`, `active_phase`, `pause_reason`, `completion_reason/failure_reason`, `waiting_since`, `last_progress_at`, `state_changed_at`, `state_version`. `finished_at`을 terminal 상태와 함께 원자적으로 기록한다. 기존 `termination_reason`과 새 사유 필드의 중복 의미를 정리한다.
- **대기 의미:** 데이터 대기의 대상 클래스/필요 입력 범위, 승인 대기의 `approval_event` 또는 승인 요청 ID, 대기 시작·해제 시각, 알림·에스컬레이션을 정의한다. 승인 대기는 `waiting_since`만 공유해도 되지만 대기 종류별 기준이 분명해야 한다.
- **재개·중단:** 새 데이터 도착이나 승인 완료가 대기 cycle을 재개하는 조건, 운영자 pause/resume/abort 권한과 사유, 반복 재개가 멱등한지, 이미 종료된 cycle을 재개할 수 없는 규칙을 명시한다. timeout은 상태를 자동 `paused`로 바꿀지, `timed_out` 경고만 내고 기다릴지 Phase 3에서 선택한다.
- **동시성·장애:** 워커 lease/heartbeat 만료 시 복구 방식, 서버 재시작 뒤 마지막 상태와 미완료 작업 복구, 낡은 상태 갱신 거부(`state_version`), 전이와 ledger 삽입의 같은 트랜잭션 처리 또는 outbox 보장, 중복 이벤트 방지 키를 정의한다.
- **원장 및 계보:** §3.4에 `auto_pretrain_cycle` entity, 실행 ID, 원인/actor, 시각, 순번 또는 버전, 승인 참조를 연결한다. `training_run.cycle_id`와 `iteration_no`에 유일성 제약을 두어 반복 중복 생성을 막는다. 반복별 결과는 `evaluation_run` 및 snapshot 해시를 참조한다.
- **API/UI:** 목록·상세 API에 주 상태와 phase, 경과 시간, 마지막 진행, 최근 오류, 다음 자동 동작/운영자 조치를 제공한다. `pause`, `resume`, `abort` 응답은 기록된 전이와 새 `state_version`을 반환한다. `GET` 결과가 원장 집계에 의존하지 않도록 cycle 행의 현재 상태를 기준으로 한다.
- **정책 키:** 타임아웃 키, 단위·범위, 미설정 의미, 새 실행/진행 중 실행에 대한 설정 적용 규칙, 기본값 확정 절차를 함께 명세한다.

근거: Claude 초안 §1, §3 접근 X/Y/Z, §5–§6; Phase 2 Cycle 1 재작성 §2.1(전이와 원장 책임), §3.3(training/cycle 및 evaluation 스키마), §3.4(`pipeline_run_ledger`), §4.8(자동 반복 및 평가 이력); v3 `reference/healthpiard-lfm.v3/server/lfm-server/app/auto_orchestrator.py:32,212–233,304–335` (job 상태와 `prune_round` 기반 반복).
