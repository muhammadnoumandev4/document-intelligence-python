from sqlalchemy import inspect

from app.core.database import engine


def test_documents_table_exists():
    inspector = inspect(engine)

    assert "documents" in inspector.get_table_names()