# Codex 지시서 — Phase 3 Cycle 3 리팩토링 (운영 통합 레이어)

**AGENTS.md §5 홀수 사이클**: Codex 리팩토링 담당, Claude 검토. 이번 실행은 `--sandbox workspace-write`.

## 사전 상태

- 브랜치: `refactor/cycle-03` (main에서 분기, Cycle 2까지 모두 포함)
- 기존: **50 tests passed** — 14개 서비스 모듈 + 37 테이블 스키마 정의

## 작업 범위 (Cycle 2 Codex 보고서 §6 "Cycle 3 이후 이관" 실행)

이번 Cycle은 Cycle 1·2의 **골격 위에 운영 통합 레이어**를 입히는 작업:
1. **REST API 레이어** — FastAPI 라우트
2. **Storage adapter** — 로컬 파일시스템 기반
3. **파이프라인 state machine** — Loading/Processing/Snapshot/Train 오케스트레이션
4. **MySQL 통합 검증** — V001~V003 SQL 파싱·구조 검증
5. **config bootstrap** — defaults 상수 → 실제 publish 스크립트
6. **Golden isolated bootstrap** — 간단 워크플로

## 참조 문서

- `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` (§2 API 명세)
- `docs/agents/phase2-아키텍처/cycle-02/03_cycle2보강_claude.md` (쟁점 반영)
- `docs/agents/phase3-리팩토링/cycle-02/01_변경요약_codex.md` (Cycle 3 이관 사항)
- `docs/agents/phase3-리팩토링/cycle-02/05_완료판단.md` (Cycle 2 범위 제안)
- 기존 코드: `server/lfm-server/app/*/` (14 모듈)

## 작업 (순서)

### A. Storage adapter (`server/lfm-server/app/storage/`)

**가장 먼저 수행** — 다른 모듈이 의존.

```
app/storage/
├── __init__.py
├── adapter.py        # StorageAdapter 추상 base + LocalFileSystemAdapter
├── exif.py           # EXIF 제거 (쟁점-02)
├── object_key.py     # 경로 규약 (objects/images/{sha256-prefix}/{sha256} 등)
└── tests/            # (server/lfm-server/tests에 test_storage.py)
```

**주요 함수**:
- `StorageAdapter.put(object_key, bytes) -> {sha256, byte_size}`
- `StorageAdapter.get(object_key) -> bytes`
- `StorageAdapter.delete(object_key) -> bool`
- `StorageAdapter.exists(object_key) -> bool`
- `LocalFileSystemAdapter(root_dir)`: OBJECT_ROOT 아래에 저장
- `exif.strip_exif(image_bytes, mime_type) -> clean_bytes`:
  - JPEG/PNG EXIF 완전 제거
  - Pillow 사용 (없으면 **ImportError**를 명시적으로 발생시키고 pyproject에 추가 안내)
- `object_key.image(sha256) -> str`, `object_key.golden(release_id, event_id) -> str`, 등 경로 생성 헬퍼

**테스트**: put/get/delete, EXIF 제거 전후 바이트 크기 변화 확인 (최소)

### B. 파이프라인 state machine (`server/lfm-server/app/pipeline/`)

```
app/pipeline/
├── __init__.py
├── orchestrator.py    # PipelineOrchestrator — Loading → Processing → Snapshot → Train 전이
├── loading.py         # LoadingService
├── processing.py      # ProcessingService (image_quality 판정 집계)
├── state_sync.py      # pipeline_run_ledger 자동 기록
└── tests/
```

**핵심 흐름** (베이스 §2):

1. **Loading**: `ingest_image(upload_item)` → `image_object` 생성 + ledger 기록(`to_state='received'`)
2. **Processing**: `evaluate_quality(image_id, policy_version)` → `image_quality` + 격리 후보 분류 + ledger
3. **Snapshot 트리거**: `trigger_snapshot(snapshot_request)` → 기존 `snapshot.service.create_snapshot` 호출
4. **Train 트리거**: `trigger_training(snapshot_id, config_version_id)` → 기존 `training.service.create_run` 호출
5. 단계마다 `pipeline_run_ledger` 자동 기록 (`entity_type`, `event_type`, `trigger_reason`)

**테스트**: Loading → Processing 이벤트 추적 + ledger 기록 확인

### C. FastAPI 라우트 (`server/lfm-server/app/api/`)

```
app/api/
├── __init__.py
├── routes/
│   ├── __init__.py
│   ├── health.py
│   ├── applicability.py      # 쟁점-05
│   ├── field_feedback.py     # 쟁점-02 (for-verification, full-view, blind-verifications)
│   ├── isolation.py          # 쟁점-03 (bulk-approvals)
│   ├── cycle.py              # 쟁점-04 (pause/resume/abort)
│   ├── golden.py             # 쟁점-06 (candidates/versions/bootstrap)
│   ├── training.py           # 학습 트리거
│   ├── release.py            # 릴리스 빌드·승인·활성화
│   └── impact.py             # 쟁점-07 (merge-impact, impact-reports)
├── middleware/
│   ├── __init__.py
│   ├── auth.py              # 간단한 Bearer token 검증 (실제 OAuth는 Phase 3+ 또는 Cycle 5)
│   └── capability.py        # capability-based 권한 체크 (Cycle 2 defaults 재사용)
└── schemas/                 # pydantic 요청·응답 스키마
    └── (경로별 스키마 분리)
```

**핵심 엔드포인트**:

| 경로 | 쟁점 | 메모 |
|---|---|---|
| `GET /health` | — | 기존 |
| `GET /api/v1/releases/{release_id}/applicability` | 쟁점-05 | minimal DTO, ETag/304, jitter |
| `GET /admin-api/field-feedback/{event_id}/for-verification` | 쟁점-02 | allowlist DTO, audit 자동 기록 |
| `GET /admin-api/field-feedback/{event_id}/full-view` | 쟁점-02 | quality_owner 전용 |
| `POST /admin-api/field-feedback/{event_id}/blind-verifications` | 쟁점-02 | — |
| `POST /admin-api/isolation/bulk-approvals` | 쟁점-03 | hash/ids/manifest_ref 3모드 |
| `POST /admin-api/cycles/{id}/pause` | 쟁점-04 | state_version 낙관적 잠금 |
| `POST /admin-api/cycles/{id}/resume` | 쟁점-04 | — |
| `POST /admin-api/cycles/{id}/abort` | 쟁점-04 | — |
| `POST /admin-api/golden-sets/candidates` | 쟁점-06 | — |
| `POST /admin-api/golden-sets/versions` | 쟁점-06 | 창작자≠승인자 체크 |
| `POST /admin-api/golden-sets/bootstrap-from-hold-out-split` | 쟁점-06 | isolated 증명 체크 |
| `POST /admin-api/training-runs` | 쟁점-01·07 | trigger_reason 기반 |
| `POST /admin-api/releases/build` | — | — |
| `POST /admin-api/releases/{id}/approvals` | 쟁점-05 | exception_scope 허용 |
| `POST /admin-api/releases/{id}/activate` | — | — |
| `GET /admin-api/classes/{id}/merge-impact` | 쟁점-07 | — |
| `GET /admin-api/impact-reports?resolved_state=...` | 쟁점-07 | — |
| `PATCH /admin-api/impact-reports/{id}/assign` | 쟁점-07 | — |
| `PATCH /admin-api/impact-reports/{id}/state` | 쟁점-07 | — |

**인증**: 간단한 Bearer token 미들웨어. 실제 사용자 테이블은 Cycle 5. 테스트용 principal_id 추출만.

**ETag 지원**: `/applicability`는 policy_version 기반 ETag, If-None-Match → 304.

**rate limiting·CORS**: 설계 포함, 실구현은 Cycle 5 명시.

**테스트**: `httpx.AsyncClient` + `TestClient`로 각 라우트 **1~2개** 유닛 (성공·금지 필드 확인·권한 거부 등).

### D. MySQL 통합 검증 (`server/lfm-server/db/scripts/`)

Docker MySQL 구축은 과함. **대안**: Python sqlparse로 V001·V002·V003 파싱·검증.

```
db/scripts/
├── __init__.py
├── validate_migration.py    # sqlparse 또는 정규식 기반 구조 검증
└── test_migration.py        # (server/lfm-server/tests에)
```

**검증 항목**:
- 각 SQL 파일이 파싱 가능 (문법)
- CREATE TABLE에 PK 선언 존재
- FOREIGN KEY 참조 대상이 선행 테이블에 존재 (V001 → V002 → V003 순)
- CHECK 제약 포함 테이블은 명시 (auto_pretrain_cycle)
- 모든 ENUM 값이 선언됨

**Docker MySQL 실행은 Phase 3 후속**. 지금은 **SQL 파싱 레벨**로만.

### E. config bootstrap (`server/lfm-server/scripts/`)

```
scripts/
├── __init__.py
└── bootstrap_config.py    # defaults.py 상수 → config_registry publish
```

- `CYCLE1_DEFAULT_KEYS`, `CYCLE2_DEFAULT_KEYS`, `CYCLE2_DOMAIN_KEYS` 모두 순회
- 각 namespace별 네임스페이스 원자 발행
- 이미 publish 됐으면 **skip** (idempotency)

**테스트**: bootstrap 1회·2회 실행 모두 멱등성 유지

### F. Golden isolated bootstrap 워크플로 (`server/lfm-server/app/golden/bootstrap.py`)

Cycle 2에서 미구현된 워크플로:

- `prepare_isolated_split(class_version_ids, holdout_ratio=0.1, seed=42) -> snapshot_id`:
  - 학습·튜닝 사용 전에 **별도로 split**된 snapshot 생성
  - 해당 snapshot의 `state='frozen', development_exposure_status='isolated'`
- 기존 `golden.service.bootstrap_from_hold_out_split(snapshot_id)`가 이 snapshot만 수용
- 운영자 승인 → `golden_set_version{creation_mode='bootstrap_from_hold_out_split'}` 발행

**테스트**: isolated split 생성·거부 조건 확인

### G. 테스트 통합

- 기존 50 테스트 유지
- 신규 추가: storage ~5, pipeline ~5, api ~15, migration validation ~3, config bootstrap ~2, golden bootstrap ~3
- **목표: 83+ passing**

## 범위 밖 (후속)

- Admin UI (Vite+React 재구성): Cycle 5
- feeder Flutter 코드: Cycle 4
- 실제 OAuth·사용자 테이블·세션: Cycle 5
- Docker Compose MySQL·Redis: 별도 DevOps 작업
- Alembic 마이그레이션 runner 통합: 선택

## 작성 규칙

- **한국어 주석·docstring**
- 기존 코드 스타일 유지
- 모든 신규 함수에 Phase 2 §/§9 쟁점 번호 주석
- 민감 정보 로그 금지
- 환경변수: DB 접속·OBJECT_ROOT·BEARER_TOKEN만

## 커밋 전략

여러 커밋으로 분리:

1. `feat(storage): local filesystem adapter + EXIF strip`
2. `feat(pipeline): Loading/Processing/Snapshot/Train orchestration`
3. `feat(api): FastAPI routes for 쟁점-01·02·03·04·05·06·07`
4. `feat(db): migration validation script (sqlparse-based)`
5. `feat(scripts): config bootstrap with idempotency`
6. `feat(golden): isolated bootstrap workflow`
7. `test: Cycle 3 integration tests (~33 new)`

Co-Authored-By: Codex (gpt-6-luna) <noreply@openai.com>

**푸시 하지 말 것**. Claude 검토 후 사용자 승인 시 수동 병합.

## 범위가 너무 크면

Cycle 2에서처럼 **섹션별 쪼개서 보고**. 완성된 단위까지만 커밋하고 나머지는 "후속 지시 대기" 보고. 완성 못 한 내용을 완성된 것처럼 보고 **절대 금지**.

**권장 우선순위** (범위 축소 필요 시):
1. A Storage + B Pipeline + E Config bootstrap (운영 인프라)
2. C FastAPI routes (API 레이어)
3. D MySQL validation + F Golden bootstrap (품질 검증)

A-B-E가 가장 중요. C가 다음. D·F는 부가적.

## 산출 보고

완료 후: `docs/agents/phase3-리팩토링/cycle-03/01_변경요약_codex.md`

리포트 포함:
1. 섹션별 완성 상태 (A~G)
2. 신규 파일 목록 + 총 라인
3. 테스트 결과 (목표 83+ passing)
4. 쟁점 반영 체크 (쟁점-01~07)
5. 후속 이관 (Cycle 4·5)
6. C1~C9 자체 평가 (특히 C3·C6·C7)

## 종료 조건

- A~G 중 **최소 A·B·C·E** 완성 (D·F는 선택적)
- 기존 50 테스트 유지 + 신규 ~25 이상 통과 (목표 75+)
- 리포트 저장
- 푸시 없음
