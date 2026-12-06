from pydantic import BaseModel


class ExtractedFieldResponse(BaseModel):
    field_name: str
    raw_value: str
    normalized_value: str | None
    page_number: int
    evidence_snippet: str
    extraction_method: str
    review_status: str
    text_source: str | None