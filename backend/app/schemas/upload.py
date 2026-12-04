from typing import Literal

from pydantic import BaseModel


class UploadResponse(BaseModel):
    id: int
    filename: str
    text_status: Literal["text_extracted", "partial_text", "no_text"]
    pages_without_text: list[int]