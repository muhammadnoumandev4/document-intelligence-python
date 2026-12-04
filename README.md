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
- Extract a sample invoice number and total using deterministic rules.
- Store the document, page text, extracted field and evidence.
- Search extracted fields and document pages.
- Identify sequential duplicate uploads by file hash.

## Current limitations

- The invoice rule is a practice example, not a confirmed assessment requirement.
- Scanned PDFs requiring OCR are not supported yet.
- Tests require PostgreSQL, the test database, migrations, and the sample PDF.
- Concurrent duplicate uploads need further handling.

## API usage

With the API running, upload the sample PDF. Run this command from the
`backend` directory in a second terminal:

```bash
curl -X POST \
  -F "file=@../sample_documents/sample_invoice.pdf" \
  http://127.0.0.1:8000/documents/upload
```

The upload response includes the document ID, filename, and text status:

```json
{
  "id": 5,
  "filename": "sample_invoice.pdf",
  "text_status": "text_extracted",
  "pages_without_text": []
}
```

The ID may differ. `text_status` can be:

- `text_extracted`: every page has some extractable text.
- `partial_text`: some pages have text and others do not.
- `no_text`: no pages have extractable text.

`pages_without_text` lists the page numbers where no text was extracted.
A page without text may be blank or scanned; this status does not distinguish
between them. OCR is not implemented.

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

Then run the tests:

```bash
python -m pytest -q
```

Pytest selects `fixa_test` and ingests the sample PDF automatically through
`tests/conftest.py`. The test database and migrations must already exist.
The sample record remains in the test database after the run.
