# FiXA Document Intelligence — Practice MVP

A small Python practice project for extracting information from digital PDFs,
storing document data in PostgreSQL, and searching it through an API.

This is a practice project. The real assessment PDFs and required fields have
not yet been provided.

## Requirements

- Python 3.12
- Docker Desktop
- Docker Compose

## Setup

Run these commands from the project root.

For a new setup, create a local settings file:

```bash
cp .env.example .env
```

Edit `.env` and choose a local PostgreSQL password. Do not commit this file.
If you already have a working `.env`, keep it instead of overwriting it.

Start PostgreSQL:

```bash
docker-compose up -d
docker-compose ps
```

Wait until the database status is healthy.

Create the Python environment and install dependencies:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Apply database migrations:

```bash
python -m alembic upgrade head
```

Start the API:

```bash
python -m uvicorn app.main:app --reload
```

Open the API documentation at http://127.0.0.1:8000/docs.

## Current functionality

- Upload a digital PDF and extract its page text.
- Extract a sample invoice number using a deterministic rule.
- Store the document, page text, extracted field and evidence.
- Search extracted fields and document pages.
- Identify sequential duplicate uploads by file hash.

## Current limitations

- The invoice rule is a practice example, not a confirmed assessment requirement.
- Scanned PDFs requiring OCR are not supported yet.
- Some tests depend on PostgreSQL and the sample PDF being ingested.
- Concurrent duplicate uploads need further handling.

## API usage

With the API running, upload the sample PDF. Run this command from the
`backend` directory in a second terminal:

```bash
curl -X POST \
  -F "file=@../sample_documents/sample_invoice.pdf" \
  http://127.0.0.1:8000/documents/upload
```

The response includes the document ID. Use that ID to view its extracted fields:

```bash
curl http://127.0.0.1:8000/documents
curl http://127.0.0.1:8000/documents/ID/fields
```

Replace `ID` with the ID returned by the API.

Search extracted fields:

```bash
curl --get --data-urlencode "q=INV-001" \
  http://127.0.0.1:8000/search
```

Search full page text:

```bash
curl --get --data-urlencode "q=Example Roofing" \
  http://127.0.0.1:8000/search/pages
```

## Tests

Tests use a separate PostgreSQL database named `fixa_test`. The normal
application continues to use the database configured in `.env`.

For a new setup, create the test database once from the project root:

```bash
docker-compose exec db sh -c 'createdb -U "$POSTGRES_USER" "${POSTGRES_DB}_test"'
```

From the `backend` directory, apply migrations to the test database:

```bash
POSTGRES_DB=fixa_test python -m alembic upgrade head
```

Some tests currently expect the sample PDF to be present in the test database.
Seed it from the `backend` directory:

```bash
POSTGRES_DB=fixa_test python - <<'PY'
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import engine
from app.services.ingestion import ingest_pdf

with Session(engine) as session:
    database = session.scalar(text("SELECT current_database()"))
    if database != "fixa_test":
        raise RuntimeError(f"Expected fixa_test, got {database}")

    ingest_pdf(session, Path("../sample_documents/sample_invoice.pdf"))
    session.commit()
PY
```

Then run the tests from `backend`:

```bash
python -m pytest -q
```

Pytest selects `fixa_test` through `tests/conftest.py`. The test database,
migrations and sample data must be set up before running the suite.