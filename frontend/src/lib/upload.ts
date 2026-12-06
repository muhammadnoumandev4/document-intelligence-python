import { ApiError } from '../api/client'

/**
 * Check a file before sending it, mirroring the backend's own checks so people
 * get instant feedback. Returns a message describing the problem, or null.
 */
export async function checkPdfFile(file: File, maxUploadBytes?: number): Promise<string | null> {
  const looksLikePdf = file.type === 'application/pdf' || /\.pdf$/i.test(file.name)
  if (!looksLikePdf) return 'Only PDF files can be uploaded.'
  if (file.size === 0) return 'This file is empty.'
  if (maxUploadBytes !== undefined && file.size > maxUploadBytes) {
    // Round up, so a file just over the limit never reads as "5.00 MiB".
    const mib = Math.ceil((file.size / (1024 * 1024)) * 100) / 100
    const limitMib = maxUploadBytes / (1024 * 1024)
    return `This file is ${mib.toFixed(2)} MiB. The backend accepts PDFs up to ${limitMib} MiB.`
  }

  // The backend reads the first five bytes and requires the PDF signature "%PDF-".
  const header = new Uint8Array(await file.slice(0, 5).arrayBuffer())
  if (String.fromCharCode(...header) !== '%PDF-') {
    return 'This file doesn’t start with a PDF signature, so the backend would reject it.'
  }

  return null
}

export interface UploadErrorMessage {
  message: string
  hint: string | null
}

/** Turn an upload failure into a message and an optional next step. */
export function describeUploadError(error: unknown, usedOcr: boolean): UploadErrorMessage {
  if (!(error instanceof ApiError)) {
    return { message: 'The upload failed unexpectedly.', hint: null }
  }

  if (error.kind === 'unavailable') {
    return {
      message: error.message,
      hint: 'Check that the FastAPI server is running, then try again.',
    }
  }

  if (error.status === 413) {
    return { message: error.detail ?? 'The file exceeds the upload limit.', hint: null }
  }

  if (error.status === 400) {
    // The backend's messages here are "File is not a PDF" and "PDF could not be read".
    return {
      message: error.detail ?? error.message,
      hint: 'The file may be damaged or not a real PDF. Try exporting it again.',
    }
  }

  if (error.status !== null && error.status >= 500) {
    return {
      message: `The backend failed while processing this PDF (HTTP ${error.status}).`,
      hint: usedOcr
        ? 'OCR needs Tesseract and Poppler (pdftoppm) on the backend host. Try again without OCR, or check the backend logs.'
        : 'Check the backend logs for the cause.',
    }
  }

  return { message: error.message, hint: null }
}
