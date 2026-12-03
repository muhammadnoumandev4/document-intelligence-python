from pathlib import Path
from uuid import uuid4

from pypdf import PdfReader, PdfWriter
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.document import Document
from app.services.file_hash import hash_file
from app.core.database import engine
from app.models.document_page import DocumentPage
from app.services.ingestion import ingest_pdf


def test_ingestion_saves_page_text(tmp_path):
    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "test_invoice.pdf"

    reader = PdfReader(sample_path)
    writer = PdfWriter()
    writer.append_pages_from_reader(reader)
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    with Session(engine) as session:
        document = ingest_pdf(session, test_pdf)

        pages = session.scalars(
            select(DocumentPage).where(
                DocumentPage.document_id == document.id
            )
        ).all()

        assert len(pages) == 1
        assert pages[0].page_number == 1
        assert "Example Roofing" in pages[0].text

        session.rollback()
def test_existing_document_gets_missing_pages(tmp_path):
    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "existing_invoice.pdf"

    reader = PdfReader(sample_path)
    writer = PdfWriter()
    writer.append_pages_from_reader(reader)
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    with Session(engine) as session:
        existing = Document(
            filename=test_pdf.name,
            sha256=hash_file(test_pdf),
        )
        session.add(existing)
        session.flush()

        ingest_pdf(session, test_pdf)
        ingest_pdf(session, test_pdf)

        pages = session.scalars(
            select(DocumentPage).where(
                DocumentPage.document_id == existing.id
            )
        ).all()

        assert len(pages) == 1
        assert "Example Roofing" in pages[0].text

        session.rollback()