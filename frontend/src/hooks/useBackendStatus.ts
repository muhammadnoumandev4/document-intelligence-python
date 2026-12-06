import { useCallback, useEffect, useState } from 'react'
import { api, isAbortError } from '../api/client'

export type BackendStatus = 'checking' | 'online' | 'database-unavailable' | 'offline'

/**
 * Check whether FastAPI (GET /health) and its database (GET /health/database)
 * respond. Runs on mount, when `check()` is called, and when the tab regains focus.
 */
export function useBackendStatus(): { status: BackendStatus; check: () => void } {
  const [status, setStatus] = useState<BackendStatus>('checking')
  const [checkCount, setCheckCount] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function run() {
      try {
        await api.health(controller.signal)
      } catch (error) {
        if (!isAbortError(error)) setStatus('offline')
        return
      }
      try {
        await api.databaseHealth(controller.signal)
        setStatus('online')
      } catch (error) {
        if (!isAbortError(error)) setStatus('database-unavailable')
      }
    }

    void run()
    return () => controller.abort()
  }, [checkCount])

  const check = useCallback(() => {
    setStatus('checking')
    setCheckCount((count) => count + 1)
  }, [])

  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState === 'visible') setCheckCount((count) => count + 1)
    }
    document.addEventListener('visibilitychange', onVisible)
    return () => document.removeEventListener('visibilitychange', onVisible)
  }, [])

  return { status, check }
}
