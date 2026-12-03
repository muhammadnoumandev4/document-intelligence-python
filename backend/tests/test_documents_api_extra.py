from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_list_documents():
    response = client.get("/documents")

    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_list_document_fields():
    documents = client.get("/documents").json()

    sample = next(
        document
        for document in documents
        if document["filename"] == "sample_invoice.pdf"
    )

    response = client.get(f"/documents/{sample['id']}/fields")

    assert response.status_code == 200

    fields = response.json()
    assert len(fields) == 1
    assert fields[0]["raw_value"] == "INV-001"
    assert fields[0]["page_number"] == 1
    assert fields[0]["evidence_snippet"] == "Invoice Number: INV-001"

def test_fields_for_missing_document():
    response = client.get("/documents/-1/fields")

    assert response.status_code == 404