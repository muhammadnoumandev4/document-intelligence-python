/**
 * The only module that talks to the FastAPI backend.
 *
 * Every function returns typed data (see ./types.ts) or throws an ApiError
 * that says what went wrong in a way the UI can show to a person.
 */
import type {
  DocumentSummary,
  ExtractedField,
  FieldSearchResult,
  HealthResponse,
  InvoiceTotals,
  PageSearchResult,
  ReserveComponent,
  ReserveHealth,
  UploadConfiguration,
  UploadResult,
} from './types'

/**
 * Prefix for every API call. The default "/api" is forwarded to FastAPI by the
 * Vite dev server (see vite.config.ts); set VITE_API_BASE_URL to change it.
 */
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '/api').replace(/\/+$/, '')

/** Set by the dev proxy when FastAPI can't be reached. Keep in sync with vite.config.ts. */
export const PROXY_ERROR_HEADER = 'x-document-proxy-error'

const DEFAULT_TIMEOUT_MS = 20_000

export type ApiErrorKind =
  /** The backend could not be reached at all. */
  | 'unavailable'
  /** The backend did not answer in time. */
  | 'timeout'
  /** The backend answered with an error status (4xx or 5xx). */
  | 'http'
  /** The backend answered, but not with the JSON we expected. */
  | 'invalid-response'

export class ApiError extends Error {
  readonly kind: ApiErrorKind
  readonly status: number | null
  /** The backend's own message (FastAPI's "detail" field), when it sent one. */
  readonly detail: string | null

  constructor(
    kind: ApiErrorKind,
    message: string,
    options: { status?: number | null; detail?: string | null } = {},
  ) {
    super(message)
    this.name = 'ApiError'
    this.kind = kind
    this.status = options.status ?? null
    this.detail = options.detail ?? null
  }
}

/** True when a request was cancelled on purpose (e.g. the page unmounted). */
export function isAbortError(error: unknown): boolean {
  return (
    typeof error === 'object' &&
    error !== null &&
    (error as { name?: unknown }).name === 'AbortError'
  )
}

export function isNotFoundError(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404
}

/**
 * Read FastAPI's error body. HTTPException sends {"detail": "..."}; request
 * validation errors send {"detail": [{"msg": "...", ...}]}; an unhandled server
 * error sends the plain text "Internal Server Error".
 */
export function parseErrorDetail(body: string): string | null {
  const text = body.trim()
  if (!text) return null

  try {
    const detail = (JSON.parse(text) as { detail?: unknown } | null)?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => (item as { msg?: unknown } | null)?.msg)
        .filter((message): message is string => typeof message === 'string')
      return messages.length > 0 ? messages.join('; ') : null
    }
    return null
  } catch {
    // Plain text is shown only if it is short and not an HTML error page.
    return text.length <= 200 && !text.startsWith('<') ? text : null
  }
}

function unavailableError(detail: string | null = null, status: number | null = null): ApiError {
  const where = /^https?:\/\//.test(API_BASE_URL) ? ` at ${API_BASE_URL}` : ''
  return new ApiError('unavailable', detail ?? `Could not reach the backend${where}.`, {
    detail,
    status,
  })
}

/** Build the ApiError for a response whose status is not 2xx. */
export function errorFromResponse(
  status: number,
  body: string,
  headers: { get(name: string): string | null },
): ApiError {
  const detail = parseErrorDetail(body)

  if (headers.get(PROXY_ERROR_HEADER)) return unavailableError(detail, status)

  // Gateway errors mean whatever sits in front of FastAPI couldn't reach it.
  if (status === 502 || status === 503 || status === 504) {
    return unavailableError(`The backend is unavailable (HTTP ${status}).`, status)
  }

  if (status >= 500) {
    const extra = detail && detail !== 'Internal Server Error' ? ` ${detail}` : ''
    return new ApiError('http', `The backend hit an internal error (HTTP ${status}).${extra}`, {
      status,
      detail,
    })
  }

  return new ApiError('http', detail ?? `The request failed (HTTP ${status}).`, { status, detail })
}

function invalidResponseError(status: number): ApiError {
  return new ApiError(
    'invalid-response',
    'The API answered with something other than JSON. Check that VITE_API_BASE_URL points at the backend.',
    { status },
  )
}

interface RequestOptions {
  signal?: AbortSignal
  timeoutMs?: number
}

async function getJson<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { signal, timeoutMs = DEFAULT_TIMEOUT_MS } = options

  // One controller handles both the caller cancelling and our own timeout.
  const controller = new AbortController()
  const forwardAbort = () => controller.abort()
  if (signal?.aborted) controller.abort()
  else signal?.addEventListener('abort', forwardAbort)

  let timedOut = false
  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeoutMs)

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      headers: { Accept: 'application/json' },
      signal: controller.signal,
    })
    const body = await response.text()

    if (!response.ok) throw errorFromResponse(response.status, body, response.headers)

    try {
      return JSON.parse(body) as T
    } catch {
      throw invalidResponseError(response.status)
    }
  } catch (error) {
    if (error instanceof ApiError) throw error
    if (timedOut) {
      throw new ApiError('timeout', `The backend didn't respond within ${timeoutMs / 1000} seconds.`)
    }
    if (signal?.aborted) throw error // Cancelled by the caller: let them ignore it.
    throw unavailableError() // fetch() rejects when the server can't be reached.
  } finally {
    clearTimeout(timer)
    signal?.removeEventListener('abort', forwardAbort)
  }
}

export interface UploadOptions {
  /** Ask the backend to run OCR on pages that have no digital text. */
  useOcr?: boolean
  useAi?: boolean
  /** Called with a value from 0 to 1 while the file is being sent. */
  onProgress?: (fraction: number) => void
  /** Called once the whole file has been sent; the backend is now processing it. */
  onSent?: () => void
}

/**
 * POST /documents/upload as multipart/form-data with the field name "file".
 * Uses XMLHttpRequest rather than fetch() because only XHR reports upload progress.
 * No timeout: extraction (especially OCR) can legitimately take a while.
 */
export function uploadDocument(file: File, options: UploadOptions = {}): Promise<UploadResult> {
  const { useOcr = false, useAi = false, onProgress, onSent } = options
  const params = new URLSearchParams()
  if (useOcr) params.set('use_ocr', 'true')
  if (useAi) params.set('use_ai', 'true')
  const query = params.toString()
  const url = `${API_BASE_URL}/documents/upload${query ? `?${query}` : ''}`

  return new Promise<UploadResult>((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', url)
    xhr.setRequestHeader('Accept', 'application/json')

    xhr.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable) onProgress?.(event.loaded / event.total)
    })
    xhr.upload.addEventListener('load', () => onSent?.())

    xhr.addEventListener('load', () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText) as UploadResult)
        } catch {
          reject(invalidResponseError(xhr.status))
        }
        return
      }
      reject(
        errorFromResponse(xhr.status, xhr.responseText, {
          get: (name) => xhr.getResponseHeader(name),
        }),
      )
    })
    xhr.addEventListener('error', () => reject(unavailableError()))

    const form = new FormData()
    form.append('file', file, file.name)
    xhr.send(form)
  })
}

/** Typed wrappers for every backend route the frontend uses. */
export const api = {
  uploadConfiguration: (signal?: AbortSignal) =>
    getJson<UploadConfiguration>('/configuration/upload', { signal }),

  health: (signal?: AbortSignal) => getJson<HealthResponse>('/health', { signal }),

  databaseHealth: (signal?: AbortSignal) =>
    getJson<HealthResponse>('/health/database', { signal }),

  listDocuments: (signal?: AbortSignal) => getJson<DocumentSummary[]>('/documents', { signal }),

  listFields: (documentId: number, signal?: AbortSignal) =>
    getJson<ExtractedField[]>(`/documents/${documentId}/fields`, { signal }),

  listReserveComponents: (documentId: number, signal?: AbortSignal) =>
    getJson<ReserveComponent[]>(`/documents/${documentId}/reserve-components`, { signal }),

  reserveHealth: (documentId: number, signal?: AbortSignal) =>
    getJson<ReserveHealth>(`/documents/${documentId}/reserve-health`, { signal }),

  searchFields: (query: string, signal?: AbortSignal) =>
    getJson<FieldSearchResult[]>(`/search?${new URLSearchParams({ q: query })}`, { signal }),

  searchPages: (query: string, signal?: AbortSignal) =>
    getJson<PageSearchResult[]>(`/search/pages?${new URLSearchParams({ q: query })}`, { signal }),

  invoiceTotals: (signal?: AbortSignal) =>
    getJson<InvoiceTotals>('/analytics/invoice-totals', { signal }),

  uploadDocument,
}
