from fastapi import APIRouter, Query
from sqlalchemy import text

from app.core.database import engine


router = APIRouter()


@router.get("/search")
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

@router.get("/search/pages")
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