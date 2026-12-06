from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.extracted_field import ExtractedField
from app.services.ingestion import ingest_pdf


def test_ingestion_saves_contract_number(tmp_path, monkeypatch):
    pdf_path = tmp_path / "contract.pdf"
    pdf_path.write_bytes(b"test contract")

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
            "extraction_method": "digital",
        }
    ]

    monkeypatch.setattr(
        "app.services.ingestion.extract_pdf_pages",
        lambda path, use_ocr=False: pages,
    )
    monkeypatch.setattr(
        "app.services.ingestion.process_reserve_pdf",
        lambda session, document_id, path: None,
    )

    with Session(engine) as session:
        document = ingest_pdf(session, pdf_path)

        field = session.scalar(
            select(ExtractedField).where(
                ExtractedField.document_id == document.id,
                ExtractedField.field_name == "contract_number",
            )
        )

        assert field is not None
        assert field.raw_value == "2024-26"
        assert field.page_number == 1
        assert field.review_status == "needs_review"

        session.rollback()


def test_existing_document_gets_contract_number_only_once(tmp_path, monkeypatch):
    from app.models.document import Document
    from app.services.file_hash import hash_file

    pdf_path = tmp_path / "existing_contract.pdf"
    pdf_path.write_bytes(b"existing contract for reingestion")
    pages = [{"page_number": 1, "text": "Contract No. 2024-26", "extraction_method": "digital"}]
    monkeypatch.setattr("app.services.ingestion.extract_pdf_pages", lambda path, use_ocr=False: pages)
    monkeypatch.setattr("app.services.ingestion.process_reserve_pdf", lambda session, document_id, path: None)

    with Session(engine) as session:
        document = Document(filename=pdf_path.name, sha256=hash_file(pdf_path))
        session.add(document)
        session.flush()
        ingest_pdf(session, pdf_path)
        ingest_pdf(session, pdf_path)

        fields = session.scalars(
            select(ExtractedField).where(
                ExtractedField.document_id == document.id,
                ExtractedField.field_name == "contract_number",
            )
        ).all()
        assert len(fields) == 1
        assert fields[0].raw_value == "2024-26"
        session.rollback()
