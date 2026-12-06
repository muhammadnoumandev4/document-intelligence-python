import type { ReactNode } from 'react'
import type { TextStatus } from '../api/types'
import { humanize } from '../lib/format'

export type Tone = 'ok' | 'attention' | 'error' | 'neutral'

interface StatusLabelProps {
  tone: Tone
  children: ReactNode
  /** Colour only the dot. For statuses repeated down a list or table. */
  quiet?: boolean
}

/** Coloured dot plus text. Colour is never the only signal: the text always says it too. */
export function StatusLabel({ tone, children, quiet = false }: StatusLabelProps) {
  return (
    <span className={quiet ? `status status--${tone} status--quiet` : `status status--${tone}`}>
      <span className="status__dot" aria-hidden="true" />
      {children}
    </span>
  )
}

/** Review status is read-only: the API exposes it but has no endpoint to change it. */
export function ReviewStatus({ status }: { status: string }) {
  return (
    <StatusLabel quiet tone={status === 'needs_review' ? 'attention' : 'neutral'}>
      {humanize(status)}
    </StatusLabel>
  )
}

const TEXT_STATUS: Record<TextStatus, { label: string; tone: Tone }> = {
  text_extracted: { label: 'Text on every page', tone: 'ok' },
  partial_text: { label: 'Some pages without text', tone: 'attention' },
  no_text: { label: 'No text found', tone: 'attention' },
}

export function TextStatusLabel({ status }: { status: TextStatus }) {
  const { label, tone } = TEXT_STATUS[status] ?? { label: humanize(status), tone: 'neutral' }
  return <StatusLabel tone={tone}>{label}</StatusLabel>
}
