# Phase 2 아키텍처 — Cycle 2 보강 (§9)

> 작성자: Claude (오케스트레이터) · 작성일: 2026-11-29
> 상태: Phase 2 Cycle 1 재작성본(`cycle-01/03_재작성_codex.md`)의 **부록**으로 작동
> 목적: Cycle 2 쟁점별 분석 7건에서 승인된 결정을 **체계적으로 기록**하여 Phase 3 구현자가 한 곳에서 참조 가능하게 함

---

## 9.0 이 문서의 위치

Phase 2 Cycle 1 재작성본(§0~§8)이 **베이스라인**이며, 본 문서는 그 위에 **Cycle 2 쟁점 반영**을 추가합니다. Phase 3 구현자는 두 문서를 함께 읽어야 합니다:

- **베이스**: `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md`
- **Cycle 2 보강**: `docs/agents/phase2-아키텍처/cycle-02/03_cycle2보강_claude.md` (본 문서)

본 문서는 쟁점별로 **베이스의 어느 섹션(§단위)에 어떤 추가·수정이 들어가는지** 명확히 매핑합니다. Phase 3 구현 시 코드로 반영하면서 자연스럽게 베이스 본문도 업데이트 가능합니다.

---

## 9.0.1 통합 변경 로그 (한눈에)

| 쟁점 | 제목 | 승인일 | 반영 섹션 | 주요 변경 |
|---|---|---|---|---|
| 쟁점-01 | Bleed 제외 후 모델 처리 | 2026-11-29 | §2.6, §3.3, §4.3, §4.8, §6.6 | 접근 C 기본, A fallback, B 배제, 10필드 추가 |
| 쟁점-02 | 맹검 검증 서버 집행 | 2026-11-29 | §1.1, §2.7, §3.4, §4.9, §6.6 | API 분리, 역할 2개, 감사 로그 테이블 |
| 쟁점-03 | 격리 일괄 승인 범위 | 2026-11-29 | §2.3, §3.1, §4.8, §6.4 | 해시 알고리즘·manifest·규칙 엔진 |
| 쟁점-04 | 자동 반복 상태 | 2026-11-29 | §2.5, §3.3, §3.4, §4.8 | 상태 머신 5개 + ledger 확장 |
| 쟁점-05 | 예외 처리 스마트폰 | 2026-11-29 | §2, §2.6, §3.4 | /applicability API + 응답 정책 |
| 쟁점-06 | Golden 콜드 스타트 | 2026-11-29 | §2.4, §3.2, §6.1 | 수동 큐레이션 + 엄격 조건부 bootstrap |
| 쟁점-07 | 클래스 병합 후 release | 2026-11-29 | §2, §2.6, §3.3, §4.9 | 공통 상태 머신, 알림 상세화, resolved_state |

---

## 9.1 쟁점-01: Bleed 제외 후 모델 처리

### 결정 요약 (쉬운 말)

유사 클래스 중 하나를 빼기로 운영자가 승인하면 **분류 레이어만 다시 학습**(접근 C)해서 새 모델 발행. 안 되면 **처음부터 재학습**(접근 A)으로 운영자가 결정. **라벨만 숨기기**(접근 B)는 금지.

### 베이스 §4.3 Bleed-Class 자동 탐지 — 보강

기존 §4.3은 수식 A로 후보 생성·운영자 승인까지만. 승인 후 처리 추가:
- 제외 승인 즉시 자동 트리거 → §4.8 오케스트레이션이 신규 `training_run` 생성
- 기본 `phase_plan='classifier_only_finetune'` (접근 C)
- C 실패(품질 Gate 미달, 데이터 부족 등) 시 **중단 + 운영자 알림** → 운영자가 A 선택 시 `phase_plan='full_pretrain_then_integrate'`로 신규 run
- **접근 B 금지**: `release_meta`의 `original_label_map_size`와 `active_label_map_size`를 다르게 두는 설계는 §6.6 예외 승인으로도 우회 불가

### 베이스 §3.3 training_run — 신규 필드

```sql
phase_plan ENUM('full_pretrain_then_integrate', 'classifier_only_finetune') NOT NULL,
trigger_reason ENUM('user_request', 'auto_pretrain_iteration', 'bleed_exclusion', 'class_merge') NOT NULL,
source_run_id UUID NULL FK→training_run,
source_artifact_hash CHAR(64) NULL,
backbone_hash CHAR(64) NULL,
exclusion_approval_event_id UUID NULL FK→approval_event,
target_class_version_ids JSON<UUID[]> NOT NULL
```

### 베이스 §3.3 release_approval — 신규 필드

```sql
exclusion_strategy ENUM('classifier_finetune', 'full_retrain', 'none') NULL,
exclusion_target_class_ids JSON<UUID[]> NULL
```

### 베이스 §2.6 Release — 보강

- 제외 승인 → 자동 `training_run` + `evaluation_run` 생성
- 새 run이 품질 Gate 통과 → 새 `model_release` 후보
- **기존 3클래스 active release는 새 2클래스 활성화될 때까지 유지** (자동 revoke 금지)
- 운영자가 신규 release 활성화 승인 → 기존 release 자동 `deprecated` (설치된 앱은 계속 사용 가능)

### 신규 config 키

```
pretrain.loop.bleed_exclusion_counter_mode: enum('separate', 'shared') 
  — 운영자 설정. 'separate'=Bleed 재학습이 사전학습 반복 카운터와 분리, 'shared'=같은 카운터 소비
```

### §6.6 예외 승인 — 보강

- 예외 승인으로 접근 B (라벨만 축소)를 긴급 사용하는 것은 **금지**

---

## 9.2 쟁점-02: 맹검 검증 서버 집행

### 결정 요약 (쉬운 말)

운영자가 테스트 결과를 다시 확인(맹검 검증)할 때 **서버가 응답에서 정답 힌트를 전부 제거**. API 두 개로 분리(`/for-verification` vs `/full-view`). 감사 로그 테이블 신규, **보존 3일**. 역할 2개 신규(`feedback_verifier`, `quality_owner`).

### 베이스 §2.7 Admin APIs — 수정·신규

```
GET /admin-api/field-feedback?release_id=...&status=...&role_view=verifier|owner
  → 목록, role_view에 따라 응답 필드 차등

GET /admin-api/field-feedback/{event_id}/for-verification (신규)
  → 응답 허용 목록(allowlist) 방식:
    { event_id (opaque UUID), input_image_url (EXIF 제거본),
      captured_at_bucket (일 단위), batch_id }
  → 숨기는 필드 (키 자체 삭제, null 금지):
    predicted_class_version_id, self_label_version_id, score_vector,
    device_certification_id, contract_hash, release_id, golden_item_id,
    원본 파일명·경로, EXIF 메타(GPS·시각·기종·소프트웨어·설명)

GET /admin-api/field-feedback/{event_id}/full-view (신규, quality_owner만)
  → 전체 필드
  → 접근 조건:
    (a) 세션 사용자가 quality_owner 역할
  → 본인 검증자는 full-view 불가 (독립 검증 보호)

POST /admin-api/field-feedback/{event_id}/blind-verifications (기존)
```

### 베이스 §3.4 field_feedback_event — 신규 필드

```sql
verification_image_object_key VARCHAR(512) NULL
  — EXIF 제거본 저장 경로, 수집 즉시 서버가 생성
```

### 베이스 §3.4 신규 테이블 field_feedback_access_audit

```sql
audit_id UUID PK,
event_id UUID NULL FK(soft)→field_feedback_event,  -- 거부·미존재 대응
actor_id UUID NULL,                                 -- 인증 안 됐으면 null
action ENUM('for_verification','full_view','blind_verification_submit') NOT NULL,
access_outcome ENUM('granted','denied','error') NOT NULL,
denial_reason ENUM('unauthenticated','forbidden_role','verification_incomplete','event_not_found','policy_blocked') NULL,
effective_view ENUM('blinded','full','none') NULL,
occurred_at DATETIME NOT NULL,
request_id VARCHAR(64) NULL,
user_agent_hash CHAR(64) NULL,                      -- IP 등 고위험 식별자 저장 안 함
created_at DATETIME NOT NULL,

INDEX (event_id, occurred_at),
INDEX (actor_id, occurred_at),
INDEX (action, occurred_at),
INDEX (occurred_at)  -- 만료 작업용
```

- **Append-only** (수정·삭제 금지)
- **보존 3일** (사용자 지정, Phase 3 또는 운영 중 법무 검토로 조정 가능)

### 베이스 §1.1 admin-api — 역할 2개 신규

- `feedback_verifier`: `/for-verification`, `POST /blind-verifications`만
- `quality_owner`: 위 + `/full-view` + 분기 리포트 수용

**범용 역할 체계는 Phase 2.5 또는 Phase 3에서 완성** (운영자 엔티티·역할 할당 테이블 등)

### 베이스 §4.9 — 보강

- "감사 로그(`field_feedback_access_audit`)는 집계 불변 원칙 밖, 별도 보안 영역" 추가
- 혼동 행렬·분기 리포트의 분모로 사용 금지

### 베이스 §6.6 — 보강

- "맹검 응답 필드 제거 정책은 예외 승인으로 우회 불가"

---

## 9.3 쟁점-03: 격리 일괄 승인 범위

### 결정 요약 (쉬운 말)

격리 후보 묶음 승인 시 3가지 방식 공존: **해시(기본)**, **ID 리스트(수동)**, **manifest 참조(자동 반복 대량)**. 추가로 **규칙 기반 자동 격리** 기능을 신규 엔티티로 설계 (운영 자동화 핵심).

### 베이스 §6.4 scope_hash 알고리즘 명세

```
scope_hash_version: 1
입력: canonical JSON 배열, 각 원소 = {
  "isolation_id": UUID (하이픈 포함 소문자 36자),
  "object_sha256": char(64)  # 이미지 바이너리 SHA-256
}
배열은 isolation_id ASCII 바이트 오름차순 정렬
빈 집합·중복·유효하지 않은 UUID 거부
해시 출력: SHA-256의 소문자 16진 64자
```

### 베이스 §3.1 isolation_access_control — 신규 필드

```sql
scope_hash_version INT NOT NULL DEFAULT 1,
scope_item_count INT NOT NULL,
content_manifest_hash CHAR(64) NOT NULL  -- 내용 해시 분리 필드
```

**분리 이유**: `scope_hash`(UUID만)와 `content_manifest_hash`(바이너리 포함)를 분리하여 두 목적의 해시가 섞이지 않게.

### 베이스 §3.1 신규 테이블 isolation_bulk_manifest

```sql
manifest_id UUID PK,
created_by UUID NOT NULL,
triggered_by_training_run_id UUID NULL FK,
triggered_by_cycle_id UUID NULL FK→auto_pretrain_cycle,
scope_hash CHAR(64) NOT NULL,
scope_hash_version INT NOT NULL,
item_count INT NOT NULL,
item_list_object_key VARCHAR(512) NOT NULL,  -- object_storage의 UUID 리스트 JSON
state ENUM('pending_approval', 'approved', 'expired') NOT NULL,
created_at DATETIME NOT NULL,
expires_at DATETIME NOT NULL,                 -- 기본 7일
```

### 베이스 §3.1 신규 엔티티 isolation_rule (Z 규칙 기반 자동 격리)

```sql
rule_id UUID PK,
name VARCHAR(200) NOT NULL,
description TEXT,
query_spec JSON NOT NULL,
  -- 조건: { training_run_id?, reason_codes?, loss_threshold?, class_id?, detection_method? }
max_items_per_execution INT NOT NULL,
active_from DATETIME NOT NULL,
active_to DATETIME NULL,
approval_mode ENUM('auto', 'operator_required') NOT NULL,
created_by UUID NOT NULL,
created_at DATETIME NOT NULL,
approval_event_id UUID NULL FK→approval_event
```

### 베이스 §3.1 신규 엔티티 isolation_rule_execution

```sql
execution_id UUID PK,
rule_id UUID NOT NULL FK→isolation_rule,
executed_at DATETIME NOT NULL,
resolved_manifest_id UUID NULL FK→isolation_bulk_manifest,
result_count INT NOT NULL,
status ENUM('resolved', 'awaiting_approval', 'approved', 'rejected') NOT NULL
```

### 베이스 §2.3 Processing — 신규 API

```
POST /admin-api/isolation/bulk-approvals (hash·ids·manifest_ref 3모드)
  { mode: enum('hash','ids','manifest_ref'),
    scope_hash?, scope_hash_version?, expected_count?, query_spec?,  -- hash
    isolation_ids: UUID[]?,                                            -- ids (1~1000)
    manifest_id?,                                                      -- manifest_ref
    reason, idempotency_key }
  → 201 { approval_event_id, scope_hash, scope_item_count, processed_ids_count }
  → 409 { current_hash, current_count, changed_at } (hash mode 불일치)
  → 422 (ids mode 1000 초과)

# 규칙 관리 API
POST /admin-api/isolation/rules
GET  /admin-api/isolation/rules
GET  /admin-api/isolation/rules/{rule_id}
PUT  /admin-api/isolation/rules/{rule_id}
DELETE /admin-api/isolation/rules/{rule_id}
POST /admin-api/isolation/rules/{rule_id}/executions  -- 즉시 실행
```

### 베이스 §4.8 — 보강

- `isolation_set_hash`(§4.8의 반복 안정화 지표)와 `scope_hash`(§6.4)는 **같은 알고리즘(scope_hash_version=1) 공유** 명시

### 베이스 §6.4 — 보강

- "규칙 자동 실행도 반드시 `isolation_bulk_manifest`를 생성하여 X(해시) 또는 manifest_ref 승인 경로로 수렴. 규칙 결과가 승인 API를 거치지 않고 직접 격리 저장소에 투입되면 안 됨"
- Y (ID 리스트) 상한 1000 명시, 초과 시 `422` 거부, manifest_ref 안내

---

## 9.4 쟁점-04: 자동 반복 학습 상태

### 결정 요약 (쉬운 말)

자동 사전학습 cycle에 **5개 주 상태** + 보조 필드. `pipeline_run_ledger`에 cycle 전이 추가. 타임아웃 기본값 **없음**(무제한 대기 + 경고). 서버가 UI용 `display_status` 계산.

### 베이스 §3.3 auto_pretrain_cycle — 신규 필드 10개

```sql
state ENUM('active','paused','completed','failed','cancelled') NOT NULL DEFAULT 'active',
state_version INT NOT NULL DEFAULT 0,  -- 낙관적 잠금
state_changed_at DATETIME NOT NULL,
state_changed_by UUID NULL,

active_phase ENUM('running_training','waiting_data','waiting_approval') NULL,
pause_reason ENUM('operator','timeout_data','timeout_approval') NULL,
completion_reason ENUM('quality_reached','max_iterations') NULL,
failure_reason ENUM('training_error','data_source_unavailable','system_error') NULL,
cancellation_reason ENUM('operator_aborted') NULL,

waiting_since DATETIME NULL,
waiting_for_approval_event_id UUID NULL FK→approval_event,
last_progress_at DATETIME NOT NULL,

-- 조합 강제 (MySQL 8.0+ CHECK)
CONSTRAINT valid_state_combo CHECK (
  (state='active'    AND active_phase IS NOT NULL AND pause_reason IS NULL
   AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
  OR (state='paused'    AND active_phase IS NULL AND pause_reason IS NOT NULL
      AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
  OR (state='completed' AND active_phase IS NULL AND pause_reason IS NULL
      AND completion_reason IS NOT NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
  OR (state='failed'    AND active_phase IS NULL AND pause_reason IS NULL
      AND completion_reason IS NULL AND failure_reason IS NOT NULL AND cancellation_reason IS NULL)
  OR (state='cancelled' AND active_phase IS NULL AND pause_reason IS NULL
      AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NOT NULL)
)
```

### 베이스 기존 `termination_reason` 처리

- **삭제** 또는 deprecated — `completion_reason`·`failure_reason`·`cancellation_reason` 3개로 분리

### 베이스 §3.4 pipeline_run_ledger — 보강

```sql
-- entity_type enum에 추가
'auto_pretrain_cycle'

-- 신규 필드
event_type VARCHAR(80) NOT NULL,       -- 상태 전이 외 트리거 원인 구분
trigger_reason VARCHAR(80) NOT NULL    -- user/system/timeout 등
```

### 베이스 §4.8 — 상태 전이 표 추가

주요 전이:
```
[시작] → active[running_training]
active[running_training] → active[waiting_data] (다음 반복 데이터 필요)
active[running_training] → active[waiting_approval] (격리 승인 필요)
active[waiting_data] → active[running_training] (데이터 로드됨)
active[waiting_approval] → active[running_training] (승인 완료)

active[*] → paused[operator] (운영자 pause)
active[waiting_data] → paused[timeout_data] (타임아웃 — config 설정 시만)
paused[*] → active[running_training|waiting_*] (운영자 resume)

active[*] → completed[quality_reached] (품질 Gate 통과)
active[running_training] → completed[max_iterations] (반복 상한)

active[*] → failed[training_error|data_source_unavailable|system_error]
active[*] → cancelled[operator_aborted] (운영자 abort)
paused[*] → cancelled[operator_aborted]

[종결 상태(completed/failed/cancelled)에서는 재개 불가]
```

### 베이스 §2.5 신규 Admin API

```
GET  /admin-api/cycles?state=active → 목록 + display_status + elapsed_waiting_time
GET  /admin-api/cycles/{id} → 상세 + display_status
POST /admin-api/cycles/{id}/pause  {reason}       → new_state_version
POST /admin-api/cycles/{id}/resume                → new_state_version
POST /admin-api/cycles/{id}/abort  {reason}       → new_state_version
→ 409 (낡은 state_version 요청 시)
```

### 신규 config 키 (기본값 null)

```
pretrain.loop.data_wait_timeout_hours: int|null DEFAULT NULL (범위 1~720)
pretrain.loop.approval_wait_timeout_hours: int|null DEFAULT NULL (범위 1~720)
```

- **null 의미**: 무제한 대기, 경고만 노출
- Phase 3에서 실운영 데이터 기반으로 기본값 확정
- 타임아웃 동작:
  - data_wait timeout → `paused[timeout_data]` 자동 전이 (설정 시만)
  - approval_wait timeout → **자동 pause 금지**, 에스컬레이션 알림만 (승인은 비즈니스 이벤트)

### `display_status` 서버 계산

운영자 UI 응답에 서버가 계산해 반환:
- `state='active' AND active_phase='waiting_data'` → "데이터 대기 중"
- `state='paused' AND pause_reason='timeout_data'` → "데이터 미수신 자동 일시정지"
- `state='completed' AND completion_reason='quality_reached'` → "품질 목표 달성 완료"
- 등

Phase 3 구현에서 각 조합의 표시 문구 확정.

---

## 9.5 쟁점-05: 예외 처리 스마트폰 적용

### 결정 요약 (쉬운 말)

운영자가 특정 폰 예외 처리한 release를 **폰에 전달**하는 방법:
- 폰이 **주기적으로 서버에 묻기**(1시간) + **최초 다운로드 시 1회 확인**
- `block` severity는 **해당 자동 추론만 차단**(앱 전체는 계속 사용 가능)
- 오프라인 **24시간** 허용

### 베이스 §3.4 release_meta.exception_scope — DB 서버 전용 구조 명시

```json
{
  "device_certification_ids": ["cert-uuid-1", ...],
  "class_version_ids": ["class-v-uuid-1", ...],
  "user_notification": {
    "required": bool,
    "severity": "info"|"warning"|"block",
    "message_template": "..."
  },
  "fallback_mode": "none"|"manual_input_only",
  "mitigation_plan_ref": "...",
  "expires_at": "ISO-8601",
  "approved_by": "operator-uuid",
  "approval_event_id": "uuid",
  "scope_policy_version": int
}
```

**중요**: 이 전체 구조는 **서버 측 DB에만** 저장. feeder 응답에는 **요약만** 전달.

### 베이스 §2 신규 API: /applicability

```
GET /api/v1/releases/{release_id}/applicability
  Headers: {
    Authorization: Bearer <token>,
    X-Device-Cert-Id: <cert_id>,
    X-Installation-Token-Hash: <hash>,
    If-None-Match: <etag>?   -- 조건부 GET
  }
  → 200 {
      applicable: bool,
      release_state: enum('active','deprecated','revoked'),
      exception: {
        severity: 'info'|'warning'|'block',
        message: string  -- 서버 생성, 안전한 문구
      } | null,
      fallback_mode: enum('none','manual_input_only') | null,
      policy_version: int,
      server_time: ISO-8601,
      checked_at: ISO-8601,
      valid_until: ISO-8601,
      recheck_after_seconds: int  -- base + ±10분 jitter
    }
    ETag: <version-hash>
  → 304 Not Modified (If-None-Match 일치)
  → 401/403 (인증 실패)
  → 404 (release 없음)
  → 429 (rate limit)
```

**응답 금지 필드** (명문화):
- `class_version_ids`
- `approved_by`, `approval_event_id`
- `device_certification_ids` 전체 목록 (요청자 자신이 포함되는지만 응답)
- 평가 수치·내부 scope JSON
- `mitigation_ref`는 기본 생략, 공개 확인 시만 포함

### 베이스 §2.6 Release — 보강

예외 승인 발생 시:
1. `release_approval.exception_scope` 저장 (쟁점-02 결정과 동일)
2. `release_meta.exception_scope` DB 반영
3. `policy_version` 증가 (ETag 캐시 무효화)
4. 서버 `/applicability` 응답에 즉시 반영
5. feeder는 다음 폴링 또는 최초 다운로드 시 반영

**정책 충돌 우선순위**:
```
1. release_state='revoked' → applicable=false (전역 차단)
2. release_state='active' AND 요청 device_cert가 exception_scope.device_certification_ids에 포함 → severity 적용
3. release_state='deprecated' → warning 자동 노출 + applicable=true (호환성 유지)
4. 그 외 → applicable=true
```

### feeder 측 로직 (Phase 3 구현 가이드)

- **최초 다운로드 시**: `/applicability` 1회 호출. `applicable=false`면 설치 중단 + 사용자 알림. `true`면 설치 완료.
- **운영 중 폴링**: `recheck_after_seconds`마다 호출 (기본 3600 + jitter), ETag 기반 조건부 GET.
- **`block` severity 시**: 해당 릴리스·조합의 **자동 추론만 중단**. 앱 다른 기능(촬영·조회·기존 결과 열람 등)은 **계속 사용 가능**.
- **`fallback_mode='manual_input_only'` 시**: 사용자가 라벨 수동 입력 가능. 별도 "**사용자 입력, 미검증**" 플래그로 저장. §2.7 field feedback 및 §3.4 검증 모델과 연결해 명세(Phase 3 구현).
- **오프라인 24시간 grace**: 마지막 응답 + 24시간까지만 캐시 유효. 초과 시 추론 중단 + "오프라인 상태 오래됨" 안내. `applicable=false` 캐시는 **즉시 적용** (grace 적용 안 함).

### 신규 config 키

```
feeder.applicability.poll_interval_seconds: int DEFAULT 3600 (범위 300~21600)
feeder.applicability.jitter_seconds: int DEFAULT 600 (범위 0~1800)
feeder.applicability.cache_grace_hours: int DEFAULT 24 (범위 1~168)
```

### 쟁점-02와의 분리 명시

- `/api/v1/field-feedback/*` (쟁점-02 맹검 검증)와 `/api/v1/releases/*/applicability` (쟁점-05 예외 집행)은 **경로·DTO·권한 모두 분리**
- 두 API가 서로의 민감 데이터를 응답에 포함하지 않음

---

## 9.6 쟁점-06: Golden 콜드 스타트

### 결정 요약 (쉬운 말)

플랫폼 처음 시작 시 Golden Set 만들기: **운영자 수동 큐레이션(X)이 기본**. "Golden 용도로 따로 떼어둔 사진"만 **엄격 조건부**로 빠른 시작(Y) 허용. 최소 10장은 **임시 하한**(통계 보증 아님). 역할 체계는 **capability만** 정의, 매핑은 Phase 2.5/3.

### 베이스 §3.2 golden_set_version — 신규 필드 15개

```sql
version_no INT UNIQUE NOT NULL,
state ENUM('candidate', 'approved', 'retired') NOT NULL,
creation_mode ENUM('manual_curation', 'bootstrap_from_hold_out_split') NOT NULL,
derived_from_snapshot_id UUID NULL FK→dataset_snapshot,
source_manifest_hash CHAR(64) NOT NULL,
curation_policy_version VARCHAR(40) NOT NULL,
class_map_hash CHAR(64) NOT NULL,
preprocess_contract_hash CHAR(64) NOT NULL,
item_count_by_class JSON NOT NULL,                -- {class_version_id: count}
overlap_check_hash CHAR(64) NOT NULL,             -- TEST 중복 검사 결과
development_exposure_status ENUM('isolated', 'tested_only', 'exposed') NOT NULL,
  -- isolated=학습 미노출, tested_only=별도 평가에만, exposed=학습/튜닝 사용(Y 금지 사유)
created_by UUID NOT NULL,
approved_by UUID NULL,  -- state=approved 시 필수
approval_event_id UUID NULL FK→approval_event,
created_at DATETIME NOT NULL,
approved_at DATETIME NULL
```

### 베이스 §3.2 golden_set_item — 추가 필드

```sql
assignment_id UUID NOT NULL FK→class_assignment,
byte_hash CHAR(64) NOT NULL,                      -- 바이너리 중복 검사용
label_verification_state ENUM('verified', 'pending') NOT NULL,
label_verified_by UUID NULL,
inclusion_reason TEXT NULL
```

### 베이스 §3.2 신규 테이블 golden_set_candidate

```sql
candidate_id UUID PK,
golden_version_id UUID NULL FK→golden_set_version,
class_version_id UUID NOT NULL FK→food_class_version,
image_id UUID NOT NULL FK→image_object,
assignment_id UUID NOT NULL FK→class_assignment,
state ENUM('pending', 'selected', 'rejected') NOT NULL,
added_by UUID NOT NULL,
added_at DATETIME NOT NULL,
reviewed_by UUID NULL,
reviewed_at DATETIME NULL,
rejection_reason TEXT NULL,
INDEX (golden_version_id, state),
INDEX (class_version_id, state)
```

### 베이스 §2.4 Admin API — Golden 발행 4개

```
POST /admin-api/golden-sets/candidates
  { class_version_id, image_ids: UUID[] }
  → (capability: golden.candidate.create)

PATCH /admin-api/golden-sets/candidates/{id}
  { state: 'selected'|'rejected', reason }
  → (capability: golden.candidate.review)

POST /admin-api/golden-sets/versions
  { candidate_ids: UUID[], reason, idempotency_key }
  → (capability: golden.version.approve)
  → 검증 조건 (모두 통과):
    1. 각 클래스별 최소 표본 수(10) 충족
    2. TEST 이미지와 byte_hash 중복 없음 (overlap_check_hash 산출·저장)
    3. 라벨 verified 상태
    4. **창작자(added_by) ≠ 승인자(approved_by)**
    5. idempotency_key 멱등성
  → 응답: { golden_version_id, overlap_check_hash, item_count_by_class }
  → 422 (검증 실패 사유 명시)

POST /admin-api/golden-sets/bootstrap-from-hold-out-split (Y, 엄격 조건)
  { snapshot_id, reason, development_exposure_status, idempotency_key }
  → 입력 snapshot이 'isolated' 상태 증명 필요
  → development_exposure_status='exposed' 또는 'tested_only'면 즉시 거부
  → TEST 복사가 아니라 "별도 보류 split"만 허용
```

### 베이스 §6.1 Golden Set 운영 — 보강

**추가할 원칙**:
- "Golden 평가 분모와 Phase 1 P2의 **학습 이미지 분모는 서로 다른 모집단**이다. 한쪽 충족으로 다른 쪽을 충족하지 않는다."
- "클래스별 최소 10장(`golden_set.min_items_per_class`)은 **운영 시작 제안값**이며, **통계적 충분성을 보증하지 않는다**. 표본수 산정과 신뢰구간은 Phase 3에서 확정한다."
- "표본수 10 미만은 `insufficient_support`. 10 이상이어도 클래스별 정밀도·재현율·F1과 신뢰구간을 표본수와 함께 보고하며, Gate 합격을 자동으로 의미하지 않는다."
- "80% 품질 기준 통과/실패 판정은 신뢰구간 하한 기준을 Phase 3 전에 정하기 전에는 '관측값'과 '판정 가능 여부'를 분리해 표시한다."

### Capability 정의 (역할 아님)

```
golden.candidate.create     - 후보 이미지 추가
golden.candidate.review     - 후보 심사(선택/거부)
golden.version.approve      - 버전 발행 승인 (창작자와 분리)
golden.version.retire       - 버전 은퇴 (사용 중지)
```

**역할 매핑은 Phase 2.5/3** (쟁점-02와 일관)

### 신규 config 키

```
golden_set.min_items_per_class: int DEFAULT 10 (범위 1~1000)
  — 운영 시작 제안값, 통계적 충분성 미보장
golden_set.require_distinct_creator_approver: bool DEFAULT true
  — 창작자-승인자 분리 강제
```

---

## 9.7 쟁점-07: 클래스 병합 후 release

### 결정 요약 (쉬운 말)

운영자가 두 클래스를 합치면: **기존 release 유지**(쟁점-01 일관), 영향 보고서 자동 생성, 운영자가 재학습 트리거 결정, 새 release 활성화 시 기존 **deprecated**. 병합 재학습 알고리즘은 **Phase 3에서 확정**. 알림은 담당자·상태·경과 시간까지 상세.

### 베이스 §4.9 label_change_impact_report — 신규 필드 10개

```sql
change_type ENUM('bleed_exclusion', 'class_merge') NOT NULL,
source_class_version_ids JSON<UUID[]> NOT NULL,    -- 병합 원본
target_class_version_id UUID NOT NULL FK→food_class_version,
label_mapping JSON NULL,                           -- 병합 시 source→target 매핑
affected_image_count INT NOT NULL,
affected_golden_item_count INT NOT NULL,
recommended_training_plan ENUM(
  'classifier_only_finetune',
  'full_retrain',
  'merge_specific'                                 -- 병합 전용 (Phase 3 알고리즘)
) NOT NULL,
resolved_state ENUM(
  'open',
  'analysis_complete',
  'training_in_progress',
  'release_approved',
  'user_transition_complete'
) NOT NULL,
assigned_to UUID NULL,                             -- 담당자
last_state_changed_at DATETIME NOT NULL
```

### 베이스 §3.3 training_run — 신규 필드 (쟁점-01 enum 확장)

```sql
trigger_reason ENUM(
  'user_request',
  'auto_pretrain_iteration',
  'bleed_exclusion',       -- 쟁점-01
  'class_merge'            -- 쟁점-07 신규
) NOT NULL,

-- 병합 전용 필드
source_merge_version_id UUID NULL FK→food_class_version,
source_impact_report_id UUID NULL FK→label_change_impact_report
```

### 베이스 §2.6 Release — 병합 처리 흐름

```
병합 승인 (approval_event):
  1. food_class_version { change_type='merge', parent_class_ids=[A,B], approval_event_id } 생성
  2. 원본 food_class.lifecycle_state → 'merged'
  3. §4.9 자동 영향 분석 실행:
     - label_change_impact_report 생성 (change_type='class_merge', resolved_state='open')
     - affected_refs: 영향 active release·snapshot·evaluation_run·golden_set_version
  4. 운영자 대시보드 알림 (미해결 리스트에 추가)

운영자 조치:
  - impact report 확인 → 학습 계획 선택 (병합 전용 또는 운영자 판단)
  - POST /admin-api/training-runs {
      trigger_reason='class_merge',
      source_merge_version_id,
      source_impact_report_id,
      phase_plan: (운영자 선택),
      ... }
  - impact report.resolved_state → 'training_in_progress'
  - 학습 완료 → 신규 release candidate
  - 운영자 승인 → impact report.resolved_state → 'release_approved'
  - 활성화 시점:
    * 신규 release.status → 'active'
    * 영향받던 기존 active release → 'deprecated' (쟁점-01 일관, 설치 앱은 유지)
    * impact report.resolved_state → 'user_transition_complete'
  - 승인 없이 **자동 revoke 금지**
```

### 베이스 §2 신규 Admin API

```
GET /admin-api/classes/{class_version_id}/merge-impact
  → 196 { label_change_impact_report, affected_releases, affected_snapshots,
          recommended_action: 'retrain' }

GET /admin-api/impact-reports?resolved_state=open,analysis_complete,training_in_progress
  → 미해결 보고서 목록 (운영자 대시보드용)
  → 응답 포함: report_id, change_type, source/target class_version_ids,
      affected_releases(active_since 포함), assigned_to, last_state_changed_at,
      elapsed_hours, recommended_training_plan, current_training_run_id,
      new_release_candidate_id

PATCH /admin-api/impact-reports/{id}/assign
  { assigned_to: UUID }

PATCH /admin-api/impact-reports/{id}/state
  { resolved_state: enum }
```

### 분기 품질 리포트 보강 (쟁점-02 §5와 결합)

쟁점-02 분기 리포트의 "라벨 변경 영향 집계" 세분화:
- 기간 시작 미해결 수
- 기간 중 신규 수
- 기간 중 해결 수 (state='user_transition_complete' 도달)
- 기간 종료 잔량
- 유형별(bleed·merge) 분포
- 가장 오래 열린 보고의 경과 시간
- 다음 분기 조치 계획

### 병합 전용 학습 계획 Phase 2 입력·평가 요건

알고리즘 자체는 [Phase 3에서 확정] — Phase 2는 **요건만** 정의:

**입력 요건**:
- 병합 전 각 부모 클래스의 모든 학습 이미지가 target class_version_id로 **재라벨링된 새 snapshot**
- 재라벨링 이력은 `class_assignment`에 신규 레코드로 기록 (기존 assignment valid_to 설정)
- `label_change_impact_report.label_mapping`에 source→target 매핑 명시

**평가 요건**:
- 새 모델의 Golden 평가에서 target class에 대한 지표 측정
- 부모 클래스 전체 분기의 혼동 행렬 비교 (병합 전 vs. 병합 후)
- Golden Set 커버리지 재검증 (쟁점-06 `insufficient_support` 체크 적용)

---

## 9.8 Cycle 1 섹션 ↔ Cycle 2 변경 인덱스 (역참조)

Cycle 1 섹션별로 Cycle 2에서 변경이 발생한 쟁점들의 역인덱스:

| Cycle 1 섹션 | 영향 쟁점 | 주요 변경 유형 |
|---|---|---|
| **§1.1** 컴포넌트 책임 | 쟁점-02 | admin-api 역할 2개 추가 (feedback_verifier, quality_owner) |
| **§2** API 전반 | 쟁점-05, 쟁점-07 | /applicability, /impact-reports 신규 |
| **§2.3** Processing | 쟁점-03 | bulk-approvals API, 규칙 관리 API |
| **§2.4** Snapshot | 쟁점-06 | Golden 발행 4개 API |
| **§2.5** Train | 쟁점-04 | cycle pause/resume/abort API |
| **§2.6** Release | 쟁점-01, 쟁점-05, 쟁점-07 | 자동 트리거, applicability 반영, 병합 분기 |
| **§2.7** Field Feedback | 쟁점-02 | /for-verification, /full-view 분리 |
| **§3.1** 클래스·이미지·격리 | 쟁점-03, 쟁점-07 | isolation_bulk_manifest·rule·execution 신규, food_class lifecycle |
| **§3.2** Snapshot·Golden·계약 | 쟁점-06 | golden_set_version 15필드, golden_set_candidate 신규 |
| **§3.3** 학습·평가·릴리스·기기 | 쟁점-01, 쟁점-04, 쟁점-07 | training_run 신규 필드, auto_pretrain_cycle 상태, release_approval |
| **§3.4** 현장 피드백·설정·승인 | 쟁점-02, 쟁점-05 | field_feedback_access_audit, release_meta.exception_scope |
| **§4.3** Bleed 탐지 | 쟁점-01 | 제외 후 모델 처리 |
| **§4.8** 오케스트레이션 | 쟁점-01, 쟁점-03, 쟁점-04 | 트리거 체인, 상태 전이표 |
| **§4.9** 집계 불변 | 쟁점-02, 쟁점-07 | 감사 로그 예외, label_change_impact_report 확장 |
| **§6.1** Golden Set | 쟁점-06 | 10장 "통계 미보증", capability 정의 |
| **§6.4** 격리 접근 통제 | 쟁점-03 | scope_hash 알고리즘, 규칙 자동 실행 |
| **§6.6** Release 예외 승인 | 쟁점-01, 쟁점-02 | 접근 B 금지, 맹검 필드 우회 금지 |

---

## 9.9 Phase 3 이관 사항 (Cycle 2에서 결정 안 한 것)

Cycle 2 결정에서 **Phase 3로 미룬 세부**:

| 항목 | 이관 사유 | 결정 보류 쟁점 |
|---|---|---|
| 운영자 엔티티·범용 역할 체계 | Phase 2.5/3에서 통합 설계 | 쟁점-02, 쟁점-06 |
| 타임아웃 기본값 (data_wait, approval_wait) | 실운영 데이터 확인 후 | 쟁점-04 |
| 병합 전용 학습 알고리즘 | 실측 후 알고리즘 선택 | 쟁점-07 |
| Golden 최소 표본 수 통계적 산정 | 표본수 산정 방법 Phase 3 | 쟁점-06 |
| feeder applicability 폴링 주기 실측 조정 | Phase 3 설치 수별 부하 측정 후 | 쟁점-05 |
| 감사 로그 보존 3일의 법무 재검토 | 운영 중 조정 | 쟁점-02 |
| display_status 표시 문구 | Phase 3 UI 구현 시 | 쟁점-04 |
| Z 규칙 기반 자동 격리의 어드민 UX | Phase 3 UI 구현 시 | 쟁점-03 |
| 수동 입력(manual_input_only) 검증 경로 상세 | Phase 3 구현 시 §2.7 field feedback 연결 | 쟁점-05 |
| Golden Set `development_exposure_status` 증명 흐름 | Phase 3 구현 시 | 쟁점-06 |

---

## 9.10 통합 체크리스트 (Phase 3 구현 전 반드시 확인)

| 체크 | 확인 사항 |
|---|---|
| ☐ | 7개 쟁점의 모든 신규 테이블이 §3에 추가됨 |
| ☐ | 7개 쟁점의 모든 신규 API가 §2에 추가됨 |
| ☐ | 7개 쟁점의 모든 신규 config 키가 config-registry 네임스페이스에 등록됨 |
| ☐ | 쟁점 간 일관성 (쟁점-01·07 공통 흐름, 쟁점-02·05 서버 전용, 쟁점-02·06 역할 체계 Phase 2.5/3 이관) |
| ☐ | Phase 1 기능목표와의 Traceability 유지 (P1~P8 지표 ↔ Phase 2 스키마 매핑) |
| ☐ | 모든 enum·CHECK 제약이 DB 레벨에서 집행 가능한지 Phase 3 구현 시 확인 |
| ☐ | API 응답 금지 필드 (쟁점-02·05) 명시 테스트 |
| ☐ | 쟁점 간 중복 승인 이벤트·멱등성 처리 명세 확인 |

---

## 9.11 결론

Cycle 2 보강은 Phase 2 Cycle 1 아키텍처의 **설계 공백 7건을 모두 메꾸는** 통합 결정서입니다. 베이스 문서(`cycle-01/03_재작성_codex.md`)와 함께 Phase 2 최종 설계를 구성하며, Phase 3 구현의 **대상 명세**를 완성합니다.

**다음 단계 권고**:
1. 사용자 Gate 2 재승인 (본 문서 + 베이스 통합 상태)
2. Phase 3 Cycle 1 (데이터 레이어) 재개 — 중단된 `refactor/cycle-01` 브랜치에서 지시서 업데이트 후 Codex 재실행

**또는**:
- Phase 2.5 V-2 검증 사이클 수행 (다른 모드로 추가 공백 탐색)
- 또는 Cycle 3 쟁점별 분석 (새로 발견되는 쟁점이 있으면)
