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

def test_extract_pdf_pages_uses_ocr_for_page_without_text(monkeypatch):
    from pathlib import Path

    from app.services.pdf_extraction import extract_pdf_pages

    class FakePage:
        def extract_text(self):
            return ""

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
    monkeypatch.setattr(
        "app.services.pdf_extraction.extract_text_from_pdf_page",
        lambda path, page_number: "OCR text",
        raising=False,
    )

    pages = extract_pdf_pages(Path("example.pdf"), use_ocr=True)

    assert pages == [
        {
            "page_number": 1,
            "text": "OCR text",
            "extraction_method": "ocr",
        }
    ]
    assert pages[0]["extraction_method"] == "ocr"

def test_extract_pdf_pages_keeps_digital_text(monkeypatch):
    from pathlib import Path
    from unittest.mock import Mock

    from app.services.pdf_extraction import extract_pdf_pages

    class FakePage:
        def extract_text(self):
            return "Digital text"

    class FakePDF:
        pages = [FakePage()]

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    ocr = Mock(return_value="OCR text")

    monkeypatch.setattr(
        "app.services.pdf_extraction.pdfplumber.open",
        lambda path: FakePDF(),
    )
    monkeypatch.setattr(
        "app.services.pdf_extraction.extract_text_from_pdf_page",
        ocr,
    )

    pages = extract_pdf_pages(Path("example.pdf"), use_ocr=True)

    assert pages == [
        {
            "page_number": 1,
            "text": "Digital text",
            "extraction_method": "digital",
        }
    ]
    ocr.assert_not_called()
    assert pages[0]["extraction_method"] == "digital"