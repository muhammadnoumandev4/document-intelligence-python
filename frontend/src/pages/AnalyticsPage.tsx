import { useState } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/PageHeader'
import { ReserveHealthPanel } from '../components/ReserveHealthPanel'
import { EmptyState, ErrorState, LoadingLines } from '../components/States'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { useResource } from '../hooks/useResource'
import { sortByIdDescending } from '../lib/documents'
import { formatCount, formatDecimal } from '../lib/format'
import './AnalyticsPage.css'

export function AnalyticsPage() {
  useDocumentTitle('Analytics')
  const totals = useResource('invoice-totals', (signal) => api.invoiceTotals(signal))
  const documents = useResource('documents', (signal) => api.listDocuments(signal))
  const data = totals.data

  const reserveStudies = sortByIdDescending(
    (documents.data ?? []).filter((doc) => doc.reserve_component_count > 0),
  )
  const [selectedStudyId, setSelectedStudyId] = useState<number | null>(null)
  const activeStudy =
    reserveStudies.find((study) => study.id === selectedStudyId) ?? reserveStudies[0] ?? null

  const reserveHealth = useResource(
    activeStudy ? `documents/${activeStudy.id}/reserve-health` : null,
    (signal) => api.reserveHealth(activeStudy?.id ?? 0, signal),
  )

  return (
    <>
      <PageHeader
        title="Analytics"
        description="Summaries computed from extracted fields and reserve schedules. Invoice totals and per-study reserve health are always kept separate."
      />

      <section className="panel totals" aria-labelledby="totals-title">
        <div className="panel__header">
          <div>
            <h2 id="totals-title" className="panel__title">
              Extracted invoice totals
            </h2>
            <p className="panel__note">
              Source: <code className="endpoint">GET /analytics/invoice-totals</code>
            </p>
          </div>
          <button
            type="button"
            className="btn btn--secondary btn--sm"
            onClick={totals.reload}
            disabled={totals.status === 'loading'}
          >
            <Icon name="refresh" size={16} />
            {totals.isRefreshing ? 'Refreshing…' : 'Refresh'}
          </button>
        </div>

        {totals.status === 'error' ? (
          <ErrorState error={totals.error} onRetry={totals.reload} />
        ) : data === undefined ? (
          <LoadingLines label="Loading extracted invoice totals" lines={3} />
        ) : data.invoice_count === 0 && data.skipped_count === 0 ? (
          <EmptyState
            icon="sum"
            title="No invoice totals extracted yet"
            action={
              <Link to="/documents" state={{ focusUpload: true }} className="btn btn--primary">
                <Icon name="upload" size={16} />
                Upload PDF
              </Link>
            }
          >
            Upload an invoice PDF. A total is extracted when the text contains a line such as
            “Total: $1,250.00” or “Invoice Amount $1,250.00”.
          </EmptyState>
        ) : (
          <div className="totals__body">
            <div className="totals__figure">
              <p className="totals__label">Sum of extracted invoice totals</p>
              <p className="totals__value">{formatDecimal(data.invoice_total)}</p>
              <p className="totals__caption">
                Shown without a currency symbol because the currency isn’t verified.
              </p>
            </div>
            <dl className="totals__stats">
              <div className="totals__stat">
                <dt>Records included</dt>
                <dd className="totals__stat-value">{data.invoice_count.toLocaleString('en-US')}</dd>
                <dd className="totals__stat-note">Added into the sum</dd>
              </div>
              <div className="totals__stat">
                <dt>Records skipped</dt>
                <dd className="totals__stat-value">{data.skipped_count.toLocaleString('en-US')}</dd>
                <dd className="totals__stat-note">Left out by the backend, see below</dd>
              </div>
            </dl>
            {data.invoice_count === 0 && (
              <p className="totals__warning">
                <Icon name="alert" size={16} />
                All {formatCount(data.skipped_count, 'invoice-total record')} were skipped, so the
                sum is 0.00.
              </p>
            )}
          </div>
        )}
      </section>

      <section className="reserve-studies" aria-labelledby="reserve-studies-title">
        <div className="panel">
          <div className="panel__header">
            <div>
              <h2 id="reserve-studies-title" className="panel__title">
                Reserve study health (per document)
              </h2>
              <p className="panel__note">
                Evaluates one uploaded reserve study at a time against its own summary pages and
                component rows. Separate documents are never merged together.
              </p>
            </div>
            {activeStudy && (
              <div className="reserve-studies__controls">
                {reserveStudies.length > 1 && (
                  <label className="reserve-studies__select-label">
                    <span className="sr-only">Select reserve study</span>
                    <select
                      className="reserve-studies__select"
                      value={activeStudy.id}
                      onChange={(event) => setSelectedStudyId(Number(event.target.value))}
                    >
                      {reserveStudies.map((study) => (
                        <option key={study.id} value={study.id}>
                          {study.filename} ({study.reserve_component_count} components)
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                <Link to={`/documents/${activeStudy.id}`} className="btn btn--secondary btn--sm">
                  Open document
                </Link>
              </div>
            )}
          </div>

          {documents.status === 'error' ? (
            <ErrorState error={documents.error} onRetry={documents.reload} />
          ) : documents.data === undefined ? (
            <LoadingLines label="Loading reserve studies" lines={3} />
          ) : reserveStudies.length === 0 ? (
            <EmptyState
              icon="document"
              title="No reserve studies uploaded yet"
              action={
                <Link to="/documents" state={{ focusUpload: true }} className="btn btn--primary">
                  <Icon name="upload" size={16} />
                  Upload reserve study
                </Link>
              }
            >
              Upload a reserve study PDF with a supported component funding schedule to inspect its
              percent funded status, contribution gap, and 5-year replacement window.
            </EmptyState>
          ) : reserveStudies.length === 1 && activeStudy ? (
            <p className="reserve-studies__single">
              Showing <strong>{activeStudy.filename}</strong> (
              {formatCount(activeStudy.reserve_component_count, 'extracted component')}).
            </p>
          ) : null}
        </div>

        {activeStudy && (
          reserveHealth.status === 'error' ? (
            <ErrorState framed error={reserveHealth.error} onRetry={reserveHealth.reload} />
          ) : reserveHealth.data === undefined ? (
            <LoadingLines framed label="Loading reserve funding health" lines={4} />
          ) : (
            <ReserveHealthPanel
              key={reserveHealth.data.document_id}
              health={reserveHealth.data}
              headingId="analytics-reserve-health-title"
            />
          )
        )}
      </section>

      <section className="panel" aria-labelledby="method-title">
        <div className="panel__header">
          <h2 id="method-title" className="panel__title">
            What the figure includes
          </h2>
        </div>
        <dl className="definitions">
          <div className="definitions__item">
            <dt>Included</dt>
            <dd>
              Each document’s <code>invoice_total</code> field, when the document has exactly one
              and its normalized value is a valid number.
            </dd>
          </div>
          <div className="definitions__item">
            <dt>Skipped</dt>
            <dd>
              Fields from documents that have more than one <code>invoice_total</code>, and values
              that are missing or not numeric.
            </dd>
          </div>
          <div className="definitions__item">
            <dt>Not verified</dt>
            <dd>
              Payment status, currency and review status. Values still marked “Needs review” are
              included.
            </dd>
          </div>
          <div className="definitions__item">
            <dt>Kept separate</dt>
            <dd>
              Reserve component costs and balance-sheet total assets measure different things, so
              they are never added to this figure.
            </dd>
          </div>
        </dl>
      </section>
    </>
  )
}
