from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.document import Document


def test_save_extracted_field():
    from app.services.field_storage import save_extracted_field

    with Session(engine) as session:
        document = Document(
            filename="test.pdf",
            sha256=uuid4().hex,
        )
        session.add(document)
        session.flush()

        extracted = {
            "field_name": "invoice_number",
            "raw_value": "INV-001",
            "normalized_value": "INV-001",
            "page_number": 1,
            "evidence_snippet": "Invoice Number: INV-001",
            "extraction_method": "rule",
            "text_source": "ocr",
        }

        saved = save_extracted_field(session, document.id, extracted)
        session.refresh(saved)
        assert saved.text_source == "ocr"
        assert saved.document_id == document.id
        assert saved.raw_value == "INV-001"
        assert saved.evidence_snippet == "Invoice Number: INV-001"
        assert saved.review_status == "needs_review"

        session.rollback()