from sqlalchemy import text

from app.core.database import engine


def test_page_search_index_exists():
    query = text("""
        SELECT indexdef
        FROM pg_indexes
        WHERE schemaname = current_schema()
          AND tablename = 'document_pages'
          AND indexname = 'ix_document_pages_text_search'
    """)

    with engine.connect() as connection:
        index_definition = connection.execute(query).scalar_one_or_none()

    assert index_definition is not None
    assert "USING gin" in index_definition