def test_prepare_ai_field_returns_validated_field():
    from app.services.ai_response import prepare_ai_field

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
        }
    ]

    response = {
        "field_name": "contract_number",
        "raw_value": "2024-26",
        "page_number": 1,
        "evidence_snippet": "Contract No. 2024-26",
    }

    result = prepare_ai_field(pages, response)

    assert result is not None
    assert result["raw_value"] == "2024-26"
    assert result["extraction_method"] == "gemini"

def test_prepare_ai_field_rejects_unsupported_evidence():
    from app.services.ai_response import prepare_ai_field

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
        }
    ]

    response = {
        "field_name": "contract_number",
        "raw_value": "9999",
        "page_number": 1,
        "evidence_snippet": "Contract No. 9999",
    }

    result = prepare_ai_field(pages, response)

    assert result is None