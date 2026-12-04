from pathlib import Path
from uuid import uuid4

from pypdf import PdfReader, PdfWriter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.extracted_field import ExtractedField
from app.services.ingestion import ingest_pdf

from app.models.document import Document
from app.services.file_hash import hash_file

def test_ingestion_saves_invoice_total(tmp_path):
    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "invoice_with_total.pdf"

    writer = PdfWriter()
    writer.append_pages_from_reader(PdfReader(sample_path))
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    with Session(engine) as session:
        document = ingest_pdf(session, test_pdf)
        total = session.scalar(
            select(ExtractedField).where(
                ExtractedField.document_id == document.id,
                ExtractedField.field_name == "invoice_total",
            )
        )

        assert total is not None
        assert total.raw_value == "$1,250.00"
        assert total.normalized_value == "1250.00"
        assert total.evidence_snippet == "Total: $1,250.00"
        assert total.page_number == 1

        session.rollback()

def test_existing_document_gets_missing_total(tmp_path):
    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "existing_invoice.pdf"

    writer = PdfWriter()
    writer.append_pages_from_reader(PdfReader(sample_path))
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    with Session(engine) as session:
        document = Document(
            filename=test_pdf.name,
            sha256=hash_file(test_pdf),
        )
        session.add(document)
        session.flush()

        ingest_pdf(session, test_pdf)
        ingest_pdf(session, test_pdf)

        totals = session.scalars(
            select(ExtractedField).where(
                ExtractedField.document_id == document.id,
                ExtractedField.field_name == "invoice_total",
            )
        ).all()

        assert len(totals) == 1
        assert totals[0].raw_value == "$1,250.00"
        assert totals[0].review_status == "needs_review"

        session.rollback()