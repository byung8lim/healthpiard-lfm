# Phase 3 Cycle 5 변경 요약 (Codex)

## 작업 상태

- 브랜치: `refactor/cycle-05`
- 문제 연계: P2(운영자 권한), P6(운영자 세션 관리), P7(운영 콘솔 조회), P8(운영 배포 기반)
- 변경 파일: 신규 43개, 수정 5개, 삭제 1개 (작업 트리 기준, 본 보고서 포함 여부에 따라 변동 가능)

## 섹션별 상태

| 섹션 | 상태 | 내용 |
|---|---|---|
| A. V005 | 완료 | operator, operator_role, operator_role_assignment, user_session 테이블 및 인덱스/FK 추가. V001~V004는 변경하지 않음. |
| B. Auth·Session | 뼈대 완료 | SHA-256 digest 저장, opaque bearer 발급/검증/취소/만료 정리와 역할 scope 검사 구현. `install_auth_services`로 API 앱 서비스 컨테이너에 연결 가능. 실제 DB 연결 및 OAuth provider 교환은 운영 bootstrap 설정이 필요. |
| C. 역할 seed | 부분 완료 | 쟁점-02·06의 feedback_verifier, quality_owner, golden_set_curator 및 admin 권한 정의와 멱등 insert 구현. MySQL 통합 테스트 미실행. |
| D. Rate limit·CORS | 뼈대 완료 | 분당 60 기본 제한(환경변수 설정 가능), in-memory 제한과 origin 기반 CORS. 서버 프로세스별 카운터로 다중 worker 공유는 지원하지 않음. |
| E. Admin UI | 스캐폴드 완료 | React + TypeScript + Vite, 5개 주요 페이지, API 모듈, sessionStorage bearer 자동 주입. 필드 피드백 페이지는 allowlist 조회 API만 호출하며 full_view를 조회하지 않음. CRUD/API 경로 중 일부는 현재 서버에 아직 없으므로 후속 연동 필요. |
| F. Docker·운영 bootstrap | 뼈대 완료 | MySQL 8.4, API, Vite compose 구성, config/roles/operator bootstrap. 로컬 Docker 실행 및 초기화는 검증하지 않음. |

## 검증

- Python: `pytest -q` → **96 passed**, 1개 Starlette/httpx deprecation warning.
- 마이그레이션: `python -m db.scripts.validate_migration` → `V001~V005 structure OK`.
- UI Vitest, TypeScript build, MySQL/Docker 통합 검증은 실행하지 않음. 현재 Python 신규 테스트 6개 수준으로 목표 110+에는 미달.
- 신규 경로 파일 수는 제출 시 `git status` 기준으로 재집계 필요.

## 쟁점-02·06 역할 체계

기본 역할 이름과 capability 문자열을 명세대로 등록했다. field feedback verification과 full view는 역할 권한 목록에서 분리했고 Golden Set 후보/버전 capability를 golden_set_curator에 배정했다. 단, 기존 라우트 전반에서 개별 capability를 강제하도록 연결하는 작업은 이번 구현에 포함되지 않아 권한 집행 완결로 보기는 어렵다.

## Phase 3 완료 기준 C1~C9

| 기준 | 상태 | 근거 |
|---|---|---|
| C1 | 미검증 | TFLite Golden Set 운영 검증은 Phase 4 필요 |
| C2 | 미검증 | FP32/TFLite 비교 실행 없음 |
| C3 | 미충족/미검증 | 기존 config bootstrap은 유지했으나 런타임 반영 경로 통합 검증 없음 |
| C4 | 선행 구현 있음, 미검증 | Cycle 3/4 엔진 보유, 이번 변경 검증 안 함 |
| C5 | 선행 구현 있음, 미검증 | 격리 파이프라인 통합 회귀 실행 안 함 |
| C6 | 미충족 | Admin UI는 스캐폴드이며 문제 이미지 매핑 UI 미연동 |
| C7 | 부분 | Cycle 5 구성요소 뼈대 추가, Phase 2 전 구간 대조 미실시 |
| C8 | 미충족 | 96/목표 110+, 전체 기준·출처 감사 미완료 |
| C9 | 대기 | 사용자 최종 승인 전 |

따라서 본 사이클 변경은 제출했지만 **Phase 3 전체 완료 기준은 충족하지 못했다**. Phase 4 진입 전 role API 강제, DB 통합 및 UI 빌드/라우트 연동 검증이 필요하다.

## 신규 파일 수 및 후속

신규 UI 파일 23개. 이번 변경은 OAuth provider 통합, Redis rate limit, 실제 관리자 CRUD/API 신규 개발은 범위 밖으로 두었다. 다음 작업은 Phase 4 품질 검증에서 MySQL 기반 migration/bootstrap 멱등성, capability 강제, UI build/Vitest, C1~C8 기준을 실행하고 미충족 항목을 보완하는 것이다.
