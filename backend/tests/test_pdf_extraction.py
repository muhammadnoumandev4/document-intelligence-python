from pathlib import Path


def test_extract_pdf_pages():
    from app.services.pdf_extraction import extract_pdf_pages

    project_root = Path(__file__).resolve().parents[2]
    pdf_path = project_root / "sample_documents" / "sample_invoice.pdf"

    pages = extract_pdf_pages(pdf_path)

    assert len(pages) == 1
    assert pages[0]["page_number"] == 1
    assert "Invoice Number: INV-001" in pages[0]["text"]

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

def test_extract_pdf_pages_removes_null_characters(monkeypatch):
    from app.services.pdf_extraction import extract_pdf_pages

    class FakePage:
        def extract_text(self):
            return "Hello\x00World"

    class FakePDF:
        pages = [FakePage()]

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(
        "app.services.pdf_extraction.pdfplumber.open",
        lambda path: FakePDF(),
    )

    pages = extract_pdf_pages("example.pdf")

    assert pages[0]["text"] == "HelloWorld"