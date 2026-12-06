import type { ReactNode } from 'react'
import type { TextRange } from '../lib/highlight'

interface HighlightedTextProps {
  text: string
  ranges: TextRange[]
}

/** Render text with the given ranges wrapped in <mark>. Ranges must be sorted and non-overlapping. */
export function HighlightedText({ text, ranges }: HighlightedTextProps) {
  if (ranges.length === 0) return <>{text}</>

  const parts: ReactNode[] = []
  let cursor = 0
  ranges.forEach((range, index) => {
    if (range.start > cursor) parts.push(text.slice(cursor, range.start))
    parts.push(<mark key={index}>{text.slice(range.start, range.end)}</mark>)
    cursor = range.end
  })
  if (cursor < text.length) parts.push(text.slice(cursor))

  return <>{parts}</>
}

interface EvidenceSlipProps {
  page: number
  text: string
  ranges: TextRange[]
  clippedStart?: boolean
  clippedEnd?: boolean
}

/**
 * Verbatim text from a document page, shown as a slip with a page tab.
 * Highlighted ranges show where the extracted value (or search term) appears.
 */
export function EvidenceSlip({ page, text, ranges, clippedStart, clippedEnd }: EvidenceSlipProps) {
  return (
    <figure className="slip">
      <figcaption className="slip__tab">
        <span className="sr-only">Source text, </span>
        Page {page}
      </figcaption>
      <pre className="slip__text">
        {clippedStart && <span className="slip__clip">…</span>}
        <HighlightedText text={text} ranges={ranges} />
        {clippedEnd && <span className="slip__clip">…</span>}
      </pre>
    </figure>
  )
}
