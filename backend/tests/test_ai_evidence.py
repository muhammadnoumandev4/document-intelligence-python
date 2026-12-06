def test_ai_evidence_must_exist_on_the_reported_page():
    from app.services.ai_validation import validate_ai_field

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
        }
    ]

    result = {
        "field_name": "contract_number",
        "raw_value": "2024-26",
        "page_number": 1,
        "evidence_snippet": "Contract No. 2024-26",
    }

    assert validate_ai_field(pages, result) is True


def test_ai_evidence_is_rejected_when_not_in_page_text():
    from app.services.ai_validation import validate_ai_field

    pages = [{"page_number": 1, "text": "Contract No. 2024-26"}]
    result = {
        "field_name": "contract_number",
        "raw_value": "9999",
        "page_number": 1,
        "evidence_snippet": "Contract No. 9999",
    }

    assert validate_ai_field(pages, result) is False

def test_ai_value_must_appear_in_evidence():
    from app.services.ai_validation import validate_ai_field

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
        }
    ]

    result = {
        "field_name": "contract_number",
        "raw_value": "9999",
        "page_number": 1,
        "evidence_snippet": "Contract No. 2024-26",
    }

    assert validate_ai_field(pages, result) is False

def test_ai_evidence_is_rejected_for_wrong_page():
    from app.services.ai_validation import validate_ai_field

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
        },
        {
            "page_number": 2,
            "text": "Payment terms",
        },
    ]

    result = {
        "field_name": "contract_number",
        "raw_value": "2024-26",
        "page_number": 2,
        "evidence_snippet": "Contract No. 2024-26",
    }

    assert validate_ai_field(pages, result) is False
