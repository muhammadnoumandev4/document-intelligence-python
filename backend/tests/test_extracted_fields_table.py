from sqlalchemy import inspect

from app.core.database import engine


def test_extracted_fields_table_preserves_provenance():
    inspector = inspect(engine)

    assert "extracted_fields" in inspector.get_table_names()

    columns = {
        column["name"]
        for column in inspector.get_columns("extracted_fields")
    }

    assert {
        "document_id",
        "field_name",
        "page_number",
        "evidence_snippet",
        "raw_value",
        "normalized_value",
        "extraction_method",
        "review_status",
    }.issubset(columns)

    foreign_keys = inspector.get_foreign_keys("extracted_fields")

    assert any(
        key["constrained_columns"] == ["document_id"]
        and key["referred_table"] == "documents"
        and key["referred_columns"] == ["id"]
        for key in foreign_keys
    )

def test_extracted_fields_has_nullable_text_source():
    inspector = inspect(engine)

    columns = {
        column["name"]: column
        for column in inspector.get_columns("extracted_fields")
    }

    assert "text_source" in columns
    assert columns["text_source"]["nullable"] is True