from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.extracted_field import ExtractedField


def test_ingesting_same_pdf_twice():
    from app.services.ingestion import ingest_pdf

    project_root = Path(__file__).resolve().parents[2]
    pdf_path = project_root / "sample_documents" / "sample_invoice.pdf"

    with Session(engine) as session:
        first = ingest_pdf(session, pdf_path)
        second = ingest_pdf(session, pdf_path)

        assert first.id == second.id

        fields = session.scalars(
            select(ExtractedField).where(
                ExtractedField.document_id == first.id
            )
        ).all()

        assert len(fields) == 2
        by_name = {field.field_name: field for field in fields}
        assert by_name["invoice_number"].raw_value == "INV-001"
        assert by_name["invoice_number"].page_number == 1
        assert by_name["invoice_total"].normalized_value == "1250.00"

        session.rollback()

def test_existing_document_gets_missing_invoice_number(tmp_path):
    from uuid import uuid4

    from pypdf import PdfReader, PdfWriter

    from app.models.document import Document
    from app.services.file_hash import hash_file
    from app.services.ingestion import ingest_pdf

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
        invoice_numbers = session.scalars(
            select(ExtractedField).where(
                ExtractedField.document_id == document.id,
                ExtractedField.field_name == "invoice_number",
            )
        ).all()

        assert len(invoice_numbers) == 1
        assert invoice_numbers[0].raw_value == "INV-001"

        session.rollback()