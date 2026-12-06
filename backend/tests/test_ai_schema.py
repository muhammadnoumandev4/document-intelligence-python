def test_ai_field_schema_accepts_valid_response():
    from app.schemas.ai_field import AIField

    result = AIField(
        field_name="contract_number",
        raw_value="2024-26",
        page_number=1,
        evidence_snippet="Contract No. 2024-26",
    )

    assert result.field_name == "contract_number"
    assert result.page_number == 1

def test_ai_field_schema_rejects_page_zero():
    import pytest
    from pydantic import ValidationError

    from app.schemas.ai_field import AIField

    with pytest.raises(ValidationError):
        AIField(
            field_name="contract_number",
            raw_value="2024-26",
            page_number=0,
            evidence_snippet="Contract No. 2024-26",
        )