def test_ai_fallback_validates_provider_response():
    from app.services.ai_fallback import extract_with_ai

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
        }
    ]

    def fake_provider(input_pages):
        return {
            "field_name": "contract_number",
            "raw_value": "2024-26",
            "page_number": 1,
            "evidence_snippet": "Contract No. 2024-26",
        }

    result = extract_with_ai(pages, fake_provider)

    assert result is not None
    assert result["raw_value"] == "2024-26"

def test_ai_fallback_reports_provider_failure():
    import pytest

    from app.services.ai_fallback import (
        AIProviderError,
        extract_with_ai,
    )

    pages = [{"page_number": 1, "text": "Contract No. 2024-26"}]

    def failing_provider(input_pages):
        raise ConnectionError("Provider unavailable")

    with pytest.raises(AIProviderError):
        extract_with_ai(pages, failing_provider)


def test_contract_rule_prevents_provider_call():
    from app.services.ai_fallback import extract_contract_number_with_fallback

    def provider(pages):
        raise AssertionError("Provider should not be called")

    result = extract_contract_number_with_fallback(
        [{"page_number": 1, "text": "Contract No. 2024-26"}], provider
    )
    assert result["raw_value"] == "2024-26"
    assert result["extraction_method"] == "rule"


def test_contract_fallback_validates_provider_result():
    from app.services.ai_fallback import extract_contract_number_with_fallback

    pages = [{"page_number": 1, "text": "Agreement reference: C-123"}]
    def provider(input_pages):
        return {"field_name": "contract_number", "raw_value": "C-123", "page_number": 1,
                "evidence_snippet": "Agreement reference: C-123"}

    result = extract_contract_number_with_fallback(pages, provider)
    assert result["raw_value"] == "C-123"
    assert result["extraction_method"] == "gemini"


def test_contract_fallback_rejects_unexpected_field_name():
    from app.services.ai_fallback import extract_contract_number_with_fallback

    pages = [{"page_number": 1, "text": "Agreement reference: C-123"}]
    def provider(input_pages):
        return {"field_name": "invoice_total", "raw_value": "C-123", "page_number": 1,
                "evidence_snippet": "Agreement reference: C-123"}

    assert extract_contract_number_with_fallback(pages, provider) is None
