import { describe, expect, it } from 'vitest'
import { ApiError, PROXY_ERROR_HEADER, errorFromResponse, isNotFoundError, parseErrorDetail } from './client'

const noHeaders = { get: () => null }

describe('parseErrorDetail', () => {
  it('reads FastAPI HTTPException bodies', () => {
    expect(parseErrorDetail('{"detail":"File is not a PDF"}')).toBe('File is not a PDF')
  })

  it('reads FastAPI validation errors', () => {
    const body = JSON.stringify({
      detail: [{ type: 'string_too_short', loc: ['query', 'q'], msg: 'String should have at least 1 character' }],
    })
    expect(parseErrorDetail(body)).toBe('String should have at least 1 character')
  })

  it('keeps short plain text but ignores HTML pages and empty bodies', () => {
    expect(parseErrorDetail('Internal Server Error')).toBe('Internal Server Error')
    expect(parseErrorDetail('<html><body>Bad gateway</body></html>')).toBeNull()
    expect(parseErrorDetail('')).toBeNull()
  })
})

describe('errorFromResponse', () => {
  it('passes through backend messages for client errors', () => {
    const error = errorFromResponse(413, '{"detail":"File exceeds the 5 MiB limit"}', noHeaders)
    expect(error).toBeInstanceOf(ApiError)
    expect(error.kind).toBe('http')
    expect(error.status).toBe(413)
    expect(error.message).toBe('File exceeds the 5 MiB limit')
  })

  it('treats the dev proxy marker as "backend unavailable"', () => {
    const headers = { get: (name: string) => (name === PROXY_ERROR_HEADER ? 'backend-unreachable' : null) }
    const error = errorFromResponse(
      502,
      '{"detail":"Could not reach the backend at http://127.0.0.1:8000."}',
      headers,
    )
    expect(error.kind).toBe('unavailable')
    expect(error.message).toBe('Could not reach the backend at http://127.0.0.1:8000.')
  })

  it('treats gateway errors as unavailable and other 5xx as server errors', () => {
    expect(errorFromResponse(503, '', noHeaders).kind).toBe('unavailable')
    const serverError = errorFromResponse(500, 'Internal Server Error', noHeaders)
    expect(serverError.kind).toBe('http')
    expect(serverError.message).toBe('The backend hit an internal error (HTTP 500).')
  })

  it('recognises 404s', () => {
    expect(isNotFoundError(errorFromResponse(404, '{"detail":"Document not found"}', noHeaders))).toBe(true)
    expect(isNotFoundError(new Error('nope'))).toBe(false)
  })
})
