from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    filename: str
    sha256: str