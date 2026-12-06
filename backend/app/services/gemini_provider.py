import json
import httpx2
from google.genai import errors
from app.services.ai_fallback import AIProviderError
from app.schemas.ai_field import AIField
from app.core.config import settings


def extract_contract_number(pages: list[dict], client) -> dict:
    prompt = (
        "Extract the contract number from the document pages below. "
        "Return the exact value and an exact evidence snippet from the "
        "reported page. Set field_name to contract_number. "
        "If there is no contract number, return empty strings for "
        "raw_value and evidence_snippet, and use page_number 1.\n\n"
        f"Document pages:\n{json.dumps(pages)}"
    )

    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_json_schema": AIField.model_json_schema(),
            },
        )
    except (errors.APIError, httpx2.RequestError, ConnectionError, TimeoutError) as error:
        raise AIProviderError("Gemini request failed") from error

    try:
        return json.loads(response.text)
    except (json.JSONDecodeError, TypeError) as error:
        raise AIProviderError("Gemini returned invalid JSON") from error
