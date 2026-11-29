# Codex 지시서 — Phase 3 Cycle 1 리팩토링 (데이터 레이어, §9 Cycle 2 보강 반영)

너는 AGENTS.md §5 리팩토링 워크플로의 "리팩토링 담당(홀수 사이클 Codex)"이다. **이번 실행은 `--sandbox workspace-write`로 파일 쓰기 허용됨.**

## 사전 전제

- 현재 브랜치: `refactor/cycle-01` (main과 동기)
- v4 코드베이스는 **아직 비어있다**. 이번 사이클이 v4 코드의 첫 뼈대를 만든다. "리팩토링"은 v3 자산을 참조 삼아 v4 코드로 **재구현**하는 작업이다.
- v3 참조(읽기 전용): `reference/healthpiard-lfm.v3/`
- Phase 2 최종 설계 (**두 문서 모두 숙독 필수**):
  - 베이스: `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md`
  - **§9 Cycle 2 보강**: `docs/agents/phase2-아키텍처/cycle-02/03_cycle2보강_claude.md`
- Phase 1 기능목표 참조: `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md`

## ⚠️ 중요: §9 Cycle 2 보강 반영 필수

이 사이클은 7개 쟁점(쟁점-01~07) 결정이 **모두 반영된 상태**로 데이터 레이어를 구현해야 한다. §9의 각 쟁점별 스키마·config·원칙을 모두 숙지하고 코드에 반영하라.

## Cycle 1 범위 (데이터 레이어 + 프로젝트 스캐폴드)

### 1. 프로젝트 디렉토리 스캐폴드

```
server/lfm-server/     (Python FastAPI)
  ├── app/
  │   ├── __init__.py
  │   ├── main.py      (FastAPI 앱 진입점 뼈대)
  │   ├── config/      (config-registry)
  │   ├── approval/    (approval-ledger)
  │   ├── ledger/      (pipeline_run_ledger)
  │   ├── isolation/   (isolation-repository + rule engine)
  │   ├── audit/       (field_feedback_access_audit — 쟁점-02)
  │   ├── cycle/       (auto_pretrain_cycle 상태 머신 — 쟁점-04)
  │   └── db/          (DB 접속 공통)
  ├── db/
  │   └── migration/   (Flyway 스타일 .sql)
  ├── tests/
  ├── pyproject.toml
  └── README.md

server/admin-server/   (Spring Boot 뼈대만 — 디렉토리 + README)
feeder/                (Flutter 뼈대만 — 디렉토리 + README)
```

### 2. MySQL 스키마 마이그레이션 V001

파일: `server/lfm-server/db/migration/V001__core_v4_schema.sql`

**MySQL 8.0+** 기준 DDL. UTF-8/InnoDB. UUID는 **`CHAR(36)`** 사용 (UUID v4 하이픈 포함 소문자, 쟁점-03 scope_hash 알고리즘과 호환).

각 테이블 위에 **해당 섹션 번호·연관 쟁점·연관 P-ID** 주석 블록.

**Cycle 1 범위 테이블 (14개)**:

#### 2.1 클래스·이미지 (베이스 §3.1)

- `food_class`:
  - `class_id CHAR(36) PK`, `current_version_id CHAR(36)?`, `lifecycle_state ENUM('draft','active','merged','retired')`, created/updated
- `food_class_version`:
  - `version_id CHAR(36) PK`, `class_id FK`, `version_no INT`, `display_name VARCHAR(160)`, `change_type ENUM('create','rename','merge','retire','reopen')`, `parent_class_ids JSON?`, `approval_event_id FK?`, `created_at`
  - UK (class_id, version_no)
- `image_object`:
  - `image_id CHAR(36) PK`, `sha256 CHAR(64) UK`, `object_key VARCHAR(512) UK`, `source_type ENUM('feeder','directory','usda','feedback-derived')`, `mime_type VARCHAR(100)`, `byte_size BIGINT`, `capture_metadata JSON?`, `created_at`
- `image_quality`:
  - `quality_id CHAR(36) PK`, `image_id FK`, `policy_version VARCHAR(80)`, `metrics JSON`, `decision ENUM('accepted','review','isolate','rejected')`, `reason_codes JSON`, `created_at`
- `class_assignment`:
  - `assignment_id CHAR(36) PK`, `image_id FK`, `class_version_id FK`, `valid_from DATETIME`, `valid_to DATETIME?`, `label_source ENUM('operator','self_label','import','model_suggestion')`, `approval_event_id FK?`, `created_at`

#### 2.2 격리 (베이스 §3.1 + 쟁점-03 반영)

- `isolation_image`:
  - `isolation_id CHAR(36) PK`, `image_id FK`, `reason_code VARCHAR(80)`, `source_event_id CHAR(36)?`, `state ENUM('held','reviewed','approved','rejected','retired')`, `reuse_approval_id FK?`, `created_at`
- `isolation_access_control` (**쟁점-03 신규 필드 포함**):
  - `access_id CHAR(36) PK`, `isolation_id FK`, `principal_id CHAR(36)`, `purpose ENUM('inspect','label','benchmark','retrain')`, `scope_hash CHAR(64)`, `expires_at DATETIME`, `approval_event_id FK`, `created_at`
  - **신규**: `scope_hash_version INT NOT NULL DEFAULT 1`
  - **신규**: `scope_item_count INT NOT NULL`
  - **신규**: `content_manifest_hash CHAR(64) NOT NULL`
- `isolation_bulk_manifest` (**쟁점-03 신규**):
  - `manifest_id CHAR(36) PK`, `created_by CHAR(36)`, `triggered_by_training_run_id CHAR(36)?`, `triggered_by_cycle_id CHAR(36)?`, `scope_hash CHAR(64)`, `scope_hash_version INT`, `item_count INT`, `item_list_object_key VARCHAR(512)`, `state ENUM('pending_approval','approved','expired')`, `created_at`, `expires_at`
  - (FK `triggered_by_training_run_id`는 Cycle 2에서 ALTER TABLE ADD CONSTRAINT)
- `isolation_rule` (**쟁점-03 신규, Z 규칙 기반 자동 격리**):
  - `rule_id CHAR(36) PK`, `name VARCHAR(200)`, `description TEXT?`, `query_spec JSON`, `max_items_per_execution INT`, `active_from DATETIME`, `active_to DATETIME?`, `approval_mode ENUM('auto','operator_required')`, `created_by CHAR(36)`, `created_at`, `approval_event_id FK?`
- `isolation_rule_execution` (**쟁점-03 신규**):
  - `execution_id CHAR(36) PK`, `rule_id FK→isolation_rule`, `executed_at`, `resolved_manifest_id FK→isolation_bulk_manifest?`, `result_count INT`, `status ENUM('resolved','awaiting_approval','approved','rejected')`

#### 2.3 승인 원장 (베이스 §3.4 + 쟁점-02 참고-1 반영)

- `approval_event`:
  - `approval_event_id CHAR(36) PK`, `approval_type ENUM('release','class','golden','isolation','config','report','exception')`, `subject_type VARCHAR(80)`, `subject_id CHAR(36)`, `actor_id CHAR(36)`, `decision ENUM('approve','reject','revoke')`, `reason TEXT`, `evidence_refs JSON`, `created_at`
  - **(쟁점-02 참고-1)**: `evidence_refs`는 `JSON<{hash, object_key, kind}[]>` 구조로 사용

#### 2.4 파이프라인 원장 (베이스 §3.4 + 쟁점-04 반영)

- `pipeline_run_ledger`:
  - `ledger_id CHAR(36) PK`, `run_id CHAR(36)`, `entity_type ENUM(...)`, `entity_id CHAR(36)`, `from_state VARCHAR(60)?`, `to_state VARCHAR(60)`, `actor_type ENUM('user','service','system')`, `idempotency_key VARCHAR(160)?`, `approval_event_id FK?`, `created_at`
  - **(쟁점-04 반영)**:
    - `entity_type` enum에 `'auto_pretrain_cycle'` 포함
    - **신규 필드**: `event_type VARCHAR(80) NOT NULL`
    - **신규 필드**: `trigger_reason VARCHAR(80) NOT NULL`
  - UK (run_id, idempotency_key)

#### 2.5 자동 사전학습 cycle (쟁점-04 신규 테이블)

- `auto_pretrain_cycle` (**쟁점-04 신규, 10 신규 필드 + CHECK 제약**):
  - `cycle_id CHAR(36) PK`
  - `target_classes JSON<UUID[]>`
  - `quality_target DECIMAL(5,4)` (0.0~1.0)
  - `max_iterations INT`
  - `started_at DATETIME`
  - `finished_at DATETIME?`
  - **신규**: `state ENUM('active','paused','completed','failed','cancelled') NOT NULL DEFAULT 'active'`
  - **신규**: `state_version INT NOT NULL DEFAULT 0` (낙관적 잠금)
  - **신규**: `state_changed_at DATETIME NOT NULL`
  - **신규**: `state_changed_by CHAR(36)?`
  - **신규**: `active_phase ENUM('running_training','waiting_data','waiting_approval')?`
  - **신규**: `pause_reason ENUM('operator','timeout_data','timeout_approval')?`
  - **신규**: `completion_reason ENUM('quality_reached','max_iterations')?`
  - **신규**: `failure_reason ENUM('training_error','data_source_unavailable','system_error')?`
  - **신규**: `cancellation_reason ENUM('operator_aborted')?`
  - **신규**: `waiting_since DATETIME?`
  - **신규**: `waiting_for_approval_event_id CHAR(36)? FK→approval_event`
  - **신규**: `last_progress_at DATETIME NOT NULL`
  - **기존 `termination_reason` 필드 제거** (completion_reason/failure_reason/cancellation_reason로 분리)
  - **CHECK 제약**:
    ```sql
    CONSTRAINT valid_state_combo CHECK (
      (state='active'    AND active_phase IS NOT NULL AND pause_reason IS NULL AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
      OR (state='paused'    AND active_phase IS NULL AND pause_reason IS NOT NULL AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
      OR (state='completed' AND active_phase IS NULL AND pause_reason IS NULL AND completion_reason IS NOT NULL AND failure_reason IS NULL AND cancellation_reason IS NULL)
      OR (state='failed'    AND active_phase IS NULL AND pause_reason IS NULL AND completion_reason IS NULL AND failure_reason IS NOT NULL AND cancellation_reason IS NULL)
      OR (state='cancelled' AND active_phase IS NULL AND pause_reason IS NULL AND completion_reason IS NULL AND failure_reason IS NULL AND cancellation_reason IS NOT NULL)
    )
    ```

#### 2.6 Dynamic Config (베이스 §3.4 + 쟁점-04 신규 config 키 2종 포함)

- `dynamic_config_entry`:
  - `entry_id CHAR(36) PK`, `namespace VARCHAR(100)`, `key_name VARCHAR(160)`, `value_json JSON`, `type ENUM('bool','int','float','string','object','array')`, `version_id FK`, `created_at`
  - UK (namespace, key_name, version_id)
  - (SQL 예약어 회피 — `key` 대신 `key_name`)
- `dynamic_config_version`:
  - `version_id CHAR(36) PK`, `namespace VARCHAR(100)`, `version_no BIGINT`, `base_version_id FK?`, `state ENUM('draft','published','rolled_back')`, `content_hash CHAR(64)`, `created_by CHAR(36)`, `created_at`, `published_at DATETIME?`, `reason TEXT?`
  - UK (namespace, version_no)
- `config_version_propagation_sample` (쟁점-04 신규 — P2 p95 측정):
  - `sample_id CHAR(36) PK`, `version_id FK`, `consumer_type VARCHAR(80)`, `consumer_run_id CHAR(36)`, `bound_at DATETIME`, `published_at DATETIME`, `propagation_seconds INT`, `created_at`

#### 2.7 현장 피드백 감사 로그 (쟁점-02 신규 테이블)

- `field_feedback_access_audit` (**쟁점-02 신규, 11필드, append-only**):
  - `audit_id CHAR(36) PK`
  - `event_id CHAR(36)?` (FK soft, 거부·미존재 케이스)
  - `actor_id CHAR(36)?` (인증 안 됐으면 null)
  - `action ENUM('for_verification','full_view','blind_verification_submit')`
  - `access_outcome ENUM('granted','denied','error')`
  - `denial_reason ENUM('unauthenticated','forbidden_role','verification_incomplete','event_not_found','policy_blocked')?`
  - `effective_view ENUM('blinded','full','none')?`
  - `occurred_at DATETIME`
  - `request_id VARCHAR(64)?`
  - `user_agent_hash CHAR(64)?` (IP 등 고위험 식별자 저장 안 함)
  - `created_at DATETIME`
  - INDEX (event_id, occurred_at), (actor_id, occurred_at), (action, occurred_at), (occurred_at)
  - **append-only**: 어플리케이션 레벨에서 UPDATE·DELETE 금지 (서비스 코드로 집행)

### 3. 서비스 모듈 구현

#### 3.1 `config-registry` (`server/lfm-server/app/config/`)

- `models.py`: `DynamicConfigEntry`, `DynamicConfigVersion`, `ConfigPropagationSample` 데이터클래스 (pydantic)
- `repository.py`: MySQL 접근 — 네임스페이스 최신 버전 조회, 발행(원자 트랜잭션), 롤백
- `service.py`: 네임스페이스 원자 발행 — 낙관적 잠금(base_version_id 비교), content_hash 생성, 발행 시각 기록
- `propagation.py`: `config_version_propagation_sample` 쓰기 헬퍼 (consumer 바인딩 시)
- **쟁점-01 config 키 등록**: `pretrain.loop.bleed_exclusion_counter_mode` enum('separate','shared')
- **쟁점-04 config 키 등록**: `pretrain.loop.data_wait_timeout_hours: int|null`, `pretrain.loop.approval_wait_timeout_hours: int|null` (기본 null)
- **쟁점-05 config 키**: `feeder.applicability.poll_interval_seconds(3600)`, `jitter_seconds(600)`, `cache_grace_hours(24)` — Cycle 4에서 feeder 구현 때 활용 가능하도록 지금 등록
- **쟁점-06 config 키**: `golden_set.min_items_per_class(10)`, `golden_set.require_distinct_creator_approver(true)`
- `tests/test_config_registry.py`: 발행 성공·낙관적 잠금 충돌·롤백·p95 샘플 쓰기 유닛 테스트 (pytest)

#### 3.2 `approval-ledger` (`server/lfm-server/app/approval/`)

- `models.py`: `ApprovalEvent` — `evidence_refs`는 `List[{hash, object_key, kind}]` 구조 (쟁점-02 참고-1)
- `repository.py`: INSERT only. 수정·삭제 금지
- `service.py`: `create_event(approval_type, subject_type, subject_id, actor_id, decision, reason, evidence_refs)` → event_id 반환. 조회 API
- `tests/test_approval_ledger.py`: 생성·조회·수정 거부 테스트

#### 3.3 `pipeline_run_ledger` (`server/lfm-server/app/ledger/`)

- `models.py`: `LedgerEntry` — `entity_type`에 `'auto_pretrain_cycle'` 포함, `event_type`·`trigger_reason` 필드 포함 (쟁점-04 반영)
- `repository.py`: INSERT only + 조회
- `service.py`: `record_transition(run_id, entity_type, entity_id, from_state, to_state, actor_type, event_type, trigger_reason, idempotency_key, approval_event_id)` — 중복 요청 방지
- `tests/test_pipeline_ledger.py`: 전이 기록·멱등성·유효성 테스트

#### 3.4 `isolation-repository` + 규칙 엔진 (`server/lfm-server/app/isolation/`)

- `models.py`: `IsolationImage`, `IsolationAccessControl` (신규 필드 포함), `IsolationBulkManifest`, `IsolationRule`, `IsolationRuleExecution`
- `repository.py`: 각 엔티티 CRUD
- `access.py`:
  - **기본 거부 집행**: `check_access(principal, isolation_id, purpose)` — `IsolationAccessControl`에서 유효(expires_at > now, purpose match, scope_hash match) 레코드 확인
  - 승인 안 됐으면 `PermissionError` + 감사 이벤트 기록
- `scope_hash.py` (**쟁점-03 신규**):
  - `compute_scope_hash(isolation_items: List[{isolation_id, object_sha256}]) -> str`:
    - canonical JSON 배열 (isolation_id 오름차순 정렬)
    - SHA-256 소문자 16진 64자
    - 중복·빈 집합·유효하지 않은 UUID 거부
  - `compute_content_manifest_hash(...)` 유사 (content_sha256 포함)
- `bulk_approval.py` (**쟁점-03 신규**):
  - `create_bulk_approval(mode: 'hash'|'ids'|'manifest_ref', ...)` → scope_hash 재계산·대조·409 처리
  - `ids` 모드 1000 상한 체크
- `rule_engine.py` (**쟁점-03 신규, 간단 구현**):
  - `execute_rule(rule_id)` → query_spec 적용 → isolation_bulk_manifest 생성 → 승인 모드에 따라 자동 승인 또는 대기
- `tests/test_isolation.py`, `test_scope_hash.py`, `test_rule_engine.py`: 기본 거부·승인 범위·만료·해시 재현성 테스트

#### 3.5 `audit` (`server/lfm-server/app/audit/`, 쟁점-02 신규)

- `models.py`: `FieldFeedbackAccessAudit` (11필드)
- `repository.py`: INSERT only
- `service.py`:
  - `record_access(event_id, actor_id, action, access_outcome, denial_reason, effective_view, ...)` — 성공·거부·오류 모두 기록
  - 보존 정책: **3일** 지난 레코드 자동 삭제 (cron 또는 정기 작업으로)
- `tests/test_audit.py`: 거부 기록·보존 기간 테스트

#### 3.6 `cycle` (`server/lfm-server/app/cycle/`, 쟁점-04 신규)

- `models.py`: `AutoPretrainCycle` (10 신규 필드 포함)
- `repository.py`: 상태 전이 CRUD — `state_version` 낙관적 잠금 적용
- `service.py`:
  - `pause(cycle_id, actor_id, reason, expected_state_version)` → 409 if version mismatch
  - `resume(cycle_id, actor_id, expected_state_version)`
  - `abort(cycle_id, actor_id, reason, expected_state_version)`
  - `calculate_display_status(cycle)` → string ("데이터 대기 중" 등)
- `state_machine.py`: 허용 전이 검증 (§4.8 상태 전이 표 구현)
- `tests/test_cycle.py`: 전이 성공·차단·낙관적 잠금 테스트

#### 3.7 DB 공통 (`server/lfm-server/app/db/`)

- `session.py`: SQLAlchemy 또는 mysql-connector 공통 모듈
- `transactions.py`: 네임스페이스 원자 발행용 트랜잭션 매니저

#### 3.8 FastAPI 뼈대 (`server/lfm-server/app/main.py`)

- 최소 FastAPI 앱 — `/health` 엔드포인트, 서비스 DI 컨테이너 스텁
- API 라우트는 이번 사이클에서 **구현하지 않음** (Cycle 3에서 파이프라인 API 추가)

### 4. 빌드/의존성

- `pyproject.toml`: Python 3.11+, 의존성:
  - fastapi, uvicorn, pydantic (v2)
  - sqlalchemy 또는 mysql-connector-python
  - pytest, pytest-cov
  - (선택) alembic for migration tooling
- `README.md`: 개발 환경 세팅, 마이그레이션 실행법, 테스트 실행법, 각 모듈 요약

### 5. 코딩 규칙

- 타입 힌트 필수
- 각 서비스 함수 docstring — 어떤 Phase 2 §/§9 쟁점을 구현하는지 명시
- 로깅: 표준 `logging` 모듈. 민감 정보 로그 금지
- 환경변수: DB 접속·비밀값만. 품질 임계값은 **절대 환경변수로 두지 않는다** (config-registry 이관 대상)
- 각 파일 상단 주석에 관련 Phase 2 섹션 및 §9 쟁점 번호

## 범위 밖 (후속 사이클)

- **snapshot, training_run, evaluation_run, model_release, field_feedback_event, field_feedback_verification, field_feedback_tombstone**: Cycle 2
- **golden_set_version, golden_set_item, golden_set_candidate, preprocess_contract, model_meta**: Cycle 2
- **confusion_matrix_entry, bleed_candidate, device_certification_matrix, quarterly_report**: Cycle 2
- **release_meta, release_approval, label_change_impact_report**: Cycle 2~4
- Admin UI, feeder Flutter 코드: Cycle 4~5
- CI 설정·배포 설정·Docker: Phase 3 완료 후

## FK 참조가 Cycle 1에 없는 테이블로 향하는 경우

- `isolation_bulk_manifest.triggered_by_training_run_id` → training_run (Cycle 2)
- `isolation_image.source_event_id` → field_feedback_event (Cycle 2)
- 등

처리 방법: **Cycle 1에서는 FK 제약 없이 컬럼만 생성**. Cycle 2에서 `ALTER TABLE ADD CONSTRAINT`로 참조 추가.

## 커밋 전략

작업을 **다음 순서로 여러 커밋**으로 나눠서:

1. `feat(scaffold): v4 project directory structure` — 디렉토리 + README + pyproject.toml
2. `feat(db): initial v4 schema migration V001 (14 tables)` — SQL 파일
3. `feat(config-registry): namespace atomic config publisher + propagation` — config/*
4. `feat(approval-ledger): append-only approval event store with evidence_refs` — approval/*
5. `feat(pipeline-ledger): state transition record service with event_type/trigger_reason` — ledger/*
6. `feat(isolation): default-deny access + scope_hash + bulk approval + rule engine` — isolation/*
7. `feat(audit): field feedback access audit with 3-day retention` — audit/*
8. `feat(cycle): auto_pretrain_cycle state machine with optimistic locking` — cycle/*
9. `feat(db-common): session + transactions utilities` — db/*
10. `feat(api): FastAPI skeleton with health endpoint` — main.py
11. `test: unit tests for all Cycle 1 services` — tests/*

모든 커밋 메시지 끝에:
```
Co-Authored-By: Codex (gpt-6-luna) <noreply@openai.com>
```

**푸시 하지 말 것**. 완료 보고만 하고 종료. Claude 검토 후 사용자 승인 시 수동 푸시.

## 산출 보고

작업 완료 후 다음 경로에 리포트 저장:
`docs/agents/phase3-리팩토링/cycle-01/01_변경요약_codex.md`

리포트 포함 항목:
1. 구현 범위 체크리스트 (위 섹션별 완료 여부)
2. 생성된 파일 목록 (경로·크기 요약)
3. 테이블 14개 요약 (PK·주요 FK·연관 쟁점)
4. 핵심 설계 결정 (UUID CHAR(36) 선택, CHECK 제약 적용, idempotency 패턴 등)
5. 범위 밖 Cycle 2 이관 항목 (FK 추가·테이블·서비스)
6. 알려진 TODO
7. 완료 판단 기준 C1~C9 자체 평가 (특히 C3 Dynamic Config, C5 격리 저장소, C8 코드 품질)

## 종료 조건

- 위 1~5 항목 모두 구현 (스캐폴드·테이블 14개·서비스·테스트)
- 각 커밋이 독립적으로 의미 있음
- 리포트 저장 성공
- 푸시는 하지 않음
