from pydantic import BaseModel, Field


class AIField(BaseModel):
    field_name: str
    raw_value: str
    page_number: int = Field(ge=1)
    evidence_snippet: str