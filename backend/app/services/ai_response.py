from pydantic import ValidationError

from app.schemas.ai_field import AIField
from app.services.ai_validation import validate_ai_field


def prepare_ai_field(pages: list[dict], response: dict) -> dict | None:
    try:
        field = AIField.model_validate(response)
    except ValidationError:
        return None

    result = field.model_dump()

    if not validate_ai_field(pages, result):
        return None

    result["normalized_value"] = result["raw_value"]
    result["extraction_method"] = "gemini"
    result["text_source"] = next(
        (page.get("extraction_method") for page in pages
         if page["page_number"] == result["page_number"]),
        None,
    )

    return result
