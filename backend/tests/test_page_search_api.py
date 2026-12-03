from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_search_finds_text_on_document_page():
    response = client.get(
        "/search/pages",
        params={"q": "Example Roofing"},
    )

    assert response.status_code == 200

    results = response.json()

    assert any(
        result["page_number"] == 1
        and "Example Roofing" in result["text"]
        for result in results
    )