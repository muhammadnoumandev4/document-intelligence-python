from pathlib import Path

from app.services.file_hash import hash_file
from app.services.pdf_extraction import classify_pdf_text, extract_pdf_pages


def profile_pdf(pdf_path: Path) -> dict:
    pages = extract_pdf_pages(pdf_path)

    page_details = []

    for page in pages:
        page_details.append(
            {
                "page_number": page["page_number"],
                "character_count": len(page["text"].strip()),
            }
        )

    return {
        "sha256": hash_file(pdf_path),
        "page_count": len(pages),
        "text_status": classify_pdf_text(pages),
        "pages": page_details,
    }