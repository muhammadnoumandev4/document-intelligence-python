import { useCallback, useEffect, useRef, useState } from 'react'
import { isAbortError } from '../api/client'

export type ResourceStatus = 'idle' | 'loading' | 'success' | 'error'

export interface Resource<T> {
  status: ResourceStatus
  data: T | undefined
  error: unknown
  /** True while a reload is running and the previous data is still shown. */
  isRefreshing: boolean
  /** Fetch again with the same key. */
  reload: () => void
}

interface State<T> {
  key: string | null
  status: ResourceStatus
  data: T | undefined
  error: unknown
}

/**
 * Load data for a component and track loading, success and error states.
 *
 * `key` identifies what is being loaded (e.g. "documents/40/fields"). When it
 * changes, the hook fetches again; pass null to load nothing. Requests that are
 * no longer needed (key changed, component unmounted) are cancelled.
 */
export function useResource<T>(
  key: string | null,
  load: (signal: AbortSignal) => Promise<T>,
): Resource<T> {
  const [state, setState] = useState<State<T>>({
    key: null,
    status: 'idle',
    data: undefined,
    error: null,
  })
  const [reloadCount, setReloadCount] = useState(0)

  // Always call the latest `load` without making it an effect dependency.
  const loadRef = useRef(load)
  useEffect(() => {
    loadRef.current = load
  })

  useEffect(() => {
    if (key === null) return

    const controller = new AbortController()
    loadRef.current(controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setState({ key, status: 'success', data, error: null })
      },
      (error: unknown) => {
        if (controller.signal.aborted || isAbortError(error)) return
        setState((previous) => ({
          key,
          status: 'error',
          data: previous.key === key ? previous.data : undefined,
          error,
        }))
      },
    )

    return () => controller.abort()
  }, [key, reloadCount])

  const reload = useCallback(() => {
    setState((previous) => ({ ...previous, status: 'loading', error: null }))
    setReloadCount((count) => count + 1)
  }, [])

  if (key === null) {
    return { status: 'idle', data: undefined, error: null, isRefreshing: false, reload }
  }

  // Results for a different key are never shown; until the new request settles, it's loading.
  if (state.key !== key) {
    return { status: 'loading', data: undefined, error: null, isRefreshing: false, reload }
  }

  return {
    status: state.status,
    data: state.data,
    error: state.error,
    isRefreshing: state.status === 'loading' && state.data !== undefined,
    reload,
  }
}
