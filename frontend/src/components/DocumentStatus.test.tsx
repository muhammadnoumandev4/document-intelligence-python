import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import type { DocumentSummary } from '../api/types'
import { DocumentStatus } from './DocumentStatus'

const document: DocumentSummary = {
  id: 1,
  filename: 'document.pdf',
  sha256: 'hash',
  text_status: 'text_extracted',
  field_count: 0,
  reserve_component_count: 0,
  needs_review_count: 0,
}

describe('DocumentStatus', () => {
  it('distinguishes extracted text from missing supported fields', () => {
    const html = renderToStaticMarkup(<DocumentStatus document={document} />)
    expect(html).toContain('Text on every page')
    expect(html).toContain('No supported fields or components found')
  })

  it('reports fields, components and results needing review', () => {
    const html = renderToStaticMarkup(
      <DocumentStatus document={{ ...document, text_status: 'partial_text', field_count: 2,
        reserve_component_count: 1, needs_review_count: 2 }} />,
    )
    expect(html).toContain('Some pages without text')
    expect(html).toContain('2 fields')
    expect(html).toContain('1 reserve component')
    expect(html).toContain('Review required: 2')
  })

  it('does not imply extraction was attempted when no pages are stored', () => {
    const html = renderToStaticMarkup(<DocumentStatus document={{ ...document, text_status: null }} />)
    expect(html).toContain('No pages stored')
    expect(html).not.toContain('No supported fields or components found')
  })
})
