from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_database_health():
    response = client.get("/health/database")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}