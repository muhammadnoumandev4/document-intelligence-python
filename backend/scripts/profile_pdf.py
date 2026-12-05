import argparse
from pathlib import Path
from pprint import pprint

from app.services.pdf_profiler import profile_pdf


def main():
    parser = argparse.ArgumentParser(
        description="Inspect a PDF and report its text availability."
    )
    parser.add_argument(
        "pdf_path",
        type=Path,
        help="Path to the PDF file",
    )

    args = parser.parse_args()
    result = profile_pdf(args.pdf_path)

    pprint(result)


if __name__ == "__main__":
    main()