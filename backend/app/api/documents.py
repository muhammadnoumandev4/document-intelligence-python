from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi import APIRouter, HTTPException, UploadFile
from pdfplumber.utils.exceptions import PdfminerException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.extracted_field import ExtractedField
from app.core.database import engine
from app.models.document import Document
from app.services.ingestion import ingest_pdf
from app.models.document_page import DocumentPage
from app.services.pdf_extraction import classify_pdf_text
from app.schemas.document import DocumentResponse
from app.schemas.extracted_field import ExtractedFieldResponse
from app.schemas.upload import UploadResponse
from app.models.reserve_component import ReserveComponent
from app.schemas.reserve_component import ReserveComponentResponse
from app.schemas.reserve_health import ReserveHealthResponse
from app.core.config import settings
from app.services.ai_fallback import AIProviderError, extract_contract_number_with_fallback
from app.services.gemini_provider import extract_contract_number as gemini_extract_contract_number
from app.services.field_storage import save_extracted_field
from app.services.reserve_health import summarize_reserve_health
router = APIRouter()


@router.get("/configuration/upload")
def upload_configuration():
    return {
        "max_upload_mib": settings.max_upload_mib,
        "max_upload_bytes": settings.max_upload_mib * 1024 * 1024,
    }


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents():
    with Session(engine) as session:
        documents = session.scalars(select(Document)).all()

        page_counts = {
            document_id: (total, with_text)
            for document_id, total, with_text in session.execute(
                select(
                    DocumentPage.document_id,
                    func.count(),
                    func.count().filter(DocumentPage.text.op("~")(r"\S")),
                ).group_by(DocumentPage.document_id)
            )
        }
        field_counts = {
            document_id: (total, needs_review)
            for document_id, total, needs_review in session.execute(
                select(
                    ExtractedField.document_id,
                    func.count(),
                    func.count().filter(ExtractedField.review_status == "needs_review"),
                ).group_by(ExtractedField.document_id)
            )
        }
        component_counts = {
            document_id: (total, needs_review)
            for document_id, total, needs_review in session.execute(
                select(
                    ReserveComponent.document_id,
                    func.count(),
                    func.count().filter(ReserveComponent.review_status == "needs_review"),
                ).group_by(ReserveComponent.document_id)
            )
        }

        results = []
        for document in documents:
            total_pages, pages_with_text = page_counts.get(document.id, (0, 0))
            if not total_pages:
                text_status = None
            elif not pages_with_text:
                text_status = "no_text"
            elif pages_with_text == total_pages:
                text_status = "text_extracted"
            else:
                text_status = "partial_text"

            fields, fields_to_review = field_counts.get(document.id, (0, 0))
            components, components_to_review = component_counts.get(document.id, (0, 0))
            results.append({
                "id": document.id,
                "filename": document.filename,
                "sha256": document.sha256,
                "text_status": text_status,
                "field_count": fields,
                "reserve_component_count": components,
                "needs_review_count": fields_to_review + components_to_review,
            })

        return results


@router.get("/documents/{document_id}/fields", response_model=list[ExtractedFieldResponse])
def list_document_fields(document_id: int):
    with Session(engine) as session:
        document = session.get(Document, document_id)

        if document is None:
            raise HTTPException(status_code=404, detail="Document not found")

        fields = session.scalars(
            select(ExtractedField).where(
                ExtractedField.document_id == document_id
            )
        ).all()

        return [
            {
                "field_name": field.field_name,
                "raw_value": field.raw_value,
                "normalized_value": field.normalized_value,
                "page_number": field.page_number,
                "evidence_snippet": field.evidence_snippet,
                "extraction_method": field.extraction_method,
                "text_source": field.text_source,
                "review_status": field.review_status,
            }
            for field in fields
        ]


@router.post("/documents/upload", response_model=UploadResponse)
def upload_document(file: UploadFile, use_ocr: bool = False, use_ai: bool = False):
    header = file.file.read(5)

    if header != b"%PDF-":
        raise HTTPException(
            status_code=400,
            detail="File is not a PDF",
        )

    file.file.seek(0)

    filename = (file.filename or "upload.pdf").replace("\\", "/").split("/")[-1]
    if filename in ("", ".", ".."):
        filename = "upload.pdf"

    with TemporaryDirectory() as temp_dir:
        pdf_path = Path(temp_dir) / filename

        max_size = settings.max_upload_mib * 1024 * 1024
        total_size = 0

        with pdf_path.open("wb") as destination:
            while chunk := file.file.read(64 * 1024):
                total_size += len(chunk)

                if total_size > max_size:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds the {settings.max_upload_mib} MiB limit",
                    )

                destination.write(chunk)

        with Session(engine) as session:
            try:
                document = ingest_pdf(session, pdf_path, use_ocr=use_ocr)
            except PdfminerException:
                raise HTTPException(
                    status_code=400,
                    detail="PDF could not be read",
                )

            saved_pages = session.scalars(
                select(DocumentPage)
                .where(DocumentPage.document_id == document.id)
                .order_by(DocumentPage.page_number)
            ).all()

            ai_status = "not_requested"
            if use_ai:
                existing_contract = session.scalar(
                    select(ExtractedField.id).where(
                        ExtractedField.document_id == document.id,
                        ExtractedField.field_name == "contract_number",
                    )
                )
                ai_pages = [
                    {"page_number": page.page_number, "text": page.text,
                     "extraction_method": page.extraction_method}
                    for page in saved_pages if page.text.strip()
                ][:5]
                if existing_contract is not None:
                    ai_status = "not_needed"
                elif not ai_pages:
                    ai_status = "no_text"
                elif not settings.gemini_api_key:
                    ai_status = "not_configured"
                else:
                    try:
                        from google import genai
                        client = genai.Client(api_key=settings.gemini_api_key)
                        result = extract_contract_number_with_fallback(
                            ai_pages, lambda source: gemini_extract_contract_number(source, client)
                        )
                        if result is None:
                            ai_status = "no_valid_result"
                        else:
                            save_extracted_field(session, document.id, result)
                            ai_status = "extracted"
                    except AIProviderError:
                        ai_status = "failed"

            pages = [{"text": page.text} for page in saved_pages]
            text_status = classify_pdf_text(pages)

            pages_without_text = [
                page.page_number
                for page in saved_pages
                if not page.text.strip()
            ]

            session.commit()

            return {
                "id": document.id,
                "filename": document.filename,
                "text_status": text_status,
                "pages_without_text": pages_without_text,
                "ai_status": ai_status,
            }

@router.get(
    "/documents/{document_id}/reserve-components",
    response_model=list[ReserveComponentResponse],
)
def list_reserve_components(document_id: int):
    with Session(engine) as session:
        document = session.get(Document, document_id)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found",
            )

        components = session.scalars(
            select(ReserveComponent)
            .where(ReserveComponent.document_id == document_id)
            .order_by(
                ReserveComponent.page_number,
                ReserveComponent.table_number,
                ReserveComponent.table_row_number,
            )
        ).all()

        return [
            {
                "component_id": component.component_id,
                "component_name": component.component_name,
                "current_cost_raw": component.current_cost_raw,
                "current_cost_normalized": str(
                    component.current_cost_normalized
                ),
                "page_number": component.page_number,
                "table_number": component.table_number,
                "table_row_number": component.table_row_number,
                "source_cells": component.source_cells,
                "review_status": component.review_status,
            }
            for component in components
        ]


@router.get(
    "/documents/{document_id}/reserve-health",
    response_model=ReserveHealthResponse,
)
def get_reserve_health(document_id: int):
    with Session(engine) as session:
        document = session.get(Document, document_id)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found",
            )

        components = session.scalars(
            select(ReserveComponent)
            .where(ReserveComponent.document_id == document_id)
            .order_by(
                ReserveComponent.page_number,
                ReserveComponent.table_number,
                ReserveComponent.table_row_number,
            )
        ).all()

        pages = session.scalars(
            select(DocumentPage)
            .where(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number)
        ).all()

        return summarize_reserve_health(
            document_id=document_id,
            components=components,
            pages=pages,
        )
