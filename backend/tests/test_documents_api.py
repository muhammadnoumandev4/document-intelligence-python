from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_list_documents():
    response = client.get("/documents")

    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_documents_response_is_documented():
    response = client.get("/openapi.json")
    schema = response.json()

    response_schema = (
        schema["paths"]["/documents"]["get"]["responses"]["200"]
        ["content"]["application/json"]["schema"]
    )

    assert response_schema.get("items", {}).get("$ref") == (
        "#/components/schemas/DocumentResponse"
    )