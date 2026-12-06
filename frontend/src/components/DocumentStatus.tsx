import type { DocumentSummary } from '../api/types'
import { formatCount } from '../lib/format'
import { StatusLabel, TextStatusLabel } from './StatusLabel'

export function DocumentStatus({ document }: { document: DocumentSummary }) {
  const resultCount = document.field_count + document.reserve_component_count

  return (
    <div className="document-status">
      <div>
        <span className="document-status__label">Text: </span>
        {document.text_status
          ? <TextStatusLabel status={document.text_status} />
          : <StatusLabel tone="neutral">No pages stored</StatusLabel>}
      </div>
      <div>
        {formatCount(document.field_count, 'field')}, {' '}
        {formatCount(document.reserve_component_count, 'reserve component')}
      </div>
      {resultCount === 0 && document.text_status !== null && document.text_status !== 'no_text' && (
        <div>No supported fields or components found</div>
      )}
      {resultCount === 0 && (document.text_status === null || document.text_status === 'no_text') && (
        <div>No fields or components extracted</div>
      )}
      {document.needs_review_count > 0 && (
        <div><StatusLabel quiet tone="attention">Review required: {document.needs_review_count}</StatusLabel></div>
      )}
      {resultCount > 0 && document.needs_review_count === 0 && (
        <div>No results marked needs review</div>
      )}
    </div>
  )
}
