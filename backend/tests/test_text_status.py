import pytest


@pytest.mark.parametrize(
    ("pages", "expected"),
    [
        ([], "no_text"),
        ([{"page_number": 1, "text": "   "}], "no_text"),
        (
            [{"page_number": 1, "text": "Invoice Number: INV-001"}],
            "text_extracted",
        ),
    ],
)
def test_classify_pdf_text(pages, expected):
    from app.services.pdf_extraction import classify_pdf_text

    assert classify_pdf_text(pages) == expected

def test_classify_pdf_with_some_empty_pages():
    from app.services.pdf_extraction import classify_pdf_text

    pages = [
        {"page_number": 1, "text": "Invoice Number: INV-001"},
        {"page_number": 2, "text": ""},
    ]

    assert classify_pdf_text(pages) == "partial_text"