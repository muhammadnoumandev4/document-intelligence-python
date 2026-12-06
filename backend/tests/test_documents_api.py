from fastapi.testclient import TestClient
import pytest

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


def test_document_list_reports_extraction_and_review_status(monkeypatch):
    from uuid import uuid4

    from sqlalchemy.orm import Session

    from app.api import documents as documents_api
    from app.core.database import engine
    from app.models.document import Document
    from app.models.document_page import DocumentPage
    from app.models.extracted_field import ExtractedField
    from app.models.reserve_component import ReserveComponent

    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(connection) as session:
                document = Document(filename="status.pdf", sha256=uuid4().hex * 2)
                session.add(document)
                session.flush()
                document_id = document.id
                session.add_all([
                    DocumentPage(document_id=document_id, page_number=1, text="Some text"),
                    DocumentPage(document_id=document_id, page_number=2, text="  \n\t"),
                    ExtractedField(document_id=document_id, field_name="invoice_number", page_number=1,
                                   evidence_snippet="Some text", raw_value="123", normalized_value="123",
                                   extraction_method="rule", review_status="needs_review"),
                    ExtractedField(document_id=document_id, field_name="invoice_total", page_number=1,
                                   evidence_snippet="Some text", raw_value="1", normalized_value="1",
                                   extraction_method="rule", review_status="approved"),
                    ReserveComponent(document_id=document_id, page_number=1, table_number=1,
                                     table_row_number=1, component_id="1", component_name="Roof",
                                     current_cost_raw="$1", current_cost_normalized=1,
                                     source_cells=["Roof"], review_status="needs_review"),
                    ReserveComponent(document_id=document_id, page_number=1, table_number=1,
                                     table_row_number=2, component_id="2", component_name="HVAC",
                                     current_cost_raw="$1", current_cost_normalized=1,
                                     source_cells=["HVAC"], review_status="approved"),
                ])
                session.flush()
                monkeypatch.setattr(
                    documents_api,
                    "Session",
                    lambda _: Session(connection, join_transaction_mode="create_savepoint"),
                )
                response = client.get("/documents")
                assert response.status_code == 200
                result = next(item for item in response.json() if item["id"] == document_id)
                assert result["text_status"] == "partial_text"
                assert result["field_count"] == 2
                assert result["reserve_component_count"] == 2
                assert result["needs_review_count"] == 2
        finally:
            transaction.rollback()


@pytest.mark.parametrize(
    ("texts", "expected"),
    [
        ([], None),
        (["", " \n\t"], "no_text"),
        (["Text", ""], "partial_text"),
        (["Text", "More text"], "text_extracted"),
    ],
)
def test_document_list_text_status(monkeypatch, texts, expected):
    from uuid import uuid4

    from sqlalchemy.orm import Session

    from app.api import documents as documents_api
    from app.core.database import engine
    from app.models.document import Document
    from app.models.document_page import DocumentPage

    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(connection) as session:
                document = Document(filename="text-status.pdf", sha256=uuid4().hex * 2)
                session.add(document)
                session.flush()
                document_id = document.id
                for page_number, text in enumerate(texts, start=1):
                    session.add(DocumentPage(document_id=document_id, page_number=page_number, text=text))
                session.flush()
                monkeypatch.setattr(
                    documents_api,
                    "Session",
                    lambda _: Session(connection, join_transaction_mode="create_savepoint"),
                )
                response = client.get("/documents")
                result = next(item for item in response.json() if item["id"] == document_id)
                assert result["text_status"] == expected
                assert result["field_count"] == 0
                assert result["reserve_component_count"] == 0
                assert result["needs_review_count"] == 0
        finally:
            transaction.rollback()
