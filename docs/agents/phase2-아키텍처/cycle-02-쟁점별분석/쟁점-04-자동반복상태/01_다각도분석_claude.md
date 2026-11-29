# 쟁점-04 — 자동 반복 학습 중간 상태: 다각도 분석 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 쟁점 원 번호: V-1 치명 3.2
> 참조: Phase 2 §3.3 `auto_pretrain_cycle`, §4.8, v3 `auto_orchestrator.py`, V-1 §1.3 B.4
> 적용 개선: v3 선조사·검증/가정 분리·직교 3접근·구체 스키마

---

## 1. 공백 요약 (쉬운 말)

**상황**: 자동 사전학습이 "3회 반복까지"로 설정되어 돌아간다. 중간에 **다음 반복에 쓸 이미지가 아직 안 들어옴** (운영자가 추가 디렉토리 로드 안 함).

**현재 설계**: `auto_pretrain_cycle` 테이블에 **상태(state) 필드가 없음**. `finished_at`이 null인지로만 "진행 중"인지 판단. 세부 상황 구분 불가.

**모호한 질문들**:
- 반복 사이 "데이터 기다림"은 어떤 상태인가?
- 며칠 기다리면 자동 중단되나?
- 운영자가 수동으로 재개할 수 있나?
- 운영자가 멈추면 그 상태는?

**왜 중요한가**: 자동화 비전에서 **"지금 cycle이 어디까지 왔는지"**가 운영자 대시보드의 핵심 정보. 상태가 모호하면 운영자가 매번 진행 상황 추측해야 함.

---

## 2. v3 참조 선조사 결과

**v3 상태 관리 패턴** (`auto_orchestrator.py`):
- cycle 단위 추적 **없음** — `training_job.status`(QUEUED/RUNNING/COMPLETED/FAILED)와 `prune_round` 카운터로만 관리
- `max_auto_prune_rounds=2` 기본
- 데이터 대기·타임아웃 로직 **없음** — 각 job이 끝나면 다음 round job 생성, 실패 시 중단

**함의**:
- v4의 `auto_pretrain_cycle`은 **완전 신규 개념**
- v3에는 "데이터 기다림" 상태 자체가 없었음 (운영자가 수동 트리거 필요)
- v4는 자동화 비전상 **중간 상태 명시화**가 필수

**Phase 2 현재 설계**:
- `auto_pretrain_cycle`에 **state·pause_reason·waiting_since 없음**
- `termination_reason`은 종료 사유만, 중간 상태 표현 불가

---

## 3. 직교적인 3가지 접근

### 접근 X — 풍부한 상태 enum (Rich State Enum)

**축**: "cycle 테이블 자체에 **많은 상태 값**을 두고 세밀히 표현"

**뭘 하는가**: `auto_pretrain_cycle.state`에 다음 9개 상태:
- `initializing` — cycle 시작 전 준비
- `running` — 반복 작업 진행 중
- `waiting_for_data` — 다음 반복 데이터 대기
- `waiting_for_approval` — 격리 승인 대기
- `pausing` — 운영자가 멈춤 지시 (전이 중)
- `paused` — 운영자 수동 일시정지
- `completed_quality_reached` — 품질 목표 달성 종료
- `completed_max_iterations` — 반복 상한 도달
- `aborted` — 운영자 중단
- `timed_out` — 자동 타임아웃
- `failed` — 오류 중단

**구체 스키마**:
```sql
auto_pretrain_cycle ADD COLUMN state ENUM(...) NOT NULL DEFAULT 'initializing',
                   ADD COLUMN state_changed_at DATETIME,
                   ADD COLUMN state_changed_by UUID NULL;
```

**장점**: 각 상태의 의미가 **enum 이름만으로 명확**. 대시보드에 바로 표시 가능.
**단점**: enum 11개는 많음. 추가 상태 필요 시마다 schema migration 필요.

---

### 접근 Y — 단순 상태 enum + 보조 필드 (Compact State + Auxiliary)

**축**: "상태를 **4개 정도로 줄이고 보조 필드로 세부 표현**"

**뭘 하는가**:
- `state: enum('active', 'paused', 'completed', 'failed')` — 4개만
- 보조 필드로 세부 구분:
  - `active_phase: enum('running_training', 'waiting_data', 'waiting_approval')|null`
  - `pause_reason: enum('operator', 'timeout', 'awaiting_data')|null`
  - `completion_reason: enum('quality_reached', 'max_iterations', 'aborted')|null`
  - `waiting_since: datetime|null`
  - `last_progress_at: datetime`

**구체 스키마**:
```sql
auto_pretrain_cycle ADD COLUMN state ENUM('active','paused','completed','failed') NOT NULL,
                   ADD COLUMN active_phase ENUM(...) NULL,
                   ADD COLUMN pause_reason ENUM(...) NULL,
                   ADD COLUMN completion_reason ENUM(...) NULL,
                   ADD COLUMN waiting_since DATETIME NULL,
                   ADD COLUMN last_progress_at DATETIME;
```

**장점**: 주 상태 간결. 쿼리 "진행 중인 cycle" = `state='active'` 깔끔.
**단점**: UI 표시할 때 **(state, active_phase, pause_reason) 조합을 해석**해야 함. 상태 머신 전이 조건 복잡.

---

### 접근 Z — 상태 머신 외부 분리 (Activity Log Table)

**축**: "cycle 테이블엔 **최소 상태만**, 세부 이력은 **별도 테이블**에"

**뭘 하는가**:
- `auto_pretrain_cycle.state: enum('active', 'completed', 'failed')` — 3개만
- 신규 테이블 `cycle_activity_log` — 모든 이벤트 영속 기록:
  - `{log_id, cycle_id, event_type, event_data: JSON, actor_type, actor_id, occurred_at}`
  - `event_type`: `cycle_started`, `iteration_started`, `iteration_completed`, `data_wait_started`, `data_received`, `approval_requested`, `approval_granted`, `operator_paused`, `operator_resumed`, `quality_gate_passed`, `quality_gate_failed`, `cycle_completed`, `cycle_failed` 등

**구체 스키마**:
```sql
auto_pretrain_cycle ADD COLUMN state ENUM('active','completed','failed') NOT NULL;

CREATE TABLE cycle_activity_log (
  log_id UUID PK,
  cycle_id UUID NOT NULL FK → auto_pretrain_cycle,
  event_type VARCHAR(80) NOT NULL,
  event_data JSON NOT NULL,
  actor_type ENUM('system','operator') NOT NULL,
  actor_id UUID NULL,
  occurred_at DATETIME NOT NULL,
  INDEX (cycle_id, occurred_at),
  INDEX (event_type, occurred_at)
);
```

**장점**: cycle 테이블 깨끗. **감사·분석 쿼리 유연** (예: "평균 데이터 대기 시간"). 이벤트 추가가 schema migration 아님.
**단점**: 현재 상태 조회에 **log 집계 쿼리** 필요 (또는 캐시). Phase 2 `pipeline_run_ledger`와 **역할 중복** 가능성.

---

## 4. 비교 표 (검증됨 / 가정)

| 기준 | X: 풍부 enum | Y: 단순 enum + 보조 | Z: 외부 로그 |
|---|---|---|---|
| **상태 조회 성능** (검증됨) | ★★★ (단일 필드) | ★★★ (단일 필드) | ★★ (log 집계) |
| **UI 표시 단순성** (가정) | ★★★ (enum 이름 바로) | ★★ (조합 해석) | ★★ (log 요약) |
| **상태 추가 유연성** (검증됨) | ★ (schema migration) | ★★ (enum 확장) | ★★★ (event_type 추가만) |
| **감사·분석 쿼리** (검증됨) | ★★ (전이 시각만) | ★★ (전이 시각만) | ★★★ (전체 이력) |
| **구현 복잡도** (가정) | ★★ (상태 전이 검증 많음) | ★★ (조합 유효성 검증) | ★★★ (log 쓰기 + 상태 동기화) |
| **플랫폼 자동화 비전 적합** (가정) | ★★ (enum 늘리면 혼란) | ★★ (조합 의미) | ★★★ (유연한 확장) |
| **Phase 2 pipeline_run_ledger와 중복** (검증됨) | 없음 | 없음 | **있음** (유사 역할) |
| **운영자 대시보드 쓰임** (가정) | ★★★ (한 필드로 색상 매핑) | ★★ (조합 매핑 필요) | ★★ (log → 현재 상태 추론) |
| **상태 전이 원자성** (검증됨) | ★★★ (단일 UPDATE) | ★★ (여러 필드 동시 UPDATE) | ★★★ (log 추가만) |

---

## 5. 1차 추천 (최종 결정 전)

**추천: 접근 Y (단순 상태 + 보조 필드) 기본 + `pipeline_run_ledger` 전이 기록 활용**

**이유**:
1. **운영자 대시보드 균형** — `state='active'`로 활성 cycle 쿼리는 간단, 세부는 보조 필드로 조합 표시
2. **상태 머신 전이 원자성** — 주 상태 전이는 단일 UPDATE
3. **pipeline_run_ledger 재활용** — 전이 이력은 이미 있는 원장에 자연스레 쌓임 → Z의 "로그 테이블 중복" 문제 회피
4. **X보다 유지보수 쉬움** — enum 11개는 운영 중 "이 상태에서 저 상태 가능한가?" 질문 매번 복잡

**보조 필드 최종안**:
- `state: enum('active', 'paused', 'completed', 'failed')`
- `active_phase: enum('running_training', 'waiting_data', 'waiting_approval')|null` — state=active일 때만
- `pause_reason: enum('operator', 'timeout', 'awaiting_data_exceeded')|null` — state=paused일 때만
- `completion_reason: enum('quality_reached', 'max_iterations', 'aborted')|null` — state=completed/failed일 때만
- `waiting_since: datetime|null` — active_phase=waiting_data 또는 waiting_approval일 때
- `last_progress_at: datetime NOT NULL` — 마지막 진전 시각 (타임아웃 판정용)

**타임아웃 정책**:
- `pretrain.loop.data_wait_timeout_hours: int DEFAULT 72` (config-registry)
- `last_progress_at + data_wait_timeout_hours`를 넘으면 자동 `state='paused', pause_reason='timeout'`
- 운영자가 수동 재개 가능: `POST /admin-api/cycles/{id}/resume`

---

## 6. Phase 2 반영 상세 (수정 예정)

### 6.1 §3.3 `auto_pretrain_cycle` 신규 필드

```sql
state ENUM('active','paused','completed','failed') NOT NULL DEFAULT 'active',
active_phase ENUM('running_training','waiting_data','waiting_approval') NULL,
pause_reason ENUM('operator','timeout','awaiting_data_exceeded') NULL,
completion_reason ENUM('quality_reached','max_iterations','aborted') NULL,
waiting_since DATETIME NULL,
last_progress_at DATETIME NOT NULL
```

### 6.2 §4.8 상태 전이 표 추가

주요 전이:
- `active[running_training]` → `active[waiting_data]` (iteration 완료, 다음 데이터 필요)
- `active[running_training]` → `active[waiting_approval]` (iteration 완료, 격리 승인 필요)
- `active[waiting_data]` → `active[running_training]` (운영자 데이터 로드)
- `active[waiting_data]` → `paused[timeout]` (타임아웃)
- `paused` → `active[running_training]` (운영자 resume)
- `active` → `completed[quality_reached]` (품질 Gate 통과)
- `active` → `completed[max_iterations]` (반복 상한)
- `active` → `failed[aborted]` (운영자 abort 또는 오류)

### 6.3 §2 Admin API 추가

```
GET /admin-api/cycles?state=active → 활성 cycle 목록 + state·phase·waiting_since 포함
POST /admin-api/cycles/{id}/pause {reason} → 수동 일시정지
POST /admin-api/cycles/{id}/resume → 재개 (state=paused → active)
POST /admin-api/cycles/{id}/abort {reason} → 수동 중단 (state=failed, reason=aborted)
```

### 6.4 config-registry 신규 키

```
pretrain.loop.data_wait_timeout_hours: int DEFAULT 72 (범위 1~720)
pretrain.loop.approval_wait_timeout_hours: int DEFAULT 48 (범위 1~720)
```

---

## 7. 가정 vs. 실측 필요

| 항목 | 가정 | 실측 |
|---|---|---|
| 기본 타임아웃 72시간 | 운영상 적절 | 실운영 데이터 |
| `active_phase` 3개로 충분 | 대부분 케이스 커버 | 운영 중 "분류 못 할 상태" 발생 빈도 |
| `pipeline_run_ledger`로 전이 이력 충분 | 중복 없음 | 분기 리포트 쿼리 복잡도 실측 |

---

## 8. Codex에게 핵심 질문 3개

1. **X vs. Y의 상태 enum 적정 개수** — 운영 UX·쿼리·감사 trade-off에서 11개(X)와 4+보조(Y) 중 어느 쪽이 플랫폼 운영에 더 적합한가?
2. **Z의 `cycle_activity_log`가 Phase 2 `pipeline_run_ledger`와 중복**인가, 아니면 다른 역할인가? Z를 선택하면 pipeline_run_ledger 역할 재정의 필요한가?
3. **타임아웃 기본값 (72시간·48시간)**을 지금 config 기본값으로 둘지, [Phase 3에서 확정]일지. 기준선 데이터 없이 임의 숫자 설정의 위험성.
