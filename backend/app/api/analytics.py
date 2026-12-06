from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.schemas.analytics import InvoiceTotalsResponse
from app.core.database import engine
from app.models.extracted_field import ExtractedField
from app.services.spending_analytics import summarize_invoice_totals


router = APIRouter()


@router.get(
    "/analytics/invoice-totals",
    response_model=InvoiceTotalsResponse,
)
def invoice_totals():
    with Session(engine) as session:
        records = session.scalars(
            select(ExtractedField).where(
                ExtractedField.field_name == "invoice_total"
            )
        ).all()

        fields = [
            {
                "document_id": record.document_id,
                "field_name": record.field_name,
                "normalized_value": record.normalized_value,
            }
            for record in records
        ]

    return summarize_invoice_totals(fields)