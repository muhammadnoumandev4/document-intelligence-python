from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_list_document_fields():
    documents = client.get('/documents').json()
    sample = next(
        document
        for document in documents
        if document['filename'] == 'sample_invoice.pdf'
    )

    response = client.get(f"/documents/{sample['id']}/fields")

    assert response.status_code == 200
    fields = response.json()
    assert len(fields) == 2
    by_name = {field['field_name']: field for field in fields}
    assert by_name['invoice_number']['raw_value'] == 'INV-001'
    assert by_name['invoice_number']['page_number'] == 1
    assert by_name['invoice_number']['evidence_snippet'] == 'Invoice Number: INV-001'
    assert by_name['invoice_total']['normalized_value'] == '1250.00'

def test_document_fields_response_is_documented():
    response = client.get("/openapi.json")
    schema = response.json()

    response_schema = (
        schema["paths"]["/documents/{document_id}/fields"]
        ["get"]["responses"]["200"]
        ["content"]["application/json"]["schema"]
    )

    assert response_schema.get("items", {}).get("$ref") == (
        "#/components/schemas/ExtractedFieldResponse"
    )

def test_document_fields_schema_includes_text_source():
    response = client.get("/openapi.json")
    schema = response.json()

    properties = (
        schema["components"]["schemas"]
        ["ExtractedFieldResponse"]["properties"]
    )

    assert "text_source" in properties
