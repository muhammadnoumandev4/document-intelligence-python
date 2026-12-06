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

def test_invoice_total_in_attached_invoice_sentence():
    from app.services.field_extraction import extract_invoice_total

    text = (
        "SECTION 1. The attached Invoice #162768 dated January 14, 2025\n"
        "for repairs in the amount of $771.72, is approved."
    )

    pages = [
        {
            "page_number": 1,
            "text": text,
            "extraction_method": "ocr",
        }
    ]

    result = extract_invoice_total(pages)

    assert result is not None
    assert result["raw_value"] == "$771.72"
    assert result["normalized_value"] == "771.72"
    assert result["page_number"] == 1
    assert result["evidence_snippet"] == text
    assert result["text_source"] == "ocr"

def test_amount_without_invoice_context_is_not_extracted():
    from app.services.field_extraction import extract_invoice_total

    pages = [
        {
            "page_number": 1,
            "text": "Repairs in the amount of $771.72 were approved.",
        }
    ]

    assert extract_invoice_total(pages) is None


def test_attached_invoice_with_multiple_amounts_is_not_guessed():
    from app.services.field_extraction import extract_invoice_total

    pages = [
        {
            "page_number": 1,
            "text": (
                "The attached Invoice #162768\n"
                "in the amount of $771.72 and $200.00 is approved."
            ),
        }
    ]

    assert extract_invoice_total(pages) is None


def test_does_not_use_amount_from_separate_sentence():
    from app.services.field_extraction import extract_invoice_total

    pages = [
        {
            "page_number": 1,
            "text": (
                "The attached Invoice #162768 dated January 14, 2025.\n"
                "The annual budget is in the amount of $5,000.00."
            ),
        }
    ]

    assert extract_invoice_total(pages) is None
