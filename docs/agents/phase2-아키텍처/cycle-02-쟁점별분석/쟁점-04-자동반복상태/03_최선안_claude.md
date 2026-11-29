# 쟁점-04 — 최선안 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 입력: `01_다각도분석_claude.md`, `02_검토_codex.md`
> 결과: **사용자 승인 요청**

---

## 1. 쉬운 말로 요약

자동 사전학습 cycle의 **상태를 명확히 표현**하자:

- **방식**: 접근 Y (주 상태 + 보조 필드) 채택. 단, Codex 지적 반영해 **주 상태 5개** (`cancelled` 추가)
- **전이 이력**: 별도 `cycle_activity_log` 안 만들고 `pipeline_run_ledger` 역할을 **cycle 포함하도록 확장**
- **타임아웃**: 지금 임의 기본값 안 둠. config 키는 만들되 **미설정 시 무제한 대기 + 경고 노출**. 기본값은 [Phase 3에서 확정]
- **UI 표시**: 서버가 `display_status` 계산해 반환 (각 화면이 제각각 해석 못 함)

---

## 2. Codex가 가져온 중요한 지적 (수용)

### 2.1 상태 머신 오류 수정

**제 1차 분석**: `completion_reason='aborted'`를 `completed`에 포함

**Codex 지적**: **"중단(aborted)은 완료와 다른 종결"** — 상태 머신 설계 원칙 위반. `state='failed'`로 이동 또는 별도 `cancelled` 상태.

**수정안**: 주 상태를 **5개로 확장** — `active / paused / completed / failed / cancelled`
- `completed` — 자연 종결 (품질 달성·반복 상한 도달)
- `failed` — 오류·기술적 문제로 중단
- `cancelled` — 운영자 수동 중단 (별도 의미, 실패 아님)

### 2.2 DB 제약으로 조합 강제

**Codex 지적**: `active`일 때만 `active_phase`, `paused`일 때만 `pause_reason` 설정 등 **허용 조합을 DB 또는 서비스에서 검증**해야 함.

**수정안**: MySQL CHECK 제약 추가 (MySQL 8+ 지원) 또는 서비스 계층에서 전이 검증.

### 2.3 UI용 `display_status`는 서버 계산

**Codex 지적**: 보조 필드를 각 화면이 제각각 해석하지 않도록 **서버가 요약 상태 계산**.

**수정안**: `GET /admin-api/cycles/{id}` 응답에 `display_status: string` 추가 (서버 계산, 예: "데이터 대기 중", "운영자 일시정지")

### 2.4 pipeline_run_ledger 역할 재정의

**제 1차**: "pipeline_run_ledger 활용" 선언만

**Codex 지적**: **역할 명확화 필요**
- `pipeline_run_ledger`에 `entity_type='auto_pretrain_cycle'` 추가
- 상태 전이만 기록 (iteration_started, quality_gate_passed 등 **상태 아닌 활동**은 넣지 말고 training_run·evaluation_run 지표에 연결)
- 원장에 `event_type`/`trigger_reason` 필드 보강 필요

**수정안**: §3.4 `pipeline_run_ledger` 명세 강화. cycle 전이도 1급 객체로 포함.

### 2.5 타임아웃 기본값 재검토

**제 1차**: `data_wait_timeout_hours=72`, `approval_wait_timeout_hours=48`

**Codex 지적**: **근거 없는 임의 숫자**를 config 기본값으로 두면 안 됨. 안전한 초기 동작은 **timeout 미적용 + 경고 노출**.

**수정안**:
- config 키는 **만들되 기본값은 null** (무제한 대기)
- 운영자가 필요 시 설정
- 미설정 상태에서는 `waiting_since`·경과 시간·경고 알림만 노출
- Phase 3에서 **실운영 대기 시간 분포 측정 후** 기본값 확정

### 2.6 승인 대기 timeout 안전 동작

**Codex 지적**: "48시간 승인 만료가 자동 거절·종료를 의미해선 안 된다. 자동 종료는 별도 승인 정책 필요."

**수정안**: timeout 발생 시 **자동 거절 금지**. 상태는 유지하되 에스컬레이션 알림만. 종결은 운영자 명시 결정.

---

## 3. 최종 설계

### 3.1 `auto_pretrain_cycle` 신규 필드 (수정판)

```sql
state ENUM('active','paused','completed','failed','cancelled') NOT NULL DEFAULT 'active',
state_version INT NOT NULL DEFAULT 0, -- 낙관적 잠금
state_changed_at DATETIME NOT NULL,
state_changed_by UUID NULL, -- actor (운영자/시스템)

active_phase ENUM('running_training','waiting_data','waiting_approval') NULL,
pause_reason ENUM('operator','timeout_data','timeout_approval') NULL,
completion_reason ENUM('quality_reached','max_iterations') NULL,
failure_reason ENUM('training_error','data_source_unavailable','system_error') NULL,
cancellation_reason ENUM('operator_aborted') NULL,

waiting_since DATETIME NULL,
waiting_for_approval_event_id UUID NULL FK→approval_event,
last_progress_at DATETIME NOT NULL,

CONSTRAINT valid_state_combo CHECK (
  (state='active' AND active_phase IS NOT NULL AND pause_reason IS NULL
   AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
  OR (state='paused' AND active_phase IS NULL AND pause_reason IS NOT NULL
      AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
  OR (state='completed' AND active_phase IS NULL AND pause_reason IS NULL
      AND completion_reason IS NOT NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
  OR (state='failed' AND active_phase IS NULL AND pause_reason IS NULL
      AND completion_reason IS NULL AND failure_reason IS NOT NULL AND cancellation_reason IS NULL)
  OR (state='cancelled' AND active_phase IS NULL AND pause_reason IS NULL
      AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NOT NULL)
)
```

**기존 `termination_reason` 처리**: 삭제 또는 deprecated 표시 → `completion_reason`·`failure_reason`·`cancellation_reason`으로 대체.

### 3.2 `pipeline_run_ledger` 보강 (§3.4)

- `entity_type` enum에 `auto_pretrain_cycle` 추가 (기존: training_run, snapshot, release, evaluation_run)
- `event_type` 필드 명시 (상태 전이 외에 trigger 원인 구분용)
- `trigger_reason` 필드 (운영자 명령·자동 트리거·타임아웃 등)
- cycle 전이는 cycle 테이블의 상태 변경과 **같은 트랜잭션**에 ledger 삽입

### 3.3 상태 전이 표 (§4.8 추가)

주요 전이:
```
[시작]         → active[running_training]
active[running_training] → active[waiting_data] (다음 반복 데이터 필요)
active[running_training] → active[waiting_approval] (격리 승인 필요)
active[waiting_data] → active[running_training] (데이터 로드됨)
active[waiting_approval] → active[running_training] (승인 완료)

active[*]      → paused[operator] (운영자 pause)
active[waiting_data] → paused[timeout_data] (타임아웃 — config 설정 시만)
active[waiting_approval] → paused[timeout_approval] (타임아웃)
paused[*]      → active[running_training|waiting_*] (운영자 resume)

active[*]      → completed[quality_reached] (품질 Gate 통과)
active[running_training] → completed[max_iterations] (반복 상한)

active[*]      → failed[training_error|...] (오류)
active[*]      → cancelled[operator_aborted] (운영자 abort)
paused[*]      → cancelled[operator_aborted] (운영자 abort)

[종결 상태(completed/failed/cancelled)에서는 재개 불가]
```

### 3.4 Admin API

```
GET /admin-api/cycles?state=active → 목록 + display_status
GET /admin-api/cycles/{id} → 상세 + display_status + elapsed_waiting_time

POST /admin-api/cycles/{id}/pause {reason: string}
  → 201 { new_state_version, display_status }

POST /admin-api/cycles/{id}/resume
  → 201 { new_state_version, display_status }
  → 409 (낡은 state_version)

POST /admin-api/cycles/{id}/abort {reason: string}
  → 201 { new_state_version, display_status }
```

### 3.5 config-registry 신규 키 (미설정 기본)

```
pretrain.loop.data_wait_timeout_hours: int|null DEFAULT NULL (범위 1~720)
pretrain.loop.approval_wait_timeout_hours: int|null DEFAULT NULL
```

- **null 의미**: 무제한 대기, 경고만 노출
- Phase 3에서 운영 데이터 기반으로 기본값 확정
- 타임아웃 발생 시 동작:
  - 데이터 대기 타임아웃 → `paused[timeout_data]`로 자동 전이
  - 승인 대기 타임아웃 → **자동 거절 금지**. 경고/에스컬레이션만 노출, 상태 유지

### 3.6 동시성·장애 처리

- `state_version` 낙관적 잠금 — resume/pause/abort 요청 시 기대 버전 확인
- 전이와 ledger 삽입 **단일 트랜잭션** (MySQL ACID)
- 서버 재시작 시 `last_progress_at` 기준 cycle 복구

---

## 4. 가정 vs. 실측

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| 주 상태 5개로 모든 케이스 커버 | 대부분 커버 | 운영 중 "분류 불가 상태" 발생 빈도 |
| display_status 서버 계산 비용 | 미미 | 수천 cycle 대시보드 쿼리 시 측정 |
| 타임아웃 미설정 안전성 | 사용자가 명시적 설정 전 안전 | Phase 3 운영 데이터 |

---

## 5. 남은 설계 질문 (사용자 결정)

### Q1. `cancelled` 별도 상태 vs. `failed`에 통합

- **선택지 ①**: `cancelled` **별도** 상태 유지 (Codex·Claude 추천) — 운영자 의도적 중단과 시스템 오류 구분
- **선택지 ②**: `failed` + `failure_reason='operator_aborted'` 통합 — 상태 수 4개로 유지

**Claude 추천**: **①** — 감사·통계에서 "오류 실패"와 "운영자 중단"의 의미가 명확히 다름

### Q2. 타임아웃 미설정 시 동작

- **선택지 ①**: **무제한 대기 + 경고 노출** (Codex 추천, Claude 수용) — 안전 우선
- **선택지 ②**: 하드코딩된 안전 기본값(예: 7일)으로 자동 pause — 사용자 액션 유도

**Claude 추천**: **①** — Codex 지적대로 근거 없는 임의 숫자 회피

### Q3. 승인 대기 타임아웃 발생 시

- **선택지 ①**: **자동 pause 금지**. 경고/에스컬레이션만. 상태 유지 (Codex·Claude 추천)
- **선택지 ②**: 자동 `paused[timeout_approval]`로 전이 — 운영자가 명시 resume 필요

**Claude 추천**: **①** — 승인은 비즈니스 이벤트. 시간 경과만으로 자동 거절 아님

---

## 6. 사용자 승인 요청

- **(가) 이대로 OK** — Y 접근 + 상태 5개 + ledger 확장 + 타임아웃 미설정 기본. Q1=①, Q2=①, Q3=①
- **(나) 부분 수정** — Q1/Q2/Q3 바꾸고 싶음
- **(다) 접근 반대** — Y 아닌 다른 접근
- **(라) 질문 있음**

---

## 7. 승인 후 반영 사항 (Phase 2 본문 업데이트 시)

- §3.3 `auto_pretrain_cycle`에 10개 신규 필드 + CHECK 제약 (Q1 ① 반영 시)
- 기존 `termination_reason` 제거/deprecated
- §3.4 `pipeline_run_ledger`에 `auto_pretrain_cycle` entity_type 추가 + `event_type`·`trigger_reason` 필드 보강
- §4.8 상태 전이 표 추가
- §2.5 신규 Admin API 4개 (list/get/pause/resume/abort)
- config-registry 신규 키 2개 (기본값 null)
- Y 접근 보조 필드 조합 검증 규칙 명시
- `display_status` 서버 계산 로직 명시 (Phase 3 구현)
- 타임아웃 자동 pause vs. 경고 정책 명시
