from pathlib import Path
from unittest.mock import patch


def test_extract_text_from_image():
    from app.services.ocr import extract_text_from_image

    image_path = Path("/tmp/example.png")

    with patch("app.services.ocr.subprocess.run") as run:
        run.return_value.stdout = "Invoice #106358080"

        result = extract_text_from_image(image_path)

    assert result == "Invoice #106358080"
    run.assert_called_once_with(
        ["tesseract", str(image_path), "stdout"],
        capture_output=True,
        text=True,
        check=True,
    )

def test_extract_text_from_pdf_page():
    from app.services.ocr import extract_text_from_pdf_page

    pdf_path = Path("example.pdf")

    with patch("app.services.ocr.subprocess.run") as run:
        with patch(
            "app.services.ocr.extract_text_from_image",
            return_value="Invoice #106358080",
        ) as extract:
            result = extract_text_from_pdf_page(pdf_path, page_number=2)

    assert result == "Invoice #106358080"

    command = run.call_args.args[0]

    assert command[0] == "pdftoppm"
    assert command[command.index("-f") + 1] == "2"
    assert command[command.index("-l") + 1] == "2"
    assert command[-2] == str(pdf_path)

    extract.assert_called_once()