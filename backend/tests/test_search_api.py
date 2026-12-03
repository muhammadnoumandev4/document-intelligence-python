from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_search_finds_extracted_invoice():
    response = client.get("/search", params={"q": "INV-001"})

    assert response.status_code == 200

    results = response.json()

    assert any(
        result["raw_value"] == "INV-001"
        and result["evidence_snippet"] == "Invoice Number: INV-001"
        for result in results
    )

def test_search_returns_empty_list_when_no_match():
    response = client.get(
        "/search",
        params={"q": "unmatchedterm987654321"},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_search_rejects_empty_query():
    response = client.get("/search", params={"q": ""})

    assert response.status_code == 422