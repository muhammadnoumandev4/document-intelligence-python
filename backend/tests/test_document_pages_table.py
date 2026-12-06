from sqlalchemy import inspect

from app.core.database import engine


def test_document_pages_table_exists():
    inspector = inspect(engine)

    assert "document_pages" in inspector.get_table_names()

    columns = {
        column["name"]
        for column in inspector.get_columns("document_pages")
    }

    assert {"document_id", "page_number", "text"}.issubset(columns)

def test_document_pages_has_extraction_method():
    inspector = inspect(engine)

    columns = {
        column["name"]
        for column in inspector.get_columns("document_pages")
    }

    assert "extraction_method" in columns