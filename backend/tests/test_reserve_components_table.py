from sqlalchemy import inspect

from app.core.database import engine


def test_reserve_components_table_preserves_source():
    inspector = inspect(engine)

    assert "reserve_components" in inspector.get_table_names()

    columns = {
        column["name"]
        for column in inspector.get_columns("reserve_components")
    }

    assert {
        "document_id",
        "page_number",
        "table_number",
        "table_row_number",
        "component_id",
        "component_name",
        "current_cost_raw",
        "current_cost_normalized",
        "source_cells",
        "review_status",
    }.issubset(columns)

    foreign_keys = inspector.get_foreign_keys("reserve_components")

    assert any(
        key["constrained_columns"] == ["document_id"]
        and key["referred_table"] == "documents"
        and key["referred_columns"] == ["id"]
        for key in foreign_keys
    )