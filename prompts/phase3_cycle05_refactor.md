# Codex 지시서 — Phase 3 Cycle 5 리팩토링 (마지막 — Admin UI·OAuth·운영자 엔티티)

**AGENTS.md §5 홀수 사이클**: Codex 리팩토링 담당. `--sandbox workspace-write`. **이 사이클 완료 시 Phase 3 전체 완료**.

## 사전 상태

- 브랜치: `refactor/cycle-05` (main 최신, Cycle 4까지 포함)
- 기존: **90 tests passing**, 38 테이블, 19 서비스 모듈, 17 REST 엔드포인트, feeder Flutter 스캐폴드

## 범위 (6 섹션)

1. **V005 ALTER**: 운영자 엔티티 테이블 3개 신설 (operator·operator_role·operator_role_assignment·user_session)
2. **OAuth·세션**: Bearer token 발급·검증·revoke, 세션 테이블
3. **역할 체계 완성**: 쟁점-02·06의 feedback_verifier·quality_owner·golden_set_curator 역할 등록
4. **Admin UI (Vite + React)**: `server/admin-server/frontend/` 재구성. 핵심 뷰 5개 스캐폴드 (MutationObserver 폐기)
5. **rate limiting·CORS**: FastAPI 미들웨어 확장
6. **MySQL Docker + 운영 bootstrap**: docker-compose + 초기 사용자·역할·config publish 스크립트

## 참조

- `docs/agents/phase2-아키텍처/cycle-02/03_cycle2보강_claude.md` (쟁점-02·06 역할 체계)
- `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` (§1 admin-api·admin-web 책임)
- 기존 Python 코드: `server/lfm-server/app/*/`
- v3 참조: `reference/healthpiard-lfm.v3/server/admin-server/` (**MutationObserver 자산은 전량 폐기**, 패턴만 참조)

## 작업 (순서)

### A. V005 마이그레이션 (`server/lfm-server/db/migration/V005__operators_and_sessions.sql`)

```sql
-- V005: 운영자 엔티티 + 역할 + 세션 (쟁점-02·06 역할 체계)

CREATE TABLE operator (
  operator_id CHAR(36) PRIMARY KEY,
  external_id VARCHAR(160) NOT NULL UNIQUE,   -- OAuth provider sub
  display_name VARCHAR(160) NOT NULL,
  email VARCHAR(255),
  state ENUM('active','suspended','retired') NOT NULL DEFAULT 'active',
  created_at DATETIME NOT NULL,
  updated_at DATETIME NOT NULL
);

CREATE TABLE operator_role (
  role_id CHAR(36) PRIMARY KEY,
  role_name VARCHAR(80) NOT NULL UNIQUE,
  permissions JSON NOT NULL,              -- capability 문자열 배열
  description TEXT,
  created_at DATETIME NOT NULL,
  created_by CHAR(36)
);

CREATE TABLE operator_role_assignment (
  assignment_id CHAR(36) PRIMARY KEY,
  operator_id CHAR(36) NOT NULL,
  role_id CHAR(36) NOT NULL,
  scope JSON,                             -- 선택적 scope 제한 (예: release_id, class_version_ids)
  granted_by CHAR(36) NOT NULL,
  granted_at DATETIME NOT NULL,
  expires_at DATETIME,
  revoked_at DATETIME,
  FOREIGN KEY (operator_id) REFERENCES operator(operator_id),
  FOREIGN KEY (role_id) REFERENCES operator_role(role_id),
  INDEX (operator_id, revoked_at),
  INDEX (role_id, revoked_at)
);

CREATE TABLE user_session (
  session_id CHAR(36) PRIMARY KEY,
  operator_id CHAR(36) NOT NULL,
  token_hash CHAR(64) NOT NULL UNIQUE,    -- Bearer token의 SHA-256 저장 (raw 금지)
  issued_at DATETIME NOT NULL,
  expires_at DATETIME NOT NULL,
  revoked_at DATETIME,
  last_seen_at DATETIME,
  user_agent_hash CHAR(64),
  FOREIGN KEY (operator_id) REFERENCES operator(operator_id),
  INDEX (operator_id, revoked_at),
  INDEX (token_hash),
  INDEX (expires_at)                      -- 만료 purge용
);
```

**중요**: V001~V004 수정 금지.

### B. Auth·Session 모듈 (`server/lfm-server/app/auth/`)

```
app/auth/
├── __init__.py
├── models.py           # Operator, OperatorRole, OperatorRoleAssignment, UserSession
├── repository.py       # CRUD
├── session_service.py  # issue_token / verify_token / revoke / purge_expired
├── role_service.py     # assign_role / revoke_role / list_capabilities(operator_id)
└── capability_resolver.py  # Cycle 3 미들웨어와 통합
```

**주요 기능**:
- `issue_token(operator_id, ttl_hours=24) -> raw_token` (SHA-256을 DB에 저장)
- `verify_token(raw_token) -> operator_id or None` (expired·revoked 체크)
- `has_capability(operator_id, capability: str, scope: dict=None) -> bool`
  - active role_assignment들의 permissions 합집합에서 체크
  - scope 제한 적용
- `list_capabilities(operator_id) -> set[str]`

**Cycle 3 `app/api/middleware/auth.py` + `capability.py` 수정**:
- 더미 bearer 체크 제거 → `session_service.verify_token`
- capability 체크는 `role_service.has_capability`

**테스트** (`tests/test_auth.py` 신규):
- 토큰 발급·검증·만료·취소
- 역할 할당·capability 체크·scope 제한

### C. 역할 Seed (`server/lfm-server/scripts/bootstrap_roles.py`)

쟁점-02·06의 역할을 기본 seed:

```python
SEED_ROLES = [
    {
        "role_name": "feedback_verifier",
        "permissions": [
            "field_feedback.for_verification",
            "field_feedback.blind_verification_submit",
        ],
        "description": "현장 피드백 맹검 검증자 (쟁점-02)",
    },
    {
        "role_name": "quality_owner",
        "permissions": [
            "field_feedback.for_verification",
            "field_feedback.full_view",
            "field_feedback.blind_verification_submit",
            "quarterly_report.accept",
        ],
        "description": "품질 책임자 (쟁점-02 §9.2)",
    },
    {
        "role_name": "golden_set_curator",
        "permissions": [
            "golden.candidate.create",
            "golden.candidate.review",
            "golden.version.approve",
            "golden.version.retire",
        ],
        "description": "Golden Set 큐레이터 (쟁점-06 §9.6)",
    },
    {
        "role_name": "admin",
        "permissions": ["*"],   # 모든 capability
        "description": "플랫폼 관리자",
    },
]
```

멱등 publish (`bootstrap_config.py` 패턴 재사용).

**테스트**: seed 1회·2회 실행 동일 결과

### D. rate limiting·CORS (`server/lfm-server/app/api/middleware/`)

- `rate_limit.py`: 토큰 기반 레이트 제한 (in-memory 간단 구현, Redis는 Cycle 6+ 운영 영역)
  - 기본: 분당 60 요청 (config: `api.rate_limit.per_minute`)
  - 초과 시 429 응답
- `cors.py`: CORS 설정 (허용 origin config로 관리, 기본 `*` 개발용·운영은 제한)

**테스트**: 61번째 요청 429, CORS preflight 200

### E. Admin UI (`server/admin-server/frontend/`)

**Vite + React + TypeScript**로 재구성. v3의 `main.jsx`·`*-enhancement.js` **참조 금지**.

```
server/admin-server/frontend/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── index.html
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api/
│   │   ├── client.ts          # axios/fetch wrapper + Bearer 자동 주입
│   │   ├── applicability.ts
│   │   ├── field_feedback.ts
│   │   ├── isolation.ts
│   │   ├── cycle.ts
│   │   ├── golden.ts
│   │   ├── training.ts
│   │   ├── release.ts
│   │   └── impact.ts
│   ├── pages/
│   │   ├── Dashboard.tsx      # 영향 보고서 미해결 수·활성 cycle·분기 리포트 요약
│   │   ├── FieldFeedback.tsx  # 쟁점-02 맹검 검증 뷰 (for-verification 모드)
│   │   ├── Isolation.tsx      # 쟁점-03 격리 일괄 승인
│   │   ├── GoldenSet.tsx      # 쟁점-06 후보·버전 관리
│   │   └── Release.tsx        # 릴리스 빌드·승인·활성화
│   ├── components/
│   │   ├── Layout.tsx         # 사이드바 네비
│   │   ├── LoginPage.tsx      # OAuth 리다이렉트 / 토큰 입력
│   │   └── common/            # Button, Table, Modal 등 공통
│   ├── store/
│   │   └── session.ts         # 세션·토큰 보관 (localStorage 또는 sessionStorage)
│   └── types/
│       └── api.ts             # 응답 타입
└── README.md
```

**핵심 요구**:
- **MutationObserver·DOM 패치 사용 금지** (v3 자산 전량 폐기 전제)
- React 함수형 컴포넌트 + hooks (useState·useEffect·useContext)
- 상태 관리: 작은 규모니 Context API만 (Redux·Zustand 불필요)
- API 클라이언트가 Bearer 자동 주입 (session.ts에서 가져옴)
- **5개 핵심 페이지** 스캐폴드 (실 CRUD는 API 호출만, 데이터 가공·시각화는 간단히)

**FieldFeedback 페이지 (쟁점-02 §9.2 핵심)**:
- for-verification 모드: 이미지 + batch_id만 표시 (allowlist 응답 그대로)
- 운영자가 "정답 선택 → 제출" (POST /blind-verifications)
- **full_view 접근 시도 안 함** (quality_owner 역할만 분리 페이지에서)

**테스트** (Vitest 또는 최소 smoke test):
- 각 페이지 렌더링
- API 클라이언트 Bearer 주입

### F. MySQL Docker + 운영 bootstrap

```
docker/
├── docker-compose.yml       # MySQL 8.4 + lfm-server + admin-frontend
├── mysql-init/
│   └── init.sql            # V001~V005 적용 (스크립트 또는 볼륨 마운트)
└── README.md

server/lfm-server/scripts/
├── bootstrap_operators.py   # 초기 admin 계정 1개 seed
└── bootstrap_all.py         # Config + Roles + Operators 통합
```

**docker-compose.yml**:
- MySQL 8.4 서비스 (볼륨·헬스체크 포함)
- `server/lfm-server/db/migration/*.sql` 볼륨 마운트 또는 init container
- lfm-server FastAPI 서비스
- admin-frontend (Vite dev server)

**bootstrap_operators.py**:
- 환경변수 `BOOTSTRAP_ADMIN_EMAIL` 기반 1개 operator 생성
- admin 역할 할당
- 첫 토큰 발급 → stdout 출력

**bootstrap_all.py**:
- config · roles · operators 순차 실행
- 멱등성 유지

**테스트** (`tests/test_bootstrap_operators.py`):
- 1회·2회 실행 동일 결과

## 범위 밖 (Phase 4+ 운영 영역)

- 실제 OAuth provider 통합 (Google·Microsoft 등)
- Redis·Nginx·CDN 설정
- 모니터링·로깅 집계 시스템
- E2E Cypress 테스트 (프론트)

## 커밋 전략

1. `feat(db): V005 — operators + roles + sessions`
2. `feat(auth): session service + role service + capability resolver`
3. `feat(auth): middleware integration with session verification`
4. `feat(scripts): bootstrap_roles with seed data`
5. `feat(api): rate limiting + CORS middleware`
6. `feat(admin-ui): Vite+React+TS scaffold with 5 pages`
7. `feat(docker): docker-compose + bootstrap_operators + bootstrap_all`
8. `test: Cycle 5 integration tests (~20 new)`
9. `docs(phase3): Cycle 5 변경 요약 보고`

Co-Authored-By: Codex (gpt-6-luna). 푸시 안 함.

## 산출 보고

완료 후: `docs/agents/phase3-리팩토링/cycle-05/01_변경요약_codex.md`

리포트:
1. 섹션별 완성 상태 (A~F)
2. 신규 파일 수 (특히 Admin UI 파일 수)
3. 테스트 결과 (목표 110+ passing, UI 테스트 제외 Python만)
4. 쟁점 반영 (쟁점-02·06 역할 체계 **완결**)
5. Phase 3 **전체 완료** 체크 — C1~C9 중 어디까지 도달했는가
6. 후속 (Phase 4 품질 검증 또는 운영 시작)

## 작성 규칙

- **한국어 주석·docstring** (서버)
- UI는 **영어 주석 OK** (TypeScript 관례), 사용자 보이는 문구는 한국어
- 기존 Python 스타일 일관성
- 민감 정보 로그 금지 (토큰 raw 저장 금지 — SHA-256만)
- 환경변수: BOOTSTRAP_ADMIN_EMAIL, JWT_SECRET, OAUTH_CLIENT_ID 등만

## 종료 조건

- A·B·C·D·E·F 최소 뼈대 완료 (UI는 스캐폴드 수준 OK)
- 기존 90 tests 유지 + 신규 ~20 (목표 110+)
- 리포트 저장
- 푸시 없음

## 범위가 너무 크면

Admin UI(E)가 파일 수는 많지만 로직 단순. 우선순위:
1. A·B·C (운영자·세션·역할) — 가장 중요
2. F (Docker + bootstrap) — 통합 실행 기반
3. D (rate limit·CORS) — API 완성도
4. E (Admin UI) — 스캐폴드만 OK, 실 구현은 운영 단계

E를 가장 축소해도 됨 (파일 개수가 많아서 범위 폭주 위험).
