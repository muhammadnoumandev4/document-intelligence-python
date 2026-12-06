import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def extract_text_from_image(image_path: Path) -> str:
    result = subprocess.run(
        ["tesseract", str(image_path), "stdout"],
        capture_output=True,
        text=True,
        check=True,
    )

    return result.stdout

def extract_text_from_pdf_page(pdf_path: Path, page_number: int) -> str:
    with TemporaryDirectory() as temp_dir:
        output_path = Path(temp_dir).resolve() / "page"

        subprocess.run(
            [
                "pdftoppm",
                "-f", str(page_number),
                "-l", str(page_number),
                "-r", "200",
                "-singlefile",
                "-png",
                str(pdf_path),
                str(output_path),
            ],
            check=True,
        )

        image_path = output_path.with_suffix(".png")

        return extract_text_from_image(image_path)