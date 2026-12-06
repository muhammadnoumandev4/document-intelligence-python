def test_gemini_provider_returns_response_from_client():
    from app.services.gemini_provider import extract_contract_number

    class FakeResponse:
        text = """
        {
            "field_name": "contract_number",
            "raw_value": "2024-26",
            "page_number": 1,
            "evidence_snippet": "Contract No. 2024-26"
        }
        """

    class FakeModels:
        def generate_content(self, **kwargs):
            return FakeResponse()

    class FakeClient:
        models = FakeModels()

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
        }
    ]

    result = extract_contract_number(pages, FakeClient())

    assert result["field_name"] == "contract_number"
    assert result["raw_value"] == "2024-26"

def test_gemini_provider_rejects_invalid_json():
    import pytest

    from app.services.ai_fallback import AIProviderError
    from app.services.gemini_provider import extract_contract_number

    class FakeResponse:
        text = "This is not JSON"

    class FakeModels:
        def generate_content(self, **kwargs):
            return FakeResponse()

    class FakeClient:
        models = FakeModels()

    pages = [{"page_number": 1, "text": "Contract No. 2024-26"}]

    with pytest.raises(AIProviderError):
        extract_contract_number(pages, FakeClient())

def test_gemini_response_passes_through_evidence_validation():
    from app.services.ai_fallback import extract_with_ai
    from app.services.gemini_provider import extract_contract_number

    class FakeResponse:
        text = """
        {
            "field_name": "contract_number",
            "raw_value": "2024-26",
            "page_number": 1,
            "evidence_snippet": "Contract No. 2024-26"
        }
        """

    class FakeModels:
        def generate_content(self, **kwargs):
            return FakeResponse()

    class FakeClient:
        models = FakeModels()

    pages = [{"page_number": 1, "text": "Contract No. 2024-26"}]

    def provider(input_pages):
        return extract_contract_number(input_pages, FakeClient())

    result = extract_with_ai(pages, provider)

    assert result is not None
    assert result["raw_value"] == "2024-26"
    assert result["extraction_method"] == "gemini"


def test_gemini_provider_wraps_network_errors():
    import httpx2
    import pytest
    from app.services.ai_fallback import AIProviderError
    from app.services.gemini_provider import extract_contract_number

    class FakeModels:
        def generate_content(self, **kwargs):
            raise httpx2.ConnectError("network unavailable")

    class FakeClient:
        models = FakeModels()

    with pytest.raises(AIProviderError):
        extract_contract_number([{"page_number": 1, "text": "Example"}], FakeClient())


def test_gemini_provider_uses_configured_model(monkeypatch):
    from app.core.config import settings
    from app.services.gemini_provider import extract_contract_number
    monkeypatch.setattr(settings, "gemini_model", "test-model")
    received = []
    class FakeModels:
        def generate_content(self, **kwargs):
            received.append(kwargs["model"])
            return type("Response", (), {"text": "{}"})()
    class FakeClient:
        models = FakeModels()
    extract_contract_number([{"page_number": 1, "text": "Example"}], FakeClient())
    assert received == ["test-model"]
