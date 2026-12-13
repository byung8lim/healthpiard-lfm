"""공통 테스트 픽스처 — app.state.services 격리."""
import pytest
from app.main import app


@pytest.fixture(autouse=True)
def reset_app_services():
    """각 테스트 전후로 app.state.services를 빈 dict로 리셋한다."""
    original = dict(app.state.services)
    app.state.services = {}
    yield
    app.state.services = original
