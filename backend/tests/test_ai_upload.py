from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app


def test_ai_upload_reports_missing_key_without_losing_document(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "gemini_api_key", None)
    path = Path(__file__).resolve().parents[2] / "sample_documents" / "sample_invoice.pdf"
    with path.open("rb") as pdf:
        response = TestClient(app).post(
            "/documents/upload?use_ai=true",
            files={"file": (path.name, pdf, "application/pdf")},
        )
    assert response.status_code == 200
    assert response.json()["ai_status"] == "not_configured"


def test_ai_is_off_by_default():
    path = Path(__file__).resolve().parents[2] / "sample_documents" / "sample_invoice.pdf"
    with path.open("rb") as pdf:
        response = TestClient(app).post(
            "/documents/upload", files={"file": (path.name, pdf, "application/pdf")}
        )
    assert response.status_code == 200
    assert response.json()["ai_status"] == "not_requested"


def test_ai_failure_does_not_prevent_upload(monkeypatch):
    from app.api import documents
    from app.core.config import settings
    from app.services.ai_fallback import AIProviderError
    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    def failed_provider(pages, client):
        raise AIProviderError("unavailable")
    monkeypatch.setattr(documents, "gemini_extract_contract_number", failed_provider)
    path = Path(__file__).resolve().parents[2] / "sample_documents" / "sample_invoice.pdf"
    with path.open("rb") as pdf:
        response = TestClient(app).post(
            "/documents/upload?use_ai=true", files={"file": (path.name, pdf, "application/pdf")}
        )
    assert response.status_code == 200
    assert response.json()["ai_status"] == "failed"


def test_ai_upload_saves_valid_result_and_skips_repeat(monkeypatch):
    from sqlalchemy import delete, select
    from sqlalchemy.orm import Session
    from app.api import documents
    from app.core.config import settings
    from app.core.database import engine
    from app.models.extracted_field import ExtractedField

    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    calls = []
    def fake_provider(pages, client):
        calls.append(True)
        return {"field_name": "contract_number", "raw_value": "INV-001", "page_number": 1,
                "evidence_snippet": "Invoice Number: INV-001"}
    monkeypatch.setattr(documents, "gemini_extract_contract_number", fake_provider)
    path = Path(__file__).resolve().parents[2] / "sample_documents" / "sample_invoice.pdf"
    client = TestClient(app)
    document_id = None
    try:
        with path.open("rb") as pdf:
            response = client.post("/documents/upload?use_ai=true", files={"file": (path.name, pdf, "application/pdf")})
        assert response.status_code == 200
        assert response.json()["ai_status"] == "extracted"
        document_id = response.json()["id"]
        with Session(engine) as session:
            field = session.scalar(select(ExtractedField).where(
                ExtractedField.document_id == document_id,
                ExtractedField.field_name == "contract_number",
            ))
            assert field.raw_value == "INV-001"
            assert field.extraction_method == "gemini"
            assert field.review_status == "needs_review"
            assert field.text_source == "digital"
        with path.open("rb") as pdf:
            repeat = client.post("/documents/upload?use_ai=true", files={"file": (path.name, pdf, "application/pdf")})
        assert repeat.json()["ai_status"] == "not_needed"
        assert len(calls) == 1
    finally:
        if document_id is not None:
            with Session(engine) as session:
                session.execute(delete(ExtractedField).where(
                    ExtractedField.document_id == document_id,
                    ExtractedField.field_name == "contract_number",
                ))
                session.commit()
