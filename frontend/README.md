# Document Intelligence — Frontend

A React + TypeScript + Vite interface for the FastAPI backend in
`../backend`. It covers the whole workflow: upload a PDF, review the extracted
values next to their source evidence, search stored fields and page text, and
check the sum of extracted invoice totals.

## Requirements

- Node.js 22.12 or newer (Node 24 LTS recommended)
- The backend running locally (see the root `README.md`): PostgreSQL via
  `docker-compose up -d`, then `python -m uvicorn app.main:app --reload` from
  `backend/`

## Run it

From this `frontend` folder:

```bash
npm install
npm run dev
```

Open http://localhost:5173. The sidebar shows **Backend: Connected** when the
API and its database respond.

## Scripts

| Command             | What it does                                                   |
| ------------------- | -------------------------------------------------------------- |
| `npm run dev`       | Development server with hot reload and the API proxy           |
| `npm run build`     | Type-check, then build static files into `dist/`               |
| `npm run preview`   | Serve the built `dist/` locally, with the same API proxy       |
| `npm run typecheck` | TypeScript checks only                                         |
| `npm run lint`      | Lint with oxlint                                               |
| `npm test`          | Unit tests for the formatting, highlighting and error helpers  |

## How it talks to the backend

The browser never calls `http://127.0.0.1:8000` directly. Every request goes to
a path under `/api` on the frontend's own origin, for example `/api/documents`.
The Vite server forwards those requests to FastAPI and strips the prefix, so
FastAPI receives `/documents`. Because the browser only ever talks to one
origin, the backend needs no CORS configuration.

```
Browser ──GET /api/documents──▶ Vite dev server ──GET /documents──▶ FastAPI ──▶ PostgreSQL
```

If FastAPI isn't running, the proxy answers with a marked 502 response and the
app shows “Could not reach the backend” instead of a generic error.

All requests live in `src/api/client.ts`, and the response types in
`src/api/types.ts` mirror the Pydantic schemas in `backend/app/schemas/`. If a
schema changes, update the matching interface there.

## Configuration

Both settings are optional. Copy `.env.example` to `.env.local` to change them.

| Variable            | Default                 | Purpose                                                    |
| ------------------- | ----------------------- | ---------------------------------------------------------- |
| `VITE_API_BASE_URL` | `/api`                  | Prefix the browser uses for API calls                      |
| `VITE_PROXY_TARGET` | `http://127.0.0.1:8000` | Where the dev and preview servers forward `/api` requests  |

For a deployment, `npm run build` produces static files in `dist/`. Either serve
them behind a web server that forwards `/api/*` to FastAPI (stripping `/api`),
or set `VITE_API_BASE_URL` to the API's full URL before building, which
requires enabling CORS on the backend. The server must also return
`index.html` for unknown paths so links such as `/documents/12` work.

## Project structure

```
src/
  main.tsx              Entry point: fonts, global styles, router
  App.tsx               URL → page mapping
  api/
    client.ts           fetch/XHR wrapper, ApiError, one function per endpoint
    types.ts            Response types matching the backend schemas
  hooks/
    useResource.ts      Loading / success / error state for one request
    useBackendStatus.ts Health check behind the sidebar indicator
  components/           Layout, upload panel, document table, evidence slip, states
  pages/                Overview, Documents, Document detail, Search, Analytics
  lib/                  Pure helpers (formatting, highlighting, file checks) with tests
  styles/               Design tokens, base styles, shared UI classes
```

## What the interface does and doesn't claim

- **Documents** are listed by ID, highest first. The API has no upload dates,
  so none are shown.
- **Uploads** are checked in the browser first (PDF signature and configured size limit)
  and sent as `multipart/form-data` in a field named `file`. OCR adds
  `?use_ocr=true`. Uploading a file whose SHA-256 is already stored returns the
  existing document, and the UI says so.
- **Pages without text** may be scanned or blank; the UI doesn't guess which.
- **Review status** is shown but read-only, because the API has no endpoint to
  change it.
- **Extracted invoice totals** are a sum of extracted values, not verified
  spending: payment status, currency and review status are not checked, and
  reserve component costs and balance-sheet total assets are never added in.
- **Highlighting** in evidence and search results is presentation only. Which
  records match is decided by the backend's PostgreSQL full-text search
  (whole words, every word required).
- **No PDF preview or download**: the API stores extracted text and evidence,
  not a retrievable copy of the file.
