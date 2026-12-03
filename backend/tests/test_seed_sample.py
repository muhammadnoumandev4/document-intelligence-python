from pathlib import Path
from uuid import uuid4

from pypdf import PdfReader, PdfWriter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.document import Document
from app.services.file_hash import hash_file


def test_seed_sample_pdf(tmp_path):
    from conftest import seed_sample_pdf

    project_root = Path(__file__).resolve().parents[2]
    sample_path = project_root / "sample_documents" / "sample_invoice.pdf"
    test_pdf = tmp_path / "sample_for_seed_test.pdf"

    writer = PdfWriter()
    writer.append_pages_from_reader(PdfReader(sample_path))
    writer.add_metadata({"/TestRun": uuid4().hex})
    writer.write(test_pdf)

    with Session(engine) as session:
        seed_sample_pdf(session, test_pdf)

        document = session.scalar(
            select(Document).where(Document.sha256 == hash_file(test_pdf))
        )

        assert document is not None
        assert document.filename == test_pdf.name

        session.rollback()