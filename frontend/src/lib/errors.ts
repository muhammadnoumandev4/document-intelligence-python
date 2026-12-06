import { ApiError } from '../api/client'

export interface ErrorDescription {
  message: string
  hint: string | null
}

/** A message and suggested next step for a failed request. */
export function describeError(error: unknown): ErrorDescription {
  if (error instanceof ApiError) {
    switch (error.kind) {
      case 'unavailable':
        return {
          message: error.message,
          hint: import.meta.env.DEV
            ? 'Start the API from the backend folder with: python -m uvicorn app.main:app --reload'
            : 'Check that the FastAPI server is running.',
        }
      case 'timeout':
        return { message: error.message, hint: 'The backend may be busy. Try again in a moment.' }
      case 'http':
        if (error.status !== null && error.status >= 500) {
          return {
            message: error.message,
            hint: import.meta.env.DEV
              ? 'Check the uvicorn output. If PostgreSQL isn’t running, start it with: docker-compose up -d'
              : 'Check the backend logs.',
          }
        }
        return { message: error.message, hint: null }
      case 'invalid-response':
        return { message: error.message, hint: null }
    }
  }

  return {
    message: error instanceof Error ? error.message : 'Something went wrong.',
    hint: null,
  }
}
