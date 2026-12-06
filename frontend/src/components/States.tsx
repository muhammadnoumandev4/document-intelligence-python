import type { ReactNode } from 'react'
import { describeError } from '../lib/errors'
import { Icon, type IconName } from './Icon'

interface EmptyStateProps {
  title: string
  children?: ReactNode
  action?: ReactNode
  icon?: IconName
  compact?: boolean
  /** Draw its own border, for use outside a panel. */
  framed?: boolean
}

function classes(...names: (string | false | undefined)[]): string {
  return names.filter(Boolean).join(' ')
}

/** Shown when a request succeeded but there is nothing to display yet. */
export function EmptyState({
  title,
  children,
  action,
  icon = 'document',
  compact,
  framed,
}: EmptyStateProps) {
  return (
    <div
      className={classes('state state--empty', compact && 'state--compact', framed && 'state--framed')}
    >
      <span className="state__glyph">
        <Icon name={icon} size={compact ? 18 : 22} />
      </span>
      <div className="state__body">
        <p className="state__title">{title}</p>
        {children && <div className="state__text">{children}</div>}
        {action && <div className="state__action">{action}</div>}
      </div>
    </div>
  )
}

interface ErrorStateProps {
  error: unknown
  title?: string
  onRetry?: () => void
  /** Announce immediately to screen readers; use for errors caused by a user action. */
  announce?: boolean
  compact?: boolean
  framed?: boolean
}

/** Explains a failed request and offers a retry. */
export function ErrorState({
  error,
  title = 'Couldn’t load this data',
  onRetry,
  announce = false,
  compact = false,
  framed = false,
}: ErrorStateProps) {
  const { message, hint } = describeError(error)
  return (
    <div
      className={classes('state state--error', compact && 'state--compact', framed && 'state--framed')}
      role={announce ? 'alert' : undefined}
    >
      <span className="state__glyph">
        <Icon name="alert" size={20} />
      </span>
      <div className="state__body">
        <p className="state__title">{title}</p>
        <p className="state__text">{message}</p>
        {hint && <p className="state__hint">{hint}</p>}
        {onRetry && (
          <div className="state__action">
            <button type="button" className="btn btn--secondary btn--sm" onClick={onRetry}>
              <Icon name="refresh" size={16} />
              Try again
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

interface LoadingLinesProps {
  label: string
  lines?: number
  framed?: boolean
}

/** Placeholder lines while content loads. Announced once as a status message. */
export function LoadingLines({ label, lines = 3, framed = false }: LoadingLinesProps) {
  return (
    <div className={classes('skeleton', framed && 'skeleton--framed')} role="status" aria-label={label}>
      {Array.from({ length: lines }, (_, index) => (
        <span key={index} className="skeleton__line" />
      ))}
    </div>
  )
}
