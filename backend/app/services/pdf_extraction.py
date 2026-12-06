from pathlib import Path

import pdfplumber

from app.services.ocr import extract_text_from_pdf_page


def extract_pdf_pages(
    pdf_path: Path,
    use_ocr: bool = False,
) -> list[dict]:
    pages = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            extraction_method = "digital"

            if use_ocr and not text.strip():
                text = extract_text_from_pdf_page(pdf_path, page_number)
                extraction_method = "ocr"

            pages.append(
                {
                    "page_number": page_number,
                    "text": text.replace("\x00", ""),
                    "extraction_method": extraction_method,
                }
            )

    return pages


def classify_pdf_text(pages: list[dict]) -> str:
    page_has_text = [bool(page["text"].strip()) for page in pages]

    if not any(page_has_text):
        return "no_text"

    if all(page_has_text):
        return "text_extracted"

    return "partial_text"