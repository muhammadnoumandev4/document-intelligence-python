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
