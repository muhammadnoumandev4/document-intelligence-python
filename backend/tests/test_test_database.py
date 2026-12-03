from sqlalchemy import text

from app.core.database import engine


def test_tests_use_separate_database():
    with engine.connect() as connection:
        database = connection.scalar(text("SELECT current_database()"))

    assert database == "fixa_test"