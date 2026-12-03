from fastapi.testclient import TestClient

from app.main import app


def test_fields_for_missing_document():
    with TestClient(app) as client:
        response = client.get('/documents/-1/fields')

    assert response.status_code == 404
