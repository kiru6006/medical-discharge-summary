from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["db"] == "connected"


def test_system_config():
    response = client.get("/api/v1/system/config")
    assert response.status_code == 200
    data = response.json()
    assert data["environment"] == "development"
    assert data["storage"] == "local"
