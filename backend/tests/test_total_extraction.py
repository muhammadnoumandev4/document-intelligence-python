def test_extract_total_with_evidence():
    from app.services.field_extraction import extract_invoice_total

    pages = [
        {
            "page_number": 1,
            "text": "Vendor: Example Roofing\nTotal: $1,250.00",
        }
    ]

    result = extract_invoice_total(pages)

    assert result == {
        "field_name": "invoice_total",
        "raw_value": "$1,250.00",
        "normalized_value": "1250.00",
        "page_number": 1,
        "evidence_snippet": "Total: $1,250.00",
        "extraction_method": "rule",
    }

