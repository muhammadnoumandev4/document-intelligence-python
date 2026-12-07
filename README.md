# Document Intelligence

Upload a property-management PDF, search its contents and trace an extracted
amount back to the page or table row it came from. The React dashboard runs
locally with a Python API and PostgreSQL. Both sample PDFs can be processed
without an API key.

**[Watch the narrated demo (2:45)](https://drive.google.com/file/d/1Ze8MsGSF4lrs5vgGbQSrrPA_kfIfgetQ/view?usp=sharing)** · [Run locally](#run-locally) · [Try the samples](#try-the-samples)

The video shows invoice evidence at **1:00**, reserve tables at **1:23** and
search at **1:36**. The optional Gemini response at **2:09** is simulated in
the recording.

## What you can extract

| Document | Supported output | Evidence available for review |
| --- | --- | --- |
| Invoice | Invoice number and total in supported formats | Raw and normalized values, page number and matching lines |
| Balance sheet | Total assets on a supported “Total assets” line | Reported amount and source line |
| Contract | Contract number from a recognized label, with an optional Gemini fallback | Exact value, source passage, page and extraction method |
| Reserve study | Component ID, name and current cost from one supported table layout | Original cells, page, table and row numbers |

The dashboard reports **text availability** and **extracted field and component
counts** separately. A contract can have searchable text on every page and zero
recognized fields. Extracted results start with the status `needs_review`.

## Run locally

You'll need Python 3.12, Node.js 22.12 or newer, and Docker with Compose. The
commands below use a macOS or Linux shell. If your installation uses
`docker compose`, use that spelling wherever you see `docker-compose`.

**1. Start PostgreSQL.** From the root of a fresh clone, copy the example
configuration. If you already have a local `.env`, edit that file directly.

```bash
cp -n .env.example .env
```

Set `POSTGRES_PASSWORD` in `.env` before starting the database for the first
time. Compose runs PostgreSQL 16 on `127.0.0.1:5432` and keeps its data in a
named volume. Wait for the `db` service to show `healthy`.

```bash
docker-compose up -d
docker-compose ps
```

**2. Start the API.** From the repository root, install the Python dependencies,
apply the database migrations and start FastAPI. Leave this terminal running.

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

**3. Start the dashboard.** Open a second terminal at the repository root.

```bash
cd frontend
npm ci
npm run dev
```

Open the dashboard at [localhost:5173](http://localhost:5173). To explore the
endpoints directly, open the [interactive API docs](http://127.0.0.1:8000/docs).

## Try the samples

1. **Upload an invoice.** Choose [the sample invoice](sample_documents/sample_invoice.pdf) in the dashboard and open its document details. On page 1, the invoice number is `INV-001`. The total has raw value `$1,250.00`, normalized value `1250.00` and evidence `Total: $1,250.00`.
2. **Try both search modes.** Search for `INV-001` under **Extracted fields** to find the invoice number. Search for `Roofing` under **Page text** to find the vendor line on the same page. This also works for words that have no extraction rule.
3. **Check a reserve estimate.** Upload the [Alder Court sample reserve study](sample_documents/sample_reserve_study.pdf), a fictional two-page study created for this project. Open component `101`, **Courtyard paving**. Its current cost is `$48,000`, and the evidence is on PDF page 2, table 1, row 2. Two lift pumps share ID `205` and appear as separate rows.

The video uses a larger study. To reproduce that example, download the [University Glen reserve study from its publisher](https://universityglen.csuci.edu/wp-content/uploads/2025/06/Townhouse-Reserve-Study-Level-2-FINAL.pdf) and upload it locally. Component `106`, **Tile Roof - Replace**, is on PDF page 10, table 1, row 4.

To try the invoice from a terminal, run these commands from the repository root.

```bash
curl -fsS -F 'file=@sample_documents/sample_invoice.pdf' \
  http://127.0.0.1:8000/documents/upload

curl -fsSG --data-urlencode 'q=INV-001' http://127.0.0.1:8000/search
curl -fsSG --data-urlencode 'q=Roofing' http://127.0.0.1:8000/search/pages
```

## How it works

- **Ingestion.** FastAPI checks the PDF signature and enforces a 5 MiB upload limit, configurable with `MAX_UPLOAD_MIB`. A SHA-256 fingerprint identifies the document. A repeat upload reuses its ID and can fill missing results, for example when retried with OCR. Simultaneous uploads of identical files remain a known limitation.
- **Extraction and storage.** pdfplumber reads page text and tables. Python rules extract supported fields. SQLAlchemy stores documents, pages, fields and reserve components in PostgreSQL. The database preserves the evidence and extraction method. The app removes the temporary upload after processing, so keep the original PDF for comparison.
- **Search.** PostgreSQL full-text search matches terms against either field values and their evidence or the stored page text. Page search uses a GIN index and includes text recovered by OCR.
- **Analytics.** The dashboard sums normalized invoice totals using decimal arithmetic. It skips invalid amounts and documents with multiple total fields, and reports the skipped field count. Payment status and currency are unverified, and the sum can include values awaiting review. Review status is currently read-only.

### Optional extraction settings

**OCR for scanned pages.** Install Poppler and Tesseract (`brew install poppler tesseract` on macOS), then select OCR during upload. Only pages with empty digital text go through OCR. A blank page can still yield no text. To inspect a file before upload, run the profiler from `backend/` with the virtual environment active.

```bash
python -m scripts.profile_pdf ../sample_documents/sample_invoice.pdf
```

**Gemini for a missing contract number.** Set `GEMINI_API_KEY` in the root
`.env`, restart the API and select the AI option for that upload. When the rule
misses and no contract number is already stored, the app sends Google the
text of the first five nonempty pages (or fewer if the document has fewer).
It accepts a suggestion only if the quoted evidence appears on the reported
page and contains the proposed value.
The saved field is marked `needs_review`. `GEMINI_MODEL` overrides the model
configured in [backend settings](backend/app/core/config.py). Use this option
only with documents you can send to the provider.

## Tests

[GitHub Actions](https://github.com/muhammadnoumandev4/document-intelligence-python/actions/workflows/ci.yml) runs the backend suite against a freshly migrated PostgreSQL 16 database and checks frontend tests, lint and the production build on pushes and pull requests.

The backend suite uses a dedicated PostgreSQL database named `fixa_test` and
seeds the sample invoice. With PostgreSQL running, create the test database
**once** from the repository root.

```bash
docker-compose exec db sh -c 'createdb -U "$POSTGRES_USER" fixa_test'
```

In a terminal at the repository root, migrate that database and run pytest.
The Gemini tests use a fake provider and run without a key.

```bash
cd backend
source .venv/bin/activate
POSTGRES_DB=fixa_test python -m alembic upgrade head
python -m pytest -q
```

From `frontend/`, run the UI tests, lint and production build.

```bash
npm test
npm run lint
npm run build
```

For implementation details, start with the [extraction services](backend/app/services),
[API routes](backend/app/api), [database migrations](backend/alembic/versions)
or [frontend guide](frontend/README.md).
