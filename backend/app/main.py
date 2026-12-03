
from fastapi import FastAPI, HTTPException, Query
from sqlalchemy import text
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.extracted_field import ExtractedField

from app.models.document import Document
# Import function from another Python module
from app.services.hello import get_welcome_message
from app.core.database import engine


app = FastAPI(
    title="FiXA Document Intelligence",
    description="Property Management Document Processing API",
    version="1.0.0"
)


@app.get("/")
def root():

    return {
        "message": get_welcome_message()
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }

@app.get("/health/database")
def database_health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {"status": "healthy"}

@app.get("/documents")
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

@app.get("/documents/{document_id}/fields")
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

@app.get("/search")
def search_fields(q: str = Query(min_length=1, max_length=200)):
    query = text("""
        SELECT
            document_id,
            field_name,
            raw_value,
            page_number,
            evidence_snippet
        FROM extracted_fields
        WHERE to_tsvector(
            'simple',
            raw_value || ' ' || evidence_snippet
        ) @@ plainto_tsquery('simple', :search_term)
    """)

    with engine.connect() as connection:
        rows = connection.execute(query, {"search_term": q}).mappings().all()

    return [dict(row) for row in rows]

@app.get("/search/pages")
def search_pages(q: str = Query(min_length=1, max_length=200)):
    query = text("""
        SELECT document_id, page_number, text
        FROM document_pages
        WHERE to_tsvector('simple', text)
              @@ plainto_tsquery('simple', :search_term)
        ORDER BY document_id, page_number
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            {"search_term": q},
        ).mappings().all()

    return [dict(row) for row in rows]