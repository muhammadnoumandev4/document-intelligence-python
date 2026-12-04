from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi import APIRouter, HTTPException, UploadFile
from pdfplumber.utils.exceptions import PdfminerException
from sqlalchemy import select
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
router = APIRouter()


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents():
    with Session(engine) as session:
        documents = session.scalars(select(Document)).all()

        return [
            {
                "id": document.id,
                "filename": document.filename,
                "sha256": document.sha256,
            }
            for document in documents
        ]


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
                "review_status": field.review_status,
            }
            for field in fields
        ]


@router.post("/documents/upload", response_model=UploadResponse)
def upload_document(file: UploadFile):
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

        max_size = 5 * 1024 * 1024
        total_size = 0

        with pdf_path.open("wb") as destination:
            while chunk := file.file.read(64 * 1024):
                total_size += len(chunk)

                if total_size > max_size:
                    raise HTTPException(
                        status_code=413,
                        detail="File exceeds the 5 MiB limit",
                    )

                destination.write(chunk)

        with Session(engine) as session:
            try:
                document = ingest_pdf(session, pdf_path)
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
            }
