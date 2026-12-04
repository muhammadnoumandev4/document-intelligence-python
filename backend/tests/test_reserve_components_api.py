from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_list_reserve_components():
    project_root = Path(__file__).resolve().parents[2]
    pdf_path = (
        project_root
        / "sample_documents"
        / "real_world"
        / "reserve_university_glen.pdf"
    )

    with pdf_path.open("rb") as pdf:
        upload_response = client.post(
            "/documents/upload",
            files={
                "file": (pdf_path.name, pdf, "application/pdf"),
            },
        )

    assert upload_response.status_code == 200
    document_id = upload_response.json()["id"]

    response = client.get(
        f"/documents/{document_id}/reserve-components"
    )

    assert response.status_code == 200

    components = response.json()
    assert any(
        component["component_name"] == "Tile Roof - Replace"
        and component["page_number"] == 10
        for component in components
    )

def test_reserve_components_for_missing_document():
    response = client.get("/documents/-1/reserve-components")

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"

def test_reserve_components_response_is_documented():
    response = client.get("/openapi.json")
    schema = response.json()

    response_schema = (
        schema["paths"]["/documents/{document_id}/reserve-components"]
        ["get"]["responses"]["200"]
        ["content"]["application/json"]["schema"]
    )

    assert response_schema["items"]["$ref"] == (
        "#/components/schemas/ReserveComponentResponse"
    )