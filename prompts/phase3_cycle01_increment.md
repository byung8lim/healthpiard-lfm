# Codex 지시서 — Phase 3 Cycle 1 §9 증분 반영

**중요**: 이전 Codex 세션이 생성한 Cycle 1 베이스라인(12개 테이블 + 4개 서비스 + 11 테스트 통과)이 이미 커밋돼 있다. 이번 작업은 그 위에 **§9 Cycle 2 보강**(7개 쟁점 결정)을 **증분 반영**하는 것이다. 처음부터 다시 쓰지 말고 기존 코드 위에 **추가·확장**만 하라. `--sandbox workspace-write`.

## 사전 상태 확인

- 브랜치: `refactor/cycle-01` (베이스라인 커밋됨)
- 기존 파일: `server/lfm-server/app/{config,approval,ledger,isolation,db}/` + 11 테스트
- 기존 마이그레이션: `server/lfm-server/db/migration/V001__core_v4_schema.sql` (12 테이블)

## 참조

- **§9 Cycle 2 보강**: `docs/agents/phase2-아키텍처/cycle-02/03_cycle2보강_claude.md` (필수 숙독)
- 베이스: `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` (참조)
- 이전 변경 요약: `docs/agents/phase3-리팩토링/cycle-01/01_변경요약_codex.md` (한글 인코딩 깨짐, 파일명만 참조)

## 증분 반영 작업 (추가·확장만)

### A. V002 신규 마이그레이션 생성

파일: `server/lfm-server/db/migration/V002__cycle2_additions.sql`

#### A.1 신규 테이블 5개

1. **`isolation_bulk_manifest`** (쟁점-03):
   ```sql
   manifest_id CHAR(36) PK,
   created_by CHAR(36) NOT NULL,
   triggered_by_training_run_id CHAR(36) NULL,  -- FK는 Cycle 2에서 추가
   triggered_by_cycle_id CHAR(36) NULL,          -- FK는 아래 auto_pretrain_cycle 참조
   scope_hash CHAR(64) NOT NULL,
   scope_hash_version INT NOT NULL,
   item_count INT NOT NULL,
   item_list_object_key VARCHAR(512) NOT NULL,
   state ENUM('pending_approval','approved','expired') NOT NULL,
   created_at DATETIME NOT NULL,
   expires_at DATETIME NOT NULL,
   INDEX (state, expires_at)
   ```

2. **`isolation_rule`** (쟁점-03 Z):
   ```sql
   rule_id CHAR(36) PK,
   name VARCHAR(200) NOT NULL,
   description TEXT NULL,
   query_spec JSON NOT NULL,
   max_items_per_execution INT NOT NULL,
   active_from DATETIME NOT NULL,
   active_to DATETIME NULL,
   approval_mode ENUM('auto','operator_required') NOT NULL,
   created_by CHAR(36) NOT NULL,
   created_at DATETIME NOT NULL,
   approval_event_id CHAR(36) NULL, -- FK→approval_event
   FOREIGN KEY (approval_event_id) REFERENCES approval_event(approval_event_id)
   ```

3. **`isolation_rule_execution`** (쟁점-03):
   ```sql
   execution_id CHAR(36) PK,
   rule_id CHAR(36) NOT NULL,
   executed_at DATETIME NOT NULL,
   resolved_manifest_id CHAR(36) NULL,
   result_count INT NOT NULL,
   status ENUM('resolved','awaiting_approval','approved','rejected') NOT NULL,
   FOREIGN KEY (rule_id) REFERENCES isolation_rule(rule_id),
   FOREIGN KEY (resolved_manifest_id) REFERENCES isolation_bulk_manifest(manifest_id),
   INDEX (rule_id, executed_at)
   ```

4. **`field_feedback_access_audit`** (쟁점-02 11필드):
   ```sql
   audit_id CHAR(36) PK,
   event_id CHAR(36) NULL,  -- FK soft (field_feedback_event는 Cycle 2)
   actor_id CHAR(36) NULL,
   action ENUM('for_verification','full_view','blind_verification_submit') NOT NULL,
   access_outcome ENUM('granted','denied','error') NOT NULL,
   denial_reason ENUM('unauthenticated','forbidden_role','verification_incomplete','event_not_found','policy_blocked') NULL,
   effective_view ENUM('blinded','full','none') NULL,
   occurred_at DATETIME NOT NULL,
   request_id VARCHAR(64) NULL,
   user_agent_hash CHAR(64) NULL,
   created_at DATETIME NOT NULL,
   INDEX (event_id, occurred_at),
   INDEX (actor_id, occurred_at),
   INDEX (action, occurred_at),
   INDEX (occurred_at)  -- 3일 보존 삭제 작업용
   ```

5. **`auto_pretrain_cycle`** (쟁점-04 10필드 + CHECK):
   ```sql
   cycle_id CHAR(36) PK,
   target_classes JSON NOT NULL,
   quality_target DECIMAL(5,4) NOT NULL,
   max_iterations INT NOT NULL,
   started_at DATETIME NOT NULL,
   finished_at DATETIME NULL,
   state ENUM('active','paused','completed','failed','cancelled') NOT NULL DEFAULT 'active',
   state_version INT NOT NULL DEFAULT 0,
   state_changed_at DATETIME NOT NULL,
   state_changed_by CHAR(36) NULL,
   active_phase ENUM('running_training','waiting_data','waiting_approval') NULL,
   pause_reason ENUM('operator','timeout_data','timeout_approval') NULL,
   completion_reason ENUM('quality_reached','max_iterations') NULL,
   failure_reason ENUM('training_error','data_source_unavailable','system_error') NULL,
   cancellation_reason ENUM('operator_aborted') NULL,
   waiting_since DATETIME NULL,
   waiting_for_approval_event_id CHAR(36) NULL,
   last_progress_at DATETIME NOT NULL,
   FOREIGN KEY (waiting_for_approval_event_id) REFERENCES approval_event(approval_event_id),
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

#### A.2 기존 테이블 ALTER (2건)

1. **`isolation_access_control`** (쟁점-03 3신규 필드):
   ```sql
   ALTER TABLE isolation_access_control
     ADD COLUMN scope_hash_version INT NOT NULL DEFAULT 1 AFTER scope_hash,
     ADD COLUMN scope_item_count INT NOT NULL DEFAULT 0 AFTER scope_hash_version,
     ADD COLUMN content_manifest_hash CHAR(64) NOT NULL DEFAULT '' AFTER scope_item_count;
   -- 주: 신규 레코드부터 유효값. 기존 레코드가 있으면 운영 데이터 백필 작업 별도.
   ```

2. **`pipeline_run_ledger`** (쟁점-04):
   ```sql
   -- V001의 entity_type이 ENUM이면 추가, VARCHAR이면 그대로
   ALTER TABLE pipeline_run_ledger
     ADD COLUMN event_type VARCHAR(80) NOT NULL DEFAULT '' AFTER to_state,
     ADD COLUMN trigger_reason VARCHAR(80) NOT NULL DEFAULT '' AFTER event_type;
   -- entity_type에 'auto_pretrain_cycle' 포함 (ENUM이면 MODIFY, VARCHAR이면 그대로)
   ```

**중요**: V001의 실제 스키마를 먼저 읽어 `entity_type`이 ENUM인지 VARCHAR인지 확인하고 ALTER 작성.

### B. 신규 서비스 모듈 3개

#### B.1 `server/lfm-server/app/isolation/` 확장 (쟁점-03)

기존 파일 유지. 다음 3개 파일 신규 추가:

- **`scope_hash.py`** (쟁점-03):
  - `compute_scope_hash(items: list[dict]) -> tuple[str, int]`:
    - 입력: `[{isolation_id: UUID str, object_sha256: 64 hex}]`
    - UUID 소문자 정규화 + 오름차순 정렬 + canonical JSON
    - 중복·빈 집합·유효하지 않은 UUID → `ValueError`
    - 반환: (SHA-256 소문자 16진 64자, item_count)
  - `compute_content_manifest_hash(items) -> str`: 유사하지만 content_sha256 기반 분리 해시

- **`bulk_approval.py`** (쟁점-03):
  - `BulkApprovalService`:
    - `create(mode: 'hash'|'ids'|'manifest_ref', payload: dict, reason, idempotency_key) -> result`
    - `hash` 모드: 서버 재계산 vs. 입력 해시 비교 → 불일치면 `ConflictError` (409)
    - `ids` 모드: 1000 초과면 `ValueError` (422), isolation_access_control 생성
    - `manifest_ref` 모드: `isolation_bulk_manifest` state='approved'로 전환

- **`rule_engine.py`** (쟁점-03 Z):
  - `IsolationRuleService`:
    - `create_rule(...)`, `list_rules()`, `update_rule(rule_id, ...)`, `delete_rule(rule_id)`
    - `execute_rule(rule_id, actor_id) -> execution_id`:
      - query_spec 파싱 + 간단한 실행 (실제 쿼리는 Cycle 2 training_run·image_quality 테이블 필요하므로 **스텁 구현** OK)
      - `isolation_bulk_manifest` 생성 + `isolation_rule_execution` 기록
      - `approval_mode='auto'`면 즉시 approved, `operator_required`면 awaiting_approval

#### B.2 `server/lfm-server/app/audit/` 신규 (쟁점-02)

- `__init__.py`
- `models.py`: `FieldFeedbackAccessAudit` (11필드 pydantic)
- `repository.py`: INSERT only, 조회
- `service.py`:
  - `AccessAuditService`:
    - `record(event_id?, actor_id?, action, access_outcome, denial_reason?, effective_view?, request_id?, user_agent_hash?)` → audit_id
    - `purge_expired(retention_days: int = 3) -> int`: 보존 기간 초과 레코드 삭제 (크론용)

#### B.3 `server/lfm-server/app/cycle/` 신규 (쟁점-04)

- `__init__.py`
- `models.py`: `AutoPretrainCycle` (10 신규 필드 포함 pydantic)
- `state_machine.py`:
  - `ALLOWED_TRANSITIONS: dict` — 5상태 간 유효 전이 정의
  - `validate_transition(from_state, to_state, from_phase?, to_phase?)`
  - `calculate_display_status(cycle) -> str`:
    - 상태 조합별 한국어 표시 문구 (`'데이터 대기 중'`, `'운영자 일시정지'` 등)
- `repository.py`: 낙관적 잠금 UPDATE 패턴
- `service.py`:
  - `CycleService`:
    - `create(target_classes, quality_target, max_iterations, actor_id) -> cycle_id`
    - `pause(cycle_id, actor_id, reason, expected_state_version) -> new_version`
    - `resume(cycle_id, actor_id, expected_state_version) -> new_version`
    - `abort(cycle_id, actor_id, reason, expected_state_version) -> new_version`
    - 모두 `state_version` 불일치 시 `ConflictError` (409)
    - 전이 기록은 `pipeline_run_ledger`에 `entity_type='auto_pretrain_cycle'`, `event_type='state_transition'`, `trigger_reason`으로 기록

### C. config-registry 키 등록 (`server/lfm-server/app/config/`)

기존 `config/service.py` 또는 신규 `config/defaults.py`에 Cycle 2 결정 키 등록:

```python
CYCLE2_DEFAULT_KEYS = [
    # 쟁점-01
    {"namespace": "pretrain", "key_name": "loop.bleed_exclusion_counter_mode",
     "type": "string", "default": "separate",
     "allowed": ["separate", "shared"]},
    # 쟁점-04
    {"namespace": "pretrain", "key_name": "loop.data_wait_timeout_hours",
     "type": "int", "default": None, "nullable": True, "range": [1, 720]},
    {"namespace": "pretrain", "key_name": "loop.approval_wait_timeout_hours",
     "type": "int", "default": None, "nullable": True, "range": [1, 720]},
    # 쟁점-05
    {"namespace": "feeder", "key_name": "applicability.poll_interval_seconds",
     "type": "int", "default": 3600, "range": [300, 21600]},
    {"namespace": "feeder", "key_name": "applicability.jitter_seconds",
     "type": "int", "default": 600, "range": [0, 1800]},
    {"namespace": "feeder", "key_name": "applicability.cache_grace_hours",
     "type": "int", "default": 24, "range": [1, 168]},
    # 쟁점-06
    {"namespace": "golden_set", "key_name": "min_items_per_class",
     "type": "int", "default": 10, "range": [1, 1000]},
    {"namespace": "golden_set", "key_name": "require_distinct_creator_approver",
     "type": "bool", "default": True},
]
```

이 상수는 **참조용**. 실제 publish는 운영자가 어드민 API를 통해 수행하거나 bootstrap 스크립트에서.

### D. 테스트 추가

신규 모듈 각각 테스트:

- `tests/test_scope_hash.py`: 재현성·정렬·중복 거부·빈 집합 거부
- `tests/test_bulk_approval.py`: 3모드 성공·hash mismatch 409·ids 1000 초과 422
- `tests/test_rule_engine.py`: 규칙 생성·실행·자동 승인 vs. 대기
- `tests/test_audit.py`: 성공·거부·오류 기록·3일 보존 삭제
- `tests/test_cycle.py`: 상태 전이 성공·차단·낙관적 잠금 충돌·display_status

### E. V001 SQL 보존

**V001 수정 금지**. 모든 변경은 V002에서. `isolation_access_control` 신규 필드는 V002 ALTER로.

## 범위 밖 (Cycle 2 이후)

- training_run, evaluation_run, model_release, field_feedback_event — Cycle 2
- isolation_bulk_manifest.triggered_by_training_run_id FK 추가 — Cycle 2
- field_feedback_access_audit.event_id FK 추가 — Cycle 2

## 커밋 전략

다음 순서로 **여러 커밋**:

1. `feat(db): V002 cycle 2 additions migration` — V002 SQL
2. `feat(isolation): scope_hash + bulk approval + rule engine (쟁점-03)` — isolation/*
3. `feat(audit): field feedback access audit with 3-day retention (쟁점-02)` — audit/*
4. `feat(cycle): auto_pretrain_cycle state machine (쟁점-04)` — cycle/*
5. `feat(config): register cycle 2 default keys` — config/defaults.py
6. `test: unit tests for cycle 2 additions`

**모든 커밋에** Co-Authored-By: Codex (gpt-6-luna) 포함.

**푸시 하지 말 것**.

## 산출 보고

완료 후: `docs/agents/phase3-리팩토링/cycle-01/02_cycle2증분_codex.md`

리포트:
1. V002 신규 테이블 5개·ALTER 2건 요약
2. 신규 서비스 모듈 3개 (isolation 보강·audit·cycle) 파일 목록·크기
3. 핵심 설계 결정 (CHECK 제약 적용, 낙관적 잠금, 보존 삭제 패턴)
4. 테스트 추가 건수·통과 상태
5. 알려진 TODO (field_feedback_event FK 등 Cycle 2 이관)

## 작성 규칙

- **한국어 주석·docstring**
- 기존 코드 스타일 유지 (이전 Codex 세션 코드와 일관성)
- 모든 신규 함수에 Phase 2 §/쟁점 번호 주석
- 민감 정보 로그 금지
- 환경변수 신규 안 추가 (품질 임계값은 config-registry)

## 종료 조건

- V002 생성, ALTER 2건 포함
- 신규 모듈 3개 완전 구현 + 테스트
- config 키 등록 상수 추가
- 모든 테스트 통과 (기존 11 + 신규 ~15 = 26+)
- 리포트 저장
- 푸시 없음
