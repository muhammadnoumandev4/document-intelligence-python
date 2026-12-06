from pydantic import BaseModel


class InvoiceTotalsResponse(BaseModel):
    invoice_count: int
    invoice_total: str
    skipped_count: int