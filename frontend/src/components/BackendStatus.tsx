import { useBackendStatus, type BackendStatus as Status } from '../hooks/useBackendStatus'
import { StatusLabel, type Tone } from './StatusLabel'

const LABELS: Record<Status, { text: string; tone: Tone }> = {
  checking: { text: 'Checking…', tone: 'neutral' },
  online: { text: 'Connected', tone: 'ok' },
  'database-unavailable': { text: 'Database unavailable', tone: 'error' },
  offline: { text: 'Unreachable', tone: 'error' },
}

/** Live connection indicator for the FastAPI backend and its PostgreSQL database. */
export function BackendStatus() {
  const { status, check } = useBackendStatus()
  const { text, tone } = LABELS[status]

  return (
    <div className="backend-status" role="status">
      <span className="backend-status__label">Backend</span>
      <StatusLabel tone={tone}>{text}</StatusLabel>
      {(status === 'offline' || status === 'database-unavailable') && (
        <button type="button" className="link-button backend-status__retry" onClick={check}>
          Check again
        </button>
      )}
    </div>
  )
}
