# Document Intelligence

A local document-intelligence application for uploading PDFs, extracting text
and selected fields, storing results in PostgreSQL, and searching their source
pages. A React dashboard provides upload, document review, search and a simple
invoice-total summary.

## What it does

- Extracts page text from digital PDFs; optional OCR handles pages without text.
- Uses deterministic rules to identify selected invoice numbers, invoice totals
  and balance-sheet total assets. Parses reserve components from one supported
  table layout.
- Stores document fingerprints, page text, extracted values, source page and
  evidence; results are marked for review.
- Searches extracted fields and page text using PostgreSQL full-text search.
- Identifies duplicate uploads by SHA-256 and reports text and extraction status.

Extraction is format-specific: a successful upload or extracted text does not
guarantee that structured fields will be found. Always check results against the
source document, especially when using OCR.

An optional Gemini fallback can suggest a missing contract number. It is off by
default and requires `GEMINI_API_KEY` in the root `.env`. When selected, the
first five pages containing text are sent to Google if no contract number is
already available. Check document privacy and your Google API billing before use.
Results are validated against page text and marked for review. The feature can
be tested without a key using the fake provider tests; no key is needed for the
rest of the application. Model availability and API access depend on your account.
The model defaults to `gemini-3.5-flash-lite` and can be changed with
`GEMINI_MODEL` in `.env`.

## Requirements

- Python 3.12 and Node.js 22.12 or newer (Node 24 recommended)
- Docker and Docker Compose (`docker compose` or `docker-compose`)
- Optional OCR: Tesseract and Poppler (`tesseract` and `pdftoppm` on `PATH`)

The commands below use `docker-compose`; replace it with `docker compose` if
that is the command available on your machine.

## Run locally

From the project root, create a local configuration file and choose a password:

```bash
cp .env.example .env
```

Keep `.env` private. If it already exists, edit it instead of overwriting it.
`MAX_UPLOAD_MIB` controls the maximum upload size and defaults to 5 MiB. Change
it in `.env` and restart the API to apply a new limit. PostgreSQL credentials
are initialized when the Docker volume is first created; changing the password
in `.env` later does not change an existing database's password.

Start PostgreSQL and wait for it to become healthy:

```bash
docker-compose up -d
docker-compose ps
```

In a terminal, set up and start the backend:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

In another terminal, start the frontend:

```bash
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). The frontend development
server forwards API requests to the backend on port 8000. See
[frontend/README.md](frontend/README.md) for frontend configuration.

## Try it

1. In the dashboard, upload `sample_documents/sample_invoice.pdf`.
2. Open the document to inspect extracted values, page numbers and evidence.
3. Use **Search** to find `Example` in page text or `INV-001` in extracted fields.
4. Open **Analytics** for a summary of extracted invoice totals.

For scanned pages, install the optional OCR tools (on macOS with Homebrew:
`brew install tesseract poppler`) and select OCR during upload. OCR is attempted
only for pages without digital text. Blank pages may also have no text.

You can also use the API from the project root:

```bash
curl -X POST -F 'file=@sample_documents/sample_invoice.pdf' \
  http://127.0.0.1:8000/documents/upload

curl --get --data-urlencode 'q=Example' \
  http://127.0.0.1:8000/search/pages
```

Use the document ID from the upload response with
`GET /documents/{document_id}/fields` or
`GET /documents/{document_id}/reserve-components` to inspect extracted results.

## Tests

Tests require a separate PostgreSQL database named `fixa_test`. From the project
root, create it once (skip this command if it already exists):

```bash
docker-compose exec db sh -c 'createdb -U "$POSTGRES_USER" "${POSTGRES_DB}_test"'
```

This command assumes `POSTGRES_DB=fixa` in `.env`. From `backend`, with the
virtual environment active, migrate the test database and run the tests:

```bash
POSTGRES_DB=fixa_test python -m alembic upgrade head
python -m pytest -q
```

The test setup selects `fixa_test` and seeds the included sample PDF. From
`frontend`, run `npm test`, `npm run lint`, and `npm run build` for frontend
checks.

## Limitations

- Rules and reserve-table parsing support specific formats, not arbitrary PDFs.
  OCR can introduce errors and extracted results require human review.
- The analytics sum extracted invoice totals; it is not verified spending and
  does not check payment status or currency.
- The API stores extracted text and evidence, but does not serve the original
  PDF for preview or download. Review status is currently read-only.
- Sequential duplicates are identified by file hash; concurrent duplicate
  uploads need further handling.
