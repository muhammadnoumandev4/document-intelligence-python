from fastapi.testclient import TestClient
from pathlib import Path
from app.main import app
from uuid import uuid4

from pypdf import PdfReader, PdfWriter
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.extracted_field import ExtractedField
from app.services.file_hash import hash_file

client = TestClient(app)


def test_upload_rejects_non_pdf():
    response = client.post(
        "/documents/upload",
        files={
            "file": ("notes.txt", b"Hello", "text/plain"),
        },
    )

    assert response.status_code == 400

def test_upload_existing_pdf():
    project_root = Path(__file__).resolve().parents[2]
    pdf_path = project_root / "sample_documents" / "sample_invoice.pdf"

    documents = client.get("/documents").json()
    existing = next(
        document
        for document in documents
        if document["filename"] == "sample_invoice.pdf"
    )

    with pdf_path.open("rb") as pdf:
        response = client.post(
            "/documents/upload",
            files={"file": (pdf_path.name, pdf, "application/pdf")},
        )

    assert response.status_code == 200
    assert response.json()["id"] == existing["id"]

def test_upload_rejects_corrupt_pdf():
    with TestClient(app, raise_server_exceptions=False) as test_client:
        response = test_client.post(
            "/documents/upload",
            files={
                "file": (
                    "broken.pdf",
                    b"%PDF-this-is-not-a-valid-pdf",
                    "application/pdf",
                ),
            },
        )

    assert response.status_code == 400
def test_upload_rejects_file_over_5_mb(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "max_upload_mib", 5)
    oversized_file = b"%PDF-" + b"x" * (5 * 1024 * 1024)

    response = client.post(
        "/documents/upload",
        files={
            "file": ("large.pdf", oversized_file, "application/pdf"),
        },
    )

    assert response.status_code == 413

def test_upload_new_pdf(tmp_path):
    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "new_invoice.pdf"

    reader = PdfReader(sample_path)
    writer = PdfWriter()
    writer.append_pages_from_reader(reader)
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    test_hash = hash_file(test_pdf)

    try:
        with test_pdf.open("rb") as pdf:
            response = client.post(
                "/documents/upload",
                files={"file": (test_pdf.name, pdf, "application/pdf")},
            )

        assert response.status_code == 200
        document_id = response.json()["id"]
        assert response.json()["text_status"] == "text_extracted"
        assert response.json()["pages_without_text"] == []
        fields_response = client.get(f"/documents/{document_id}/fields")
        assert fields_response.status_code == 200
        assert any(
            field["raw_value"] == "INV-001"
            for field in fields_response.json()
        )

    finally:
        with Session(engine) as session:
            document = session.scalar(
                select(Document).where(Document.sha256 == test_hash)
            )

            if document is not None:
                session.execute(
                    delete(ExtractedField).where(
                        ExtractedField.document_id == document.id
                    )
                )
                session.execute(
                    delete(DocumentPage).where(
                        DocumentPage.document_id == document.id
                    )
                )
                session.delete(document)
                session.commit()

def test_upload_blank_pdf_reports_no_text(tmp_path):
    test_pdf = tmp_path / "blank.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    test_hash = hash_file(test_pdf)

    try:
        with test_pdf.open("rb") as pdf:
            response = client.post(
                "/documents/upload",
                files={"file": (test_pdf.name, pdf, "application/pdf")},
            )

        assert response.status_code == 200
        assert response.json()["text_status"] == "no_text"
        assert response.json()["pages_without_text"] == [1]

    finally:
        with Session(engine) as session:
            document = session.scalar(
                select(Document).where(Document.sha256 == test_hash)
            )

            if document is not None:
                session.execute(
                    delete(ExtractedField).where(
                        ExtractedField.document_id == document.id
                    )
                )
                session.execute(
                    delete(DocumentPage).where(
                        DocumentPage.document_id == document.id
                    )
                )
                session.delete(document)
                session.commit()

def test_upload_mixed_pages_reports_partial_text(tmp_path):
    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "mixed_pages.pdf"

    reader = PdfReader(sample_path)
    writer = PdfWriter()
    writer.add_page(reader.pages[0])
    writer.add_blank_page(width=612, height=792)
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    test_hash = hash_file(test_pdf)

    try:
        with test_pdf.open("rb") as pdf:
            response = client.post(
                "/documents/upload",
                files={"file": (test_pdf.name, pdf, "application/pdf")},
            )

        assert response.status_code == 200
        assert response.json()["pages_without_text"] == [2]

    finally:
        with Session(engine) as session:
            document = session.scalar(
                select(Document).where(Document.sha256 == test_hash)
            )

            if document is not None:
                session.execute(
                    delete(ExtractedField).where(
                        ExtractedField.document_id == document.id
                    )
                )
                session.execute(
                    delete(DocumentPage).where(
                        DocumentPage.document_id == document.id
                    )
                )
                session.delete(document)
                session.commit()

def test_upload_response_is_documented():
    response = client.get("/openapi.json")
    schema = response.json()

    response_schema = (
        schema["paths"]["/documents/upload"]["post"]["responses"]["200"]
        ["content"]["application/json"]["schema"]
    )

    assert response_schema.get("$ref") == (
        "#/components/schemas/UploadResponse"
    )

def test_upload_passes_ocr_option_to_ingestion(monkeypatch):
    from app.api import documents

    project_root = Path(__file__).resolve().parents[2]
    pdf_path = project_root / "sample_documents" / "sample_invoice.pdf"

    original_ingest = documents.ingest_pdf
    received_options = []

    def recording_ingest(session, pdf_path, use_ocr=False):
        received_options.append(use_ocr)
        return original_ingest(session, pdf_path, use_ocr=use_ocr)

    monkeypatch.setattr(
        documents,
        "ingest_pdf",
        recording_ingest,
    )

    with pdf_path.open("rb") as pdf:
        response = client.post(
            "/documents/upload?use_ocr=true",
            files={"file": (pdf_path.name, pdf, "application/pdf")},
        )

    assert response.status_code == 200
    assert received_options == [True]

def test_upload_uses_configured_size_limit(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "max_upload_mib", 1)

    oversized_file = b"%PDF-" + b"x" * (1024 * 1024)

    response = client.post(
        "/documents/upload",
        files={
            "file": ("large.pdf", oversized_file, "application/pdf"),
        },
    )

    assert response.status_code == 413
    assert "1 MiB" in response.json()["detail"]

def test_upload_configuration_returns_limit(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "max_upload_mib", 12)

    response = client.get("/configuration/upload")

    assert response.status_code == 200
    assert response.json() == {
        "max_upload_mib": 12,
        "max_upload_bytes": 12 * 1024 * 1024,
    }
