from collections.abc import Callable

from app.services.ai_response import prepare_ai_field
from app.services.field_extraction import extract_contract_number


class AIProviderError(Exception):
    pass


def extract_with_ai(
    pages: list[dict],
    provider: Callable[[list[dict]], dict],
) -> dict | None:
    try:
        response = provider(pages)
    except ConnectionError as error:
        raise AIProviderError("AI provider connection failed") from error

    return prepare_ai_field(pages, response)


def extract_contract_number_with_fallback(
    pages: list[dict],
    provider: Callable[[list[dict]], dict] | None = None,
) -> dict | None:
    result = extract_contract_number(pages)
    if result is not None or provider is None:
        return result

    result = extract_with_ai(pages, provider)
    if result is None or result["field_name"] != "contract_number":
        return None
    return result
