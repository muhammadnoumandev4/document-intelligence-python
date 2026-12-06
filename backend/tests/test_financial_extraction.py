def test_extract_total_assets_with_evidence():
    from app.services.financial_extraction import extract_total_assets

    pages = [
        {
            "page_number": 5,
            "text": "Total assets 109,866",
        }
    ]

    result = extract_total_assets(pages)

    assert result is not None
    assert result["field_name"] == "total_assets"
    assert result["raw_value"] == "109,866"
    assert result["normalized_value"] == "109866"
    assert result["page_number"] == 5
    assert result["evidence_snippet"] == "Total assets 109,866"
    assert result["extraction_method"] == "rule"

def test_ingestion_saves_total_assets(tmp_path, monkeypatch):
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.core.database import engine
    from app.models.extracted_field import ExtractedField
    from app.services.ingestion import ingest_pdf

    test_pdf = tmp_path / "balance-sheet.pdf"
    test_pdf.write_bytes(b"balance sheet ingestion test")

    monkeypatch.setattr(
        "app.services.ingestion.extract_pdf_pages",
        lambda path, use_ocr=False: [
            {
                "page_number": 5,
                "text": "BALANCE SHEET\nTotal assets 109,866",
                "extraction_method": "digital",
            }
        ],
    )
    monkeypatch.setattr(
        "app.services.ingestion.process_reserve_pdf",
        lambda session, document_id, pdf_path: None,
    )

    with Session(engine) as session:
        document = ingest_pdf(session, test_pdf)
        ingest_pdf(session, test_pdf)
        session.flush()

        fields = session.scalars(
            select(ExtractedField).where(
                ExtractedField.document_id == document.id,
                ExtractedField.field_name == "total_assets",
            )
        ).all()

        assert len(fields) == 1
        assert fields[0].normalized_value == "109866"
        assert fields[0].page_number == 5
        assert fields[0].evidence_snippet == "Total assets 109,866"

        session.rollback()
    
def test_total_assets_rejects_malformed_amount():
    from app.services.financial_extraction import extract_total_assets

    pages = [
        {
            "page_number": 5,
            "text": "Total assets 12,34",
        }
    ]

    result = extract_total_assets(pages)

    assert result is None

def test_total_assets_keeps_text_source():
    from app.services.financial_extraction import extract_total_assets

    pages = [
        {
            "page_number": 5,
            "text": "Total assets 109,866",
            "extraction_method": "digital",
        }
    ]

    result = extract_total_assets(pages)

    assert result is not None
    assert result["extraction_method"] == "rule"
    assert result["text_source"] == "digital"