# Phase 3 Cycle 3 변경 요약 (Codex)

작성: Codex / 2026-11-29  
브랜치: `refactor/cycle-03`  
기준: Phase 2 Cycle 1 §2~§3, Cycle 2 보강 쟁점-01~07, Phase 3 Cycle 2 §6 이관

## 1. 완료 범위

| 섹션 | 상태 | 구현 및 제한 |
|---|---|---|
| A Storage adapter | 완료 | 로컬 파일 저장/조회/삭제/존재 확인, 키 경로 traversal 차단, 콘텐츠 해시·크기 반환, JPEG/PNG 메타데이터 재인코딩 제거, Pillow 의존성 추가. 현장 피드백 이미지 바이트 처리에서 adapter를 요구하고 정화본 저장하도록 연결했다. |
| B Pipeline | 부분 완료 | `LoadingService`가 객체 저장·`image_object`·received ledger 기록, `ProcessingService`가 명시된 품질 판정과 격리 후보 반환, orchestrator가 기존 snapshot/training 서비스를 호출한다. 이미지 품질 자체를 측정하는 분류기, 배치 루프, 서비스 트랜잭션 수명 관리는 미포함이다. |
| C FastAPI | 부분 완료 | health, applicability(ETag/304), field feedback 3개, isolation bulk approvals, cycle 제어 3개, Golden 후보/버전/bootstrap 경로, training, release 3개, impact 4개를 등록했다. 서비스 연결형 bearer principal 검사와 기본 거부 capability resolver를 추가했다. bootstrap endpoint는 기존 `NotImplementedError`를 501로 전달한다. rate limiting/CORS는 미구현이다. |
| D Migration validation | 제한 완료 | V001~V003 대상으로 CREATE TABLE/PK/FK 순서/ENUM 구조를 정규식으로 점검하는 도구를 추가했다. 실제 MySQL parser/서버 문법 및 FK 실행 검증은 하지 않았다. CHECK 제약 포함 테이블은 현재 마이그레이션에 선언이 없어 검증 대상 예시를 확보하지 못했다. |
| E Config bootstrap | 부분 완료 | 등록된 Cycle 2 기본키를 namespace 단위로 최초 발행하고 기존 공개 namespace를 skip하는 스크립트와 idempotency 테스트를 추가했다. 저장소에 `CYCLE1_DEFAULT_KEYS` 정의가 없어 빈 목록으로 명시했다. namespace 원자성은 호출 측 DB 트랜잭션/commit 경계에 의존한다. |
| F Golden isolated bootstrap | 미완료 | 기존 서비스가 `NotImplementedError`로 명시한 경로를 유지했다. 현재 `dataset_snapshot` 스키마에 `development_exposure_status`가 없어 isolated 증명을 영속화하고 검증하려면 승인된 스키마 변경이 선행되어야 한다. API는 이 상태를 501로 표현한다. |
| G 테스트 통합 | 완료(75개) | 기존 테스트 50개 유지, 신규 25개 추가. 로컬 MySQL/실제 외부 storage 통합은 검증하지 않았다. |

## 2. 신규 파일 및 테스트

신규 구현 소스는 **27개 파일 / 391줄**이다. 여기에 테스트 5개 파일과 본 보고서가 추가됐고, 기존 파일 4개를 수정했다.

- Storage: `app/storage/{__init__,adapter,exif,object_key}.py`
- Pipeline: `app/pipeline/{__init__,loading,orchestrator,processing,state_sync}.py`
- API: middleware 2개, route 모듈 10개
- 기타: `db/scripts/{__init__,validate_migration}.py`, `scripts/{__init__,bootstrap_config}.py`
- 테스트: `test_storage.py`, `test_pipeline.py`, `test_api.py`, `test_migration_validation.py`, `test_config_bootstrap.py`

검증 결과 (`server/lfm-server`):

- `python -m pytest -q`: **75 passed** (Cycle 2 기준 50 + 신규 25)
- `python -m compileall -q app scripts db/scripts`: 통과
- `python db/scripts/validate_migration.py`: `V001~V003 structure OK`
- FastAPI TestClient에서 Starlette의 `httpx` 사용 deprecation 경고 1건. 테스트 실패는 없다.

## 3. 쟁점 반영 체크

- 쟁점-01: training trigger endpoint를 기존 `create_run`에 연결. 평가/릴리스 전체 자동화는 미포함.
- 쟁점-02: JPEG/PNG 메타데이터 제거 후 저장 어댑터 연계, 피드백 allowlist/full-view/blind verification 경로 등록.
- 쟁점-03: 기존 bulk approval 서비스의 hash/ids/manifest_ref 모드를 API에 연결.
- 쟁점-04: pause/resume/abort 및 state_version 전달 endpoint 추가.
- 쟁점-05: applicability minimal DTO와 policy ETag/304 추가. jitter 값은 기존 서비스 반환값을 사용.
- 쟁점-06: 후보/버전 API 추가. isolated hold-out bootstrap은 서비스 미구현을 숨기지 않고 501 반환.
- 쟁점-07: impact report 조회/할당/상태 변경 및 class merge-impact 조회 API 추가. 클래스 식별자 조회 SQL은 현재 schema 필드 기준이며 대규모 쿼리 성능은 미측정.

## 4. 후속 이관

1. Cycle 4/후속: feeder Flutter 연동과 실제 API 소비자 계약 검증.
2. Cycle 5: 사용자 테이블·OAuth/session, 정식 capability 저장소, rate limiting/CORS, Admin UI.
3. 후속 DB 작업: MySQL 8 통합 migration 실행 및 transactional/foreign-key 검증. 이번 도구는 구조 점검기다.
4. Golden bootstrap: 별도 hold-out snapshot의 개발 노출 증명 필드/감사와 스키마 migration 승인 후 구현.
5. Config: Cycle 1 defaults의 정본을 이관하고 실제 bootstrap transaction 관리/운영 호출 경로 확정.
6. Pipeline: quality metric 산출기, 격리 레코드 생성, batch/retry·실패 복구와 commit 경계를 붙인다.

## 5. C1~C9 자체 평가

| 기준 | 평가 | 근거 |
|---|---|---|
| C1 클래스별 TFLite 정확도 | 미충족 | TFLite 모델/Golden 데이터가 연결되지 않았다. |
| C2 양자화 하락 ≤3% | 미충족 | 변환 및 Golden 비교 실행 없음. |
| C3 Dynamic Config | 부분 | Cycle 2 namespace 기본값 bootstrap과 반복 skip 테스트. Cycle 1 keys 부재, 런타임 consumer 재배포 없는 반영은 검증되지 않았다. |
| C4 Bleed 자동 탐지/제외 | 미충족/기존 골격 | Cycle 2 detector 서비스의 실제 release 자동 제외 검증 없음. |
| C5 Isolation Storage | 부분 | 공통 local object adapter 및 EXIF 정화 저장 연결. DB isolation 흐름의 저장/회귀 재사용 end-to-end는 미검증. |
| C6 간섭 시각화/API | 부분 | impact 조회/관리 API를 제공하지만 시각화 UI와 간섭 matrix 전용 집계 화면은 없다. |
| C7 파이프라인 일치성 | 부분 | Loading/Processing/Snapshot/Train 호출 및 ledger 일부 구현. 실제 품질 산출과 release 단계까지의 전체 단계 검증 없음. |
| C8 코드/품질 | 부분 | 75 테스트·compile·migration 구조검사 통과. MySQL 실제 실행, Golden workflow, 필수 미해결 제안 0건은 검증되지 않았다. |
| C9 사용자 최종 승인 | 대기 | Claude 검토 및 사용자 승인 전이다. |

## 6. 커밋

커밋은 만들지 못했다. 실행 환경에서 `.git/index` 쓰기가 거부되어 `git add`/`git commit`이 실패했다. 변경은 현재 작업 트리에 남아 있으며 원격 push도 하지 않았다.
