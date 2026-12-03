def test_extract_invoice_number_with_evidence():
    from app.services.field_extraction import extract_invoice_number

    pages = [
        {
            "page_number": 1,
            "text": "Invoice Number: INV-001\nVendor: Example Roofing",
        }
    ]

    result = extract_invoice_number(pages)

    assert result == {
        "field_name": "invoice_number",
        "raw_value": "INV-001",
        "normalized_value": "INV-001",
        "page_number": 1,
        "evidence_snippet": "Invoice Number: INV-001",
        "extraction_method": "rule",
    }

def test_invoice_number_on_second_page():
    from app.services.field_extraction import extract_invoice_number

    pages = [
        {"page_number": 1, "text": "Cover page"},
        {"page_number": 2, "text": "Invoice Number: INV-002"},
    ]

    result = extract_invoice_number(pages)

    assert result["raw_value"] == "INV-002"
    assert result["page_number"] == 2


def test_returns_none_when_invoice_number_is_missing():
    from app.services.field_extraction import extract_invoice_number

    pages = [
        {"page_number": 1, "text": "Vendor: Example Roofing"},
    ]

    result = extract_invoice_number(pages)

    assert result is None
