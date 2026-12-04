from pathlib import Path

import pdfplumber


def extract_pdf_pages(pdf_path: Path) -> list[dict]:
    pages = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            pages.append({
                "page_number": page_number,
                "text": (page.extract_text() or "").replace("\x00", ""),
            })

    return pages

def classify_pdf_text(pages: list[dict]) -> str:
    page_has_text = [bool(page["text"].strip()) for page in pages]

    if not any(page_has_text):
        return "no_text"

    if all(page_has_text):
        return "text_extracted"

    return "partial_text"