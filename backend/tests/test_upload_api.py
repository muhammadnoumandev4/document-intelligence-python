from fastapi.testclient import TestClient
from pathlib import Path
from app.main import app


client = TestClient(app)


def test_upload_rejects_non_pdf():
    response = client.post(
        "/documents/upload",
        files={
            "file": ("notes.txt", b"Hello", "text/plain"),
        },
    )

    assert response.status_code == 400

def test_upload_existing_pdf():
    project_root = Path(__file__).resolve().parents[2]
    pdf_path = project_root / "sample_documents" / "sample_invoice.pdf"

    documents = client.get("/documents").json()
    existing = next(
        document
        for document in documents
        if document["filename"] == "sample_invoice.pdf"
    )

    with pdf_path.open("rb") as pdf:
        response = client.post(
            "/documents/upload",
            files={"file": (pdf_path.name, pdf, "application/pdf")},
        )

    assert response.status_code == 200
    assert response.json()["id"] == existing["id"]

def test_upload_rejects_corrupt_pdf():
    with TestClient(app, raise_server_exceptions=False) as test_client:
        response = test_client.post(
            "/documents/upload",
            files={
                "file": (
                    "broken.pdf",
                    b"%PDF-this-is-not-a-valid-pdf",
                    "application/pdf",
                ),
            },
        )

    assert response.status_code == 400
def test_upload_rejects_file_over_5_mb():
    oversized_file = b"%PDF-" + b"x" * (5 * 1024 * 1024)

    response = client.post(
        "/documents/upload",
        files={
            "file": ("large.pdf", oversized_file, "application/pdf"),
        },
    )

    assert response.status_code == 413