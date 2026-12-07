import os
from pathlib import Path

import pytest


os.environ["POSTGRES_DB"] = "fixa_test"

from sqlalchemy.orm import Session

from app.core.database import engine
from app.services.ingestion import ingest_pdf


def seed_sample_pdf(session: Session, pdf_path: Path):
    return ingest_pdf(session, pdf_path)


@pytest.fixture(scope="session", autouse=True)
def prepare_sample_document():
    if engine.url.database != "fixa_test":
        raise RuntimeError("Tests must use the fixa_test database")

    project_root = Path(__file__).resolve().parents[2]
    pdf_path = project_root / "sample_documents" / "sample_invoice.pdf"

    with Session(engine) as session:
        seed_sample_pdf(session, pdf_path)
        session.commit()


@pytest.fixture
def sample_reserve_pdf() -> Path:
    return Path(__file__).resolve().parents[2] / "sample_documents" / "sample_reserve_study.pdf"
