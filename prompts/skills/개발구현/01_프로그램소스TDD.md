---
name: impl-source-tdd
description: 컴포넌트별 프로그램소스 및 TDD 작성 기준 — TDD 사이클, 스텁 금지, 커버리지 기준, 코드 구조 규칙
metadata:
  type: skill
  phase: 개발구현
  deliverable: 프로그램소스_TDD
  output_path: src/{컴포넌트명}/, tests/{컴포넌트명}/
---

# 프로그램소스 및 TDD 작성 스킬

## 목적
설계서에 명세된 클래스 구조와 API 규격을 TDD 방식으로 구현한다.
Red(테스트 작성) → Green(최소 구현) → Refactor 순서를 준수한다.

## AGENTS.md §5.0.2 스텁 금지 기준 (반드시 준수)

다음 중 하나라도 해당하면 미구현으로 간주:
- 컴포넌트 본문 10줄 미만
- `TODO`, `# 구현 예정`, `placeholder`, `coming soon` 포함
- 하드코딩 더미 문자열만 반환
- 설계서 주요 요소가 하나도 없음

---

## 프로덕션 코드 작성 규칙

### 1. 파일/모듈 구조

```
server/lfm-server/
  app/
    {domain}/
      service.py      # 비즈니스 로직 (순수 함수, DB session 인자 받음)
      models.py       # SQLAlchemy ORM 모델
      repository.py   # DB 조회/쓰기 (session 주입)
    api/
      routes/
        {domain}.py   # FastAPI router, endpoint 함수
      middleware/
        auth.py       # principal() 함수
        capability.py # require_capability(), capability_principal()
    db/
      transactions.py # transaction() context manager
```

### 2. 필수 코딩 패턴

#### Service 레이어 패턴
```python
# service.py — 비즈니스 로직만, HTTP 의존성 없음
def create_run(session: Session, snapshot_id: str, ...) -> str:
    # 1. 유효성 검증
    # 2. 도메인 로직 실행
    # 3. 영속화
    return str(run.id)

class DomainSpecificError(Exception):  # HTTP와 무관한 도메인 예외
    pass
```

#### Route 레이어 패턴
```python
# routes/{domain}.py — HTTP 처리만, 비즈니스 로직 없음
@router.post("", status_code=201)
def create_endpoint(body: RequestBody, request: Request, actor: str = Depends(principal)):
    require_capability(actor, "domain:create", request.app.state.services)
    try:
        result = service.create_run(request.app.state.services["session"], ...)
        return {"id": result}
    except DomainError as exc:
        raise HTTPException(400, str(exc)) from exc
    except OperationalError as exc:
        raise HTTPException(503, "database unavailable") from exc
```

### 3. 금지 패턴

```python
# ❌ 금지: 하드코딩 임계값
if accuracy > 0.8:  # 반드시 config에서 조회

# ❌ 금지: 서비스 레이어에서 HTTPException
raise HTTPException(400, ...)  # route에서만 사용

# ❌ 금지: TODO 미구현
def bleed_class_check():
    pass  # TODO: 구현 예정

# ❌ 금지: session=None 직접 접근 (KeyError 유발)
session = request.app.state.services["session"]  # → .get() 사용
session = request.app.state.services.get("session")
if session is None:
    raise HTTPException(503, "database unavailable")
```

---

## TDD 소스 작성 규칙

### 1. 테스트 파일 구조

```python
"""Phase 3 Cycle N — {컴포넌트명} 단위 테스트 (TC-{PREFIX}-01 ~ TC-{PREFIX}-NN)."""
import pytest
from unittest.mock import MagicMock, patch

# TC-{PREFIX}-01: 정상 케이스
def test_{function_name}_success():
    """TC-{PREFIX}-01: {시나리오 설명}"""
    # Given
    session = MagicMock()
    session.execute.return_value = MagicMock(scalar=MagicMock(return_value=...))

    # When
    result = target_function(session, ...)

    # Then
    assert result == expected_value

# TC-{PREFIX}-02: 오류 케이스
def test_{function_name}_raises_on_invalid():
    """TC-{PREFIX}-02: {오류 시나리오 설명}"""
    # Given
    session = MagicMock()
    session.execute.side_effect = ...

    # When / Then
    with pytest.raises(DomainError):
        target_function(session, invalid_input)
```

### 2. FastAPI 엔드포인트 테스트 패턴

```python
from fastapi.testclient import TestClient
from app.main import create_app

@pytest.fixture
def client():
    app = create_app()
    # 테스트용 서비스 주입
    app.state.services = {
        "session": MagicMock(),
        "engine": MagicMock(),
        "capability_resolver": lambda principal, cap, scope=None: True,
    }
    return TestClient(app, raise_server_exceptions=False)

def test_post_training_returns_201(client):
    """TC-API-01: 유효한 요청에 201 반환"""
    # Given
    client.app.state.services["session"].execute.return_value = ...

    # When
    resp = client.post(
        "/api/v1/training",
        json={"snapshot_id": "...", "config_version_id": "...", ...},
        headers={"Authorization": "Bearer test-token"},
    )

    # Then
    assert resp.status_code == 201
    assert "run_id" in resp.json()
```

### 3. 커버리지 측정

```bash
# 실행 명령어
cd server/lfm-server
python -m pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html:htmlcov

# 판정 기준
# 라인 커버리지 ≥ 80%
# 브랜치 커버리지 ≥ 70%
# 전체 테스트 PASSED (FAILED 0건)
```

---

## 완료 판단 기준 (AGENTS.md §5.0.3)

UI 구현 포함 시 아래 체크리스트 표 필수:

| 화면 ID | 화면명 | 파일 경로 | 줄 수 | 스텁 여부 | 와이어프레임 주요 요소 반영 |
|---|---|---|---|---|---|
| SCR-10 | 간섭 행렬 | src/pages/Interference.tsx | 실측값 | ❌ | 간섭 Matrix 테이블·클래스 선택 ✅ |

- [ ] 프로덕션 코드: 스텁 금지 기준 충족
- [ ] 테스트 코드: TC-ID 주석 포함, Given/When/Then 구조
- [ ] 커버리지: 라인 80% 이상
- [ ] 전체 테스트 PASSED

## 출력 경로
- 프로덕션: `src/{컴포넌트명}/`
- 테스트: `tests/{컴포넌트명}/`
