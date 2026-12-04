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
from app.models.extracted_field import ExtractedField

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
    
def test_ingestion_saves_multiple_pages(tmp_path):
    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "two_pages.pdf"

    reader = PdfReader(sample_path)
    writer = PdfWriter()
    writer.add_page(reader.pages[0])
    writer.add_page(reader.pages[0])
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    with Session(engine) as session:
        document = ingest_pdf(session, test_pdf)

        pages = session.scalars(
            select(DocumentPage)
            .where(DocumentPage.document_id == document.id)
            .order_by(DocumentPage.page_number)
        ).all()

        assert [page.page_number for page in pages] == [1, 2]
        assert "Example Roofing" in pages[0].text
        assert "Example Roofing" in pages[1].text

        session.rollback()

def test_field_evidence_keeps_second_page_number(tmp_path):
    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "invoice_on_page_two.pdf"

    reader = PdfReader(sample_path)
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_page(reader.pages[0])
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    with Session(engine) as session:
        document = ingest_pdf(session, test_pdf)

        fields = session.scalars(
            select(ExtractedField).where(
                ExtractedField.document_id == document.id
            )
        ).all()

        by_name = {field.field_name: field for field in fields}

        assert by_name["invoice_number"].page_number == 2
        assert by_name["invoice_number"].evidence_snippet == (
            "Invoice Number: INV-001"
        )
        assert by_name["invoice_total"].page_number == 2

        session.rollback()