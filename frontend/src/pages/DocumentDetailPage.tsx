import { Fragment, useState } from 'react'
import { Link, useParams } from 'react-router'
import { api, isNotFoundError } from '../api/client'
import type { ExtractedField, ReserveComponent } from '../api/types'
import { CopyButton } from '../components/CopyButton'
import { EvidenceSlip } from '../components/EvidenceSlip'
import { FileName } from '../components/FileName'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingLines } from '../components/States'
import { ReserveHealthPanel } from '../components/ReserveHealthPanel'
import { ReviewStatus } from '../components/StatusLabel'
import { DocumentStatus } from '../components/DocumentStatus'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { useResource } from '../hooks/useResource'
import { fieldLabel, formatCount, methodLabel, parseDocumentId, textSourceLabel } from '../lib/format'
import { findValueRanges } from '../lib/highlight'
import './DocumentDetailPage.css'

export function DocumentDetailPage() {
  const { documentId } = useParams()
  const id = parseDocumentId(documentId)

  // There is no GET /documents/{id} route, so the name and fingerprint come from the list.
  const documents = useResource('documents', (signal) => api.listDocuments(signal))
  const fields = useResource(id === null ? null : `documents/${id}/fields`, (signal) =>
    api.listFields(id ?? 0, signal),
  )
  const components = useResource(
    id === null ? null : `documents/${id}/reserve-components`,
    (signal) => api.listReserveComponents(id ?? 0, signal),
  )
  const hasComponents = (components.data?.length ?? 0) > 0
  const reserveHealth = useResource(
    id !== null && hasComponents ? `documents/${id}/reserve-health` : null,
    (signal) => api.reserveHealth(id ?? 0, signal),
  )

  const document = documents.data?.find((candidate) => candidate.id === id)
  const notFound =
    id === null ||
    isNotFoundError(fields.error) ||
    isNotFoundError(components.error) ||
    (documents.status === 'success' && document === undefined)

  useDocumentTitle(notFound ? 'Document not found' : (document?.filename ?? 'Document'))

  const backLink = (
    <Link to="/documents" className="back-link">
      <Icon name="arrowLeft" size={16} />
      All documents
    </Link>
  )

  if (notFound) {
    return (
      <>
        <PageHeader before={backLink} title="Document not found" />
        <EmptyState
          framed
          title={id === null ? 'This isn’t a valid document address' : `No document has ID ${id}`}
          action={
            <Link to="/documents" className="btn btn--secondary">
              Go to documents
            </Link>
          }
        >
          It may have been removed from the database, or the link may be wrong.
        </EmptyState>
      </>
    )
  }

  return (
    <>
      <PageHeader
        before={backLink}
        title={document ? <FileName name={document.filename} /> : `Document ${id}`}
      >
        <dl className="doc-meta">
          <div className="doc-meta__item">
            <dt>Document ID</dt>
            <dd>{id}</dd>
          </div>
          <div className="doc-meta__item doc-meta__item--hash">
            <dt>SHA-256 fingerprint</dt>
            <dd>
              {document ? (
                <>
                  <code className="hash hash--full">{document.sha256}</code>
                  <CopyButton value={document.sha256} label="SHA-256 fingerprint" />
                </>
              ) : documents.status === 'error' ? (
                <span className="doc-meta__missing">
                  Couldn’t load.{' '}
                  <button type="button" className="link-button" onClick={documents.reload}>
                    Try again
                  </button>
                </span>
              ) : (
                <span className="doc-meta__missing">Loading…</span>
              )}
            </dd>
          </div>
        </dl>
        <p className="doc-note">
          These values were extracted from the PDF’s text. The API keeps that text and the
          evidence for each value, but doesn’t serve the original file, so there is no PDF preview.
        </p>
      </PageHeader>

      {document && (
        <section className="panel" aria-labelledby="extraction-status-title">
          <div className="panel__header">
            <h2 id="extraction-status-title" className="panel__title">Extraction status</h2>
          </div>
          <div className="extraction-status-detail">
            <DocumentStatus document={document} />
          </div>
        </section>
      )}

      <section className="detail-section" aria-labelledby="fields-title">
        <div className="section-header">
          <h2 id="fields-title" className="section-title">
            Extracted fields
            {fields.data && <span className="count">{fields.data.length}</span>}
          </h2>
          {fields.data && fields.data.length > 0 && (
            <p className="section-note">
              {reviewSummary(fields.data)} Review status is read-only: the API has no endpoint to
              change it.
            </p>
          )}
        </div>

        {fields.status === 'error' ? (
          <ErrorState framed error={fields.error} onRetry={fields.reload} />
        ) : fields.data === undefined ? (
          <LoadingLines framed label="Loading extracted fields" lines={4} />
        ) : fields.data.length === 0 ? (
          <EmptyState compact framed title="No supported fields were found in this document">
            The current rules look for invoice numbers, invoice totals and balance-sheet total
            assets. If some pages had no digital text, uploading the file again with OCR may help.
          </EmptyState>
        ) : (
          <ul className="field-list">
            {fields.data.map((field, index) => (
              <FieldCard key={`${field.field_name}-${field.page_number}-${index}`} field={field} />
            ))}
          </ul>
        )}
      </section>

      {hasComponents && (
        <div className="detail-section">
          {reserveHealth.status === 'error' ? (
            <ErrorState framed error={reserveHealth.error} onRetry={reserveHealth.reload} />
          ) : reserveHealth.data === undefined ? (
            <LoadingLines framed label="Loading reserve funding health" lines={4} />
          ) : (
            <ReserveHealthPanel health={reserveHealth.data} />
          )}
        </div>
      )}

      <section className="detail-section" aria-labelledby="components-title">
        <div className="section-header">
          <h2 id="components-title" className="section-title">
            Reserve components
            {components.data && <span className="count">{components.data.length}</span>}
          </h2>
          {components.data && components.data.length > 0 && (
            <p className="section-note">
              {reviewSummary(components.data)} Costs are shown as written and as normalized; they
              are not added to invoice totals.
            </p>
          )}
        </div>

        {components.status === 'error' ? (
          <ErrorState framed error={components.error} onRetry={components.reload} />
        ) : components.data === undefined ? (
          <LoadingLines framed label="Loading reserve components" lines={4} />
        ) : components.data.length === 0 ? (
          <EmptyState compact framed title="No reserve components were found in this document">
            Components are read from reserve-study tables that use one supported column layout.
          </EmptyState>
        ) : (
          <div className="surface">
            <ReserveComponentsTable components={components.data} />
          </div>
        )}
      </section>
    </>
  )
}

function reviewSummary(items: { review_status: string }[]): string {
  const pending = items.filter((item) => item.review_status === 'needs_review').length
  if (pending === 0) return ''
  if (pending === items.length) return items.length === 1 ? 'It needs review.' : `All ${items.length} need review.`
  return `${pending} of ${items.length} need review.`
}

function FieldCard({ field }: { field: ExtractedField }) {
  const ranges = findValueRanges(field.evidence_snippet, field.raw_value)

  return (
    <li className="field-card">
      <div className="field-card__header">
        <div className="field-card__heading">
          <h3 className="field-card__name">{fieldLabel(field.field_name)}</h3>
          <code className="field-card__key">{field.field_name}</code>
        </div>
        <p className="field-card__review">
          <span className="sr-only">Review status: </span>
          <ReviewStatus status={field.review_status} />
        </p>
      </div>

      <dl className="field-card__facts">
        <div className="field-card__fact">
          <dt>Raw value</dt>
          <dd className="field-card__raw">{field.raw_value}</dd>
        </div>
        <div className="field-card__fact">
          <dt>Normalized value</dt>
          <dd className="field-card__normalized">
            {field.normalized_value ?? <span className="muted">Not normalized</span>}
          </dd>
        </div>
        <div className="field-card__fact">
          <dt>Page</dt>
          <dd>{field.page_number}</dd>
        </div>
        <div className="field-card__fact">
          <dt>Extraction method</dt>
          <dd>{methodLabel(field.extraction_method)}</dd>
        </div>
        <div className="field-card__fact">
          <dt>Text source</dt>
          <dd>{textSourceLabel(field.text_source)}</dd>
        </div>
      </dl>

      <div className="field-card__evidence">
        <p className="field-card__evidence-label">
          Evidence
          {ranges.length === 0 && (
            <span className="muted"> (the raw value isn’t an exact substring of this snippet)</span>
          )}
        </p>
        <EvidenceSlip page={field.page_number} text={field.evidence_snippet} ranges={ranges} />
      </div>
    </li>
  )
}

function rowKey(component: ReserveComponent): string {
  return `${component.page_number}-${component.table_number}-${component.table_row_number}`
}

function ReserveComponentsTable({ components }: { components: ReserveComponent[] }) {
  const [openRows, setOpenRows] = useState<Set<string>>(() => new Set())

  function toggle(key: string) {
    setOpenRows((current) => {
      const next = new Set(current)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }

  return (
    <div className="table-wrap">
      <table className="table components-table">
        <caption className="sr-only">
          {formatCount(components.length, 'reserve component')} extracted from this document
        </caption>
        <thead>
          <tr>
            <th scope="col">ID</th>
            <th scope="col">Component</th>
            <th scope="col" className="num">
              Current cost, as written
            </th>
            <th scope="col" className="num">
              Normalized
            </th>
            <th scope="col" className="num">
              Page
            </th>
            <th scope="col" className="num">
              Table
            </th>
            <th scope="col" className="num">
              Row
            </th>
            <th scope="col">Review status</th>
            <th scope="col">
              <span className="sr-only">Source cells</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {components.map((component) => {
            const key = rowKey(component)
            const isOpen = openRows.has(key)
            const cellsId = `source-cells-${key}`
            return (
              <Fragment key={key}>
                <tr className={isOpen ? 'is-open' : undefined}>
                  <td className="literal">{component.component_id}</td>
                  <td className="components-table__name">{component.component_name}</td>
                  <td className="num literal">{component.current_cost_raw}</td>
                  <td className="num">{component.current_cost_normalized}</td>
                  <td className="num">{component.page_number}</td>
                  <td className="num">{component.table_number}</td>
                  <td className="num">{component.table_row_number}</td>
                  <td>
                    <ReviewStatus status={component.review_status} />
                  </td>
                  <td className="components-table__toggle">
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      aria-expanded={isOpen}
                      aria-controls={cellsId}
                      onClick={() => toggle(key)}
                    >
                      <Icon name="chevronDown" size={16} className={isOpen ? 'is-flipped' : undefined} />
                      {isOpen ? 'Hide cells' : 'Source cells'}
                      <span className="sr-only"> for {component.component_name}</span>
                    </button>
                  </td>
                </tr>
                <tr id={cellsId} className="cells-row" hidden={!isOpen}>
                  <td colSpan={9}>{isOpen && <SourceCells component={component} />}</td>
                </tr>
              </Fragment>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

/** The full table row the component came from, cell by cell. */
function SourceCells({ component }: { component: ReserveComponent }) {
  const extracted = new Set(
    [component.component_id, component.component_name, component.current_cost_raw].map((value) =>
      value.trim(),
    ),
  )

  return (
    <div className="cells">
      <p className="cells__caption">
        Row {component.table_row_number} of table {component.table_number} on page{' '}
        {component.page_number}, cell by cell as extracted. Highlighted cells hold the extracted ID,
        name and cost.
      </p>
      <ol className="cells__list">
        {component.source_cells.map((cell, index) => {
          const isMatch = cell !== null && extracted.has(cell.trim())
          const className = ['cell', isMatch && 'cell--match', cell === null && 'cell--null']
            .filter(Boolean)
            .join(' ')
          return (
            <li key={index} className={className}>
              <span className="cell__index">Cell {index + 1}</span>
              <span className="cell__value">
                {cell === null ? 'null' : cell === '' ? '(blank)' : cell}
              </span>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
