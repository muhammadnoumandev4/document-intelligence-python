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
    
def test_ingestion_saves_page_extraction_method(tmp_path, monkeypatch):
    from app.services.file_hash import hash_file
    from app.models.document import Document

    test_pdf = tmp_path / "ocr-test.pdf"
    test_pdf.write_bytes(b"test file")

    monkeypatch.setattr(
        "app.services.ingestion.extract_pdf_pages",
        lambda path, use_ocr=False: [
            {
                "page_number": 1,
                "text": "OCR text",
                "extraction_method": "ocr",
            }
        ],
    )
    monkeypatch.setattr(
        "app.services.ingestion.process_reserve_pdf",
        lambda session, document_id, pdf_path: None,
    )

    with Session(engine) as session:
        document = ingest_pdf(session, test_pdf)
        session.flush()

        page = session.scalar(
            select(DocumentPage).where(
                DocumentPage.document_id == document.id
            )
        )

        assert page is not None
        assert page.extraction_method == "ocr"

        session.rollback()

def test_existing_document_saves_missing_page_method(tmp_path, monkeypatch):
    from app.models.document import Document
    from app.services.file_hash import hash_file

    test_pdf = tmp_path / "existing-ocr-test.pdf"
    test_pdf.write_bytes(b"existing test file")

    monkeypatch.setattr(
        "app.services.ingestion.extract_pdf_pages",
        lambda path, use_ocr=False: [
            {
                "page_number": 1,
                "text": "OCR text",
                "extraction_method": "ocr",
            }
        ],
    )
    monkeypatch.setattr(
        "app.services.ingestion.process_reserve_pdf",
        lambda session, document_id, pdf_path: None,
    )

    with Session(engine) as session:
        document = Document(
            filename=test_pdf.name,
            sha256=hash_file(test_pdf),
        )
        session.add(document)
        session.flush()

        ingest_pdf(session, test_pdf)
        session.flush()

        page = session.scalar(
            select(DocumentPage).where(
                DocumentPage.document_id == document.id
            )
        )

        assert page is not None
        assert page.extraction_method == "ocr"

        session.rollback()

def test_ingestion_can_enable_ocr(tmp_path, monkeypatch):
    test_pdf = tmp_path / "enable-ocr.pdf"
    test_pdf.write_bytes(b"enable ocr test")

    def fake_extract(pdf_path, use_ocr=False):
        assert use_ocr is True

        return [
            {
                "page_number": 1,
                "text": "OCR text",
                "extraction_method": "ocr",
            }
        ]

    monkeypatch.setattr(
        "app.services.ingestion.extract_pdf_pages",
        fake_extract,
    )
    monkeypatch.setattr(
        "app.services.ingestion.process_reserve_pdf",
        lambda session, document_id, pdf_path: None,
    )

    with Session(engine) as session:
        document = ingest_pdf(session, test_pdf, use_ocr=True)
        session.flush()

        page = session.scalar(
            select(DocumentPage).where(
                DocumentPage.document_id == document.id
            )
        )

        assert page is not None
        assert page.text == "OCR text"
        assert page.extraction_method == "ocr"

        session.rollback()

def test_ocr_retry_updates_existing_empty_page(tmp_path, monkeypatch):
    from app.models.document import Document
    from app.services.file_hash import hash_file

    test_pdf = tmp_path / "retry-ocr.pdf"
    test_pdf.write_bytes(b"retry ocr test")

    monkeypatch.setattr(
        "app.services.ingestion.extract_pdf_pages",
        lambda path, use_ocr=False: [
            {
                "page_number": 1,
                "text": "OCR text",
                "extraction_method": "ocr",
            }
        ],
    )
    monkeypatch.setattr(
        "app.services.ingestion.process_reserve_pdf",
        lambda session, document_id, pdf_path: None,
    )

    with Session(engine) as session:
        document = Document(
            filename=test_pdf.name,
            sha256=hash_file(test_pdf),
        )
        session.add(document)
        session.flush()

        session.add(
            DocumentPage(
                document_id=document.id,
                page_number=1,
                text="",
                extraction_method="digital",
            )
        )
        session.flush()

        ingest_pdf(session, test_pdf, use_ocr=True)
        session.flush()

        page = session.scalar(
            select(DocumentPage).where(
                DocumentPage.document_id == document.id,
                DocumentPage.page_number == 1,
            )
        )

        assert page.text == "OCR text"
        assert page.extraction_method == "ocr"

        session.rollback()

def test_ocr_retry_preserves_existing_text(tmp_path, monkeypatch):
    from app.models.document import Document
    from app.services.file_hash import hash_file

    test_pdf = tmp_path / "preserve-text.pdf"
    test_pdf.write_bytes(b"preserve text test")

    monkeypatch.setattr(
        "app.services.ingestion.extract_pdf_pages",
        lambda path, use_ocr=False: [
            {
                "page_number": 1,
                "text": "New OCR text",
                "extraction_method": "ocr",
            }
        ],
    )
    monkeypatch.setattr(
        "app.services.ingestion.process_reserve_pdf",
        lambda session, document_id, pdf_path: None,
    )

    with Session(engine) as session:
        document = Document(
            filename=test_pdf.name,
            sha256=hash_file(test_pdf),
        )
        session.add(document)
        session.flush()

        session.add(
            DocumentPage(
                document_id=document.id,
                page_number=1,
                text="Existing digital text",
                extraction_method="digital",
            )
        )
        session.flush()

        ingest_pdf(session, test_pdf, use_ocr=True)
        session.flush()

        page = session.scalar(
            select(DocumentPage).where(
                DocumentPage.document_id == document.id,
                DocumentPage.page_number == 1,
            )
        )

        assert page.text == "Existing digital text"
        assert page.extraction_method == "digital"

        session.rollback()

def test_retry_extracts_field_from_saved_page(tmp_path, monkeypatch):
    from app.models.document import Document
    from app.models.extracted_field import ExtractedField
    from app.services.file_hash import hash_file

    test_pdf = tmp_path / "source-check.pdf"
    test_pdf.write_bytes(b"source consistency test")

    monkeypatch.setattr(
        "app.services.ingestion.extract_pdf_pages",
        lambda path, use_ocr=False: [
            {
                "page_number": 1,
                "text": "Invoice Number: RETRY-2",
                "extraction_method": "ocr",
            }
        ],
    )
    monkeypatch.setattr(
        "app.services.ingestion.process_reserve_pdf",
        lambda session, document_id, pdf_path: None,
    )

    with Session(engine) as session:
        document = Document(
            filename=test_pdf.name,
            sha256=hash_file(test_pdf),
        )
        session.add(document)
        session.flush()

        session.add(
            DocumentPage(
                document_id=document.id,
                page_number=1,
                text="Invoice Number: ORIGINAL-1",
                extraction_method="digital",
            )
        )
        session.flush()

        ingest_pdf(session, test_pdf, use_ocr=True)
        session.flush()

        field = session.scalar(
            select(ExtractedField).where(
                ExtractedField.document_id == document.id,
                ExtractedField.field_name == "invoice_number",
            )
        )

        assert field is not None
        assert field.raw_value == "ORIGINAL-1"
        assert field.evidence_snippet == "Invoice Number: ORIGINAL-1"

        session.rollback()