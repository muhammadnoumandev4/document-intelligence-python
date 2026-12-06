import pytest

@pytest.mark.parametrize(
    "line",
    [
        "Subtotal: $1,250.00",
        "Total: $12,34.00",
        "Total: €1,250.00",
    ],
)
def test_total_rule_does_not_guess_unsupported_formats(line):
    from app.services.field_extraction import extract_invoice_total

    pages = [{"page_number": 1, "text": line}]

    result = extract_invoice_total(pages)

    assert result is None
    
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
        "text_source": None,
    }

def test_extract_total_on_line_after_label():
    from app.services.field_extraction import extract_invoice_total

    pages = [
        {
            "page_number": 1,
            "text": "Total\n$3,360.25\nPayments/Credits",
        }
    ]

    result = extract_invoice_total(pages)

    assert result is not None
    assert result["raw_value"] == "$3,360.25"
    assert result["normalized_value"] == "3360.25"
    assert result["page_number"] == 1
    assert result["evidence_snippet"] == "Total\n$3,360.25"

def test_extract_invoice_amount_with_space_after_dollar():
    from app.services.field_extraction import extract_invoice_total

    pages = [
        {
            "page_number": 2,
            "text": "Invoice Amount $ 3,401.71",
        }
    ]

    result = extract_invoice_total(pages)

    assert result is not None
    assert result["raw_value"] == "$ 3,401.71"
    assert result["normalized_value"] == "3401.71"
    assert result["page_number"] == 2
    assert result["evidence_snippet"] == "Invoice Amount $ 3,401.71"

def test_invoice_total_keeps_text_source():
    from app.services.field_extraction import extract_invoice_total

    pages = [
        {
            "page_number": 1,
            "text": "Total: $1,250.00",
            "extraction_method": "ocr",
        }
    ]

    result = extract_invoice_total(pages)

    assert result is not None
    assert result["extraction_method"] == "rule"
    assert result["text_source"] == "ocr"