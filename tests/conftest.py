import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(str(tmp_path / "test.db"), api_key="test-key")
    return TestClient(app, headers={"X-API-Key": "test-key"})


@pytest.fixture
def anon(client):
    return TestClient(client.app)
