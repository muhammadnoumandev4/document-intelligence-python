import { Link } from 'react-router'
import { api } from '../api/client'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingLines } from '../components/States'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { useResource } from '../hooks/useResource'
import { formatCount, formatDecimal } from '../lib/format'
import './AnalyticsPage.css'

export function AnalyticsPage() {
  useDocumentTitle('Analytics')
  const totals = useResource('invoice-totals', (signal) => api.invoiceTotals(signal))
  const data = totals.data

  return (
    <>
      <PageHeader
        title="Analytics"
        description="A summary the backend computes from extracted invoice-total fields. It reports what was extracted from documents, not what was paid."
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
