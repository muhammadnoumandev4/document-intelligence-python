from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.document_page import DocumentPage
from app.models.document import Document
from app.services.field_extraction import (
    extract_invoice_number,
    extract_invoice_total,
)
from app.services.field_storage import save_extracted_field
from app.services.file_hash import hash_file
from app.models.document import Document
from app.services.file_hash import hash_file
from app.services.pdf_extraction import extract_pdf_pages


def ingest_pdf(session: Session, pdf_path: Path) -> Document:
    file_hash = hash_file(pdf_path)

    existing = session.scalar(
        select(Document).where(Document.sha256 == file_hash)
    )

    if existing is not None:
        pages = extract_pdf_pages(pdf_path)

        saved_page_numbers = set(
            session.scalars(
                select(DocumentPage.page_number).where(
                    DocumentPage.document_id == existing.id
                )
            ).all()
        )

        for page in pages:
            if page["page_number"] not in saved_page_numbers:
                session.add(
                    DocumentPage(
                        document_id=existing.id,
                        page_number=page["page_number"],
                        text=page["text"],
                    )
                )

        session.flush()
        return existing

    pages = extract_pdf_pages(pdf_path)
    extracted = extract_invoice_number(pages)
    total = extract_invoice_total(pages)
    document = Document(
        filename=pdf_path.name,
        sha256=file_hash,
    )
    session.add(document)
    session.flush()

    for page in pages:
        document_page = DocumentPage(
            document_id=document.id,
            page_number=page["page_number"],
            text=page["text"],
        )
        session.add(document_page)

    if extracted is not None:
        save_extracted_field(session, document.id, extracted)
    if total is not None:
        save_extracted_field(session, document.id, total)

    return document