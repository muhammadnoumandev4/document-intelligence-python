from typing import Literal

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    filename: str
    sha256: str
    text_status: Literal["text_extracted", "partial_text", "no_text"] | None
    field_count: int
    reserve_component_count: int
    needs_review_count: int
