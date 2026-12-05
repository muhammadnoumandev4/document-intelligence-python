from pathlib import Path


def test_profile_pdf_reports_page_count_and_text_characters():
    from app.services.pdf_profiler import profile_pdf

    project_root = Path(__file__).resolve().parents[2]
    pdf_path = project_root / "sample_documents" / "sample_invoice.pdf"

    result = profile_pdf(pdf_path)

    assert result["page_count"] == 1
    assert result["pages"][0]["page_number"] == 1
    assert result["pages"][0]["character_count"] > 0
    assert len(result["sha256"]) == 64
    assert result["text_status"] == "text_extracted"

def test_profile_pdf_reports_no_text(tmp_path):
    from pypdf import PdfWriter

    from app.services.pdf_profiler import profile_pdf

    pdf_path = tmp_path / "blank.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.write(pdf_path)

    result = profile_pdf(pdf_path)

    assert result["page_count"] == 1
    assert result["text_status"] == "no_text"
    assert result["pages"][0]["character_count"] == 0

def test_profile_pdf_reports_partial_text(tmp_path):
    from pypdf import PdfReader, PdfWriter

    from app.services.pdf_profiler import profile_pdf

    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    pdf_path = tmp_path / "mixed.pdf"

    reader = PdfReader(sample_path)
    writer = PdfWriter()

    writer.add_page(reader.pages[0])
    writer.add_blank_page(width=612, height=792)
    writer.write(pdf_path)

    result = profile_pdf(pdf_path)

    assert result["page_count"] == 2
    assert result["text_status"] == "partial_text"
    assert result["pages"][0]["character_count"] > 0
    assert result["pages"][1]["character_count"] == 0