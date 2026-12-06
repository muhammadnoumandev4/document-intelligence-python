import { useMemo } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import { DocumentTable } from '../components/DocumentTable'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingLines } from '../components/States'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { useResource } from '../hooks/useResource'
import { sortByIdDescending } from '../lib/documents'
import { formatDecimal } from '../lib/format'
import './OverviewPage.css'

const PREVIEW_COUNT = 5

const WORKFLOW = [
  { title: 'Upload a PDF', text: 'One file at a time, up to 5 MiB.' },
  { title: 'Extract text and fields', text: 'Rules find supported values. OCR is optional.' },
  { title: 'Review the evidence', text: 'Each value sits next to the text it came from.' },
  { title: 'Search stored data', text: 'Look up extracted fields or full page text.' },
  { title: 'Check invoice totals', text: 'See the sum of extracted invoice totals.' },
]

export function OverviewPage() {
  useDocumentTitle('Overview')
  const documents = useResource('documents', (signal) => api.listDocuments(signal))
  const totals = useResource('invoice-totals', (signal) => api.invoiceTotals(signal))
  const sorted = useMemo(() => sortByIdDescending(documents.data ?? []), [documents.data])

  return (
    <>
      <PageHeader
        title="Overview"
        description="Upload property-management PDFs, check each extracted value against the text it came from, and search what has been stored."
        actions={
          <>
            <Link to="/search" className="btn btn--secondary">
              <Icon name="search" size={16} />
              Search documents
            </Link>
            <Link to="/documents" state={{ focusUpload: true }} className="btn btn--primary">
              <Icon name="upload" size={16} />
              Upload PDF
            </Link>
          </>
        }
      />

      <section className="workflow" aria-labelledby="workflow-title">
        <h2 id="workflow-title" className="sr-only">
          Document workflow
        </h2>
        <ol className="workflow__steps">
          {WORKFLOW.map((step, index) => (
            <li key={step.title} className="workflow__step">
              <span className="workflow__number" aria-hidden="true">
                {index + 1}
              </span>
              <p className="workflow__title">{step.title}</p>
              <p className="workflow__text">{step.text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="ledger" aria-labelledby="ledger-title">
        <h2 id="ledger-title" className="sr-only">
          Summary
        </h2>

        <div className="ledger__group ledger__group--documents">
          <h3 className="ledger__title">Documents</h3>
          {documents.status === 'error' ? (
            <ErrorState compact error={documents.error} onRetry={documents.reload} />
          ) : documents.data === undefined ? (
            <LoadingLines label="Loading document count" lines={2} />
          ) : (
            <>
              <dl className="ledger__stats">
                <div className="ledger__stat">
                  <dt>Stored documents</dt>
                  <dd className="ledger__value">{documents.data.length.toLocaleString('en-US')}</dd>
                </div>
              </dl>
              <p className="ledger__note">
                <Link to="/documents">View documents</Link>
              </p>
            </>
          )}
        </div>

        <div className="ledger__group ledger__group--totals">
          <h3 className="ledger__title">Extracted invoice totals</h3>
          {totals.status === 'error' ? (
            <ErrorState compact error={totals.error} onRetry={totals.reload} />
          ) : totals.data === undefined ? (
            <LoadingLines label="Loading extracted invoice totals" lines={2} />
          ) : totals.data.invoice_count === 0 && totals.data.skipped_count === 0 ? (
            <p className="ledger__empty">
              No invoice totals have been extracted yet. They appear once an uploaded invoice
              contains a total line such as “Total: $1,250.00”.
            </p>
          ) : (
            <>
              <dl className="ledger__stats">
                <div className="ledger__stat">
                  <dt>Sum</dt>
                  <dd className="ledger__value">{formatDecimal(totals.data.invoice_total)}</dd>
                </div>
                <div className="ledger__stat">
                  <dt>Records included</dt>
                  <dd className="ledger__value">{totals.data.invoice_count.toLocaleString('en-US')}</dd>
                </div>
                <div className="ledger__stat">
                  <dt>Records skipped</dt>
                  <dd className="ledger__value">{totals.data.skipped_count.toLocaleString('en-US')}</dd>
                </div>
              </dl>
              <p className="ledger__note">
                A sum of extracted values, including ones that still need review. Payment status
                and currency are not verified. <Link to="/analytics">How it’s calculated</Link>
              </p>
            </>
          )}
        </div>
      </section>

      <section className="panel" aria-labelledby="documents-title">
        <div className="panel__header">
          <div>
            <h2 id="documents-title" className="panel__title">
              Documents
            </h2>
            <p className="panel__note">
              {documents.data && documents.data.length > PREVIEW_COUNT
                ? `The ${PREVIEW_COUNT} highest document IDs. The API doesn’t provide upload dates.`
                : 'Sorted by document ID, highest first. The API doesn’t provide upload dates.'}
            </p>
          </div>
          {documents.data && documents.data.length > PREVIEW_COUNT && (
            <Link to="/documents" className="btn btn--secondary btn--sm">
              View all {documents.data.length}
            </Link>
          )}
        </div>

        {documents.status === 'error' ? (
          <ErrorState error={documents.error} onRetry={documents.reload} />
        ) : documents.data === undefined ? (
          <LoadingLines label="Loading documents" lines={4} />
        ) : documents.data.length === 0 ? (
          <EmptyState
            title="No documents yet"
            action={
              <Link to="/documents" state={{ focusUpload: true }} className="btn btn--primary">
                <Icon name="upload" size={16} />
                Upload PDF
              </Link>
            }
          >
            Upload a PDF to extract its text and supported fields. It will be listed here with its
            ID and fingerprint.
          </EmptyState>
        ) : (
          <DocumentTable
            documents={sorted.slice(0, PREVIEW_COUNT)}
            caption="Documents with the highest IDs"
          />
        )}
      </section>
    </>
  )
}
