from sqlalchemy.orm import Session

from app.models.extracted_field import ExtractedField


def save_extracted_field(
    session: Session,
    document_id: int,
    extracted: dict,
) -> ExtractedField:
    field = ExtractedField(
        document_id=document_id,
        field_name=extracted["field_name"],
        page_number=extracted["page_number"],
        evidence_snippet=extracted["evidence_snippet"],
        raw_value=extracted["raw_value"],
        normalized_value=extracted["normalized_value"],
        extraction_method=extracted["extraction_method"],
        review_status="needs_review",
        text_source=extracted.get("text_source")
    )

    session.add(field)
    session.flush()

    return field