from pathlib import Path
from app.services.financial_extraction import extract_total_assets
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.document_page import DocumentPage
from app.models.document import Document
from app.services.field_extraction import (
    extract_contract_number,
    extract_invoice_number,
    extract_invoice_total,
)
from app.services.field_storage import save_extracted_field
from app.services.file_hash import hash_file
from app.models.document import Document
from app.services.file_hash import hash_file
from app.services.pdf_extraction import extract_pdf_pages
from app.models.extracted_field import ExtractedField
from app.services.reserve_ingestion import process_reserve_pdf


def ingest_pdf(
    session: Session,
    pdf_path: Path,
    use_ocr: bool = False,
) -> Document:
    file_hash = hash_file(pdf_path)

    existing = session.scalar(
        select(Document).where(Document.sha256 == file_hash)
    )

    if existing is not None:
        pages = extract_pdf_pages(pdf_path, use_ocr=use_ocr)

        saved_pages = session.scalars(
            select(DocumentPage).where(
                DocumentPage.document_id == existing.id
            )
        ).all()

        pages_by_number = {
            saved_page.page_number: saved_page
            for saved_page in saved_pages
        }

        for page in pages:
            saved_page = pages_by_number.get(page["page_number"])

            if saved_page is None:
                session.add(
                    DocumentPage(
                        document_id=existing.id,
                        page_number=page["page_number"],
                        text=page["text"],
                        extraction_method=page["extraction_method"],
                    )
                )
            elif (
                use_ocr
                and not saved_page.text.strip()
                and page["extraction_method"] == "ocr"
                and page["text"].strip()
            ):
                saved_page.text = page["text"]
                saved_page.extraction_method = "ocr"

        session.flush()

        stored_pages = session.scalars(
            select(DocumentPage)
            .where(DocumentPage.document_id == existing.id)
            .order_by(DocumentPage.page_number)
        ).all()

        pages = [
            {
                "page_number": stored_page.page_number,
                "text": stored_page.text,
                "extraction_method": stored_page.extraction_method,
            }
            for stored_page in stored_pages
        ]

        existing_invoice_number = session.scalar(
            select(ExtractedField.id).where(
                ExtractedField.document_id == existing.id,
                ExtractedField.field_name == "invoice_number",
            )
        )

        if existing_invoice_number is None:
            invoice_number = extract_invoice_number(pages)

            if invoice_number is not None:
                save_extracted_field(session, existing.id, invoice_number)

        existing_total = session.scalar(
            select(ExtractedField.id).where(
                ExtractedField.document_id == existing.id,
                ExtractedField.field_name == "invoice_total",
            )
        )

        if existing_total is None:
            total = extract_invoice_total(pages)

            if total is not None:
                save_extracted_field(session, existing.id, total)
        existing_assets = session.scalar(
            select(ExtractedField.id).where(
                ExtractedField.document_id == existing.id,
                ExtractedField.field_name == "total_assets",
            )
        )

        if existing_assets is None:
            total_assets = extract_total_assets(pages)

            if total_assets is not None:
                save_extracted_field(session, existing.id, total_assets)

        existing_contract_number = session.scalar(
            select(ExtractedField.id).where(
                ExtractedField.document_id == existing.id,
                ExtractedField.field_name == "contract_number",
            )
        )
        if existing_contract_number is None:
            contract_number = extract_contract_number(pages)
            if contract_number is not None:
                save_extracted_field(session, existing.id, contract_number)
        process_reserve_pdf(session, existing.id, pdf_path)

        session.flush()
        return existing

    pages = extract_pdf_pages(pdf_path, use_ocr=use_ocr)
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
            extraction_method=page["extraction_method"],
        )
        session.add(document_page)

    if extracted is not None:
        save_extracted_field(session, document.id, extracted)
    if total is not None:
        save_extracted_field(session, document.id, total)

    contract_number = extract_contract_number(pages)
    if contract_number is not None:
        save_extracted_field(session, document.id, contract_number)

    total_assets = extract_total_assets(pages)

    if total_assets is not None:
        save_extracted_field(session, document.id, total_assets)

    process_reserve_pdf(session, document.id, pdf_path)

    return document
