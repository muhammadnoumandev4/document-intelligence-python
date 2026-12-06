from typing import Literal

from pydantic import BaseModel


class UploadResponse(BaseModel):
    id: int
    filename: str
    text_status: Literal["text_extracted", "partial_text", "no_text"]
    pages_without_text: list[int]
    ai_status: Literal[
        "not_requested", "not_configured", "not_needed", "no_text",
        "extracted", "no_valid_result", "failed",
    ] = "not_requested"
