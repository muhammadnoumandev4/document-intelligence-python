import pytest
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
        "text_source": None,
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

def test_invoice_number_in_date_and_invoice_columns():
    from app.services.field_extraction import extract_invoice_number

    text = (
        "Date Invoice #\n"
        "Example Town, VT 00000\n"
        "555.555.5555 10/7/2022 1061"
    )
    pages = [{"page_number": 1, "text": text}]

    result = extract_invoice_number(pages)

    assert result is not None
    assert result["raw_value"] == "1061"
    assert result["normalized_value"] == "1061"
    assert result["page_number"] == 1
    assert result["evidence_snippet"] == text


@pytest.mark.parametrize(
    "text",
    [
        "Date Invoice #\n10/7/2022",
        "Date Invoice #\n10/7/2022 1061 $20.00",
        "10/7/2022 1061",
    ],
)
def test_invoice_number_rule_does_not_guess(text):
    from app.services.field_extraction import extract_invoice_number

    pages = [{"page_number": 1, "text": text}]

    assert extract_invoice_number(pages) is None

def test_invoice_number_after_vendor_name():
    from app.services.field_extraction import extract_invoice_number

    pages = [
        {
            "page_number": 1,
            "text": (
                "Anderson Mechanical HVAC, LLC "
                "Invoice Number: I230425585"
            ),
        }
    ]

    result = extract_invoice_number(pages)

    assert result is not None
    assert result["raw_value"] == "I230425585"
    assert result["page_number"] == 1
    assert result["evidence_snippet"] == pages[0]["text"]

def test_invoice_number_in_ocr_sentence():
    from app.services.field_extraction import extract_invoice_number

    line = (
        "SECTION 1. The attached Invoice #106358080 "
        "dated February 19, 2025 from MPE"
    )

    pages = [
        {
            "page_number": 1,
            "text": line,
            "extraction_method": "ocr",
        }
    ]

    result = extract_invoice_number(pages)

    assert result is not None
    assert result["raw_value"] == "106358080"
    assert result["page_number"] == 1
    assert result["evidence_snippet"] == line

def test_invoice_number_keeps_ocr_text_source():
    from app.services.field_extraction import extract_invoice_number

    pages = [
        {
            "page_number": 1,
            "text": "Invoice Number: INV-001",
            "extraction_method": "ocr",
        }
    ]

    result = extract_invoice_number(pages)

    assert result is not None
    assert result["raw_value"] == "INV-001"
    assert result["extraction_method"] == "rule"
    assert result["text_source"] == "ocr"

def test_extract_contract_number_with_evidence():
    from app.services.field_extraction import extract_contract_number

    pages = [
        {
            "page_number": 1,
            "text": "Contract No. 2024-26",
        }
    ]

    result = extract_contract_number(pages)

    assert result is not None
    assert result["field_name"] == "contract_number"
    assert result["raw_value"] == "2024-26"
    assert result["page_number"] == 1
    assert result["evidence_snippet"] == "Contract No. 2024-26"
    assert result["extraction_method"] == "rule"

def test_contract_number_rule_does_not_guess():
    from app.services.field_extraction import extract_contract_number

    lines = [
        "Invoice No. 2024-26",
        "Contract No.",
        "Previous Contract No. 2024-26",
    ]

    for line in lines:
        pages = [{"page_number": 1, "text": line}]

        result = extract_contract_number(pages)

        assert result is None