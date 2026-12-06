import { describe, expect, it } from 'vitest'
import { ApiError } from '../api/client'
import { MAX_UPLOAD_BYTES, checkPdfFile, describeUploadError } from './upload'

function pdf(name: string, bytes: BlobPart[], type = 'application/pdf'): File {
  return new File(bytes, name, { type })
}

describe('checkPdfFile', () => {
  it('accepts a file that starts with the PDF signature', async () => {
    expect(await checkPdfFile(pdf('invoice.pdf', ['%PDF-1.7\n...']))).toBeNull()
  })

  it('rejects other file types', async () => {
    expect(await checkPdfFile(pdf('notes.txt', ['hello'], 'text/plain'))).toMatch(/Only PDF/)
  })

  it('rejects empty files', async () => {
    expect(await checkPdfFile(pdf('empty.pdf', []))).toMatch(/empty/)
  })

  it('rejects files over 5 MiB', async () => {
    const big = pdf('big.pdf', ['%PDF-', new Uint8Array(MAX_UPLOAD_BYTES)])
    expect(await checkPdfFile(big)).toBe('This file is 5.01 MiB. The backend accepts PDFs up to 5 MiB.')
  })

  it('rejects files named .pdf without the PDF signature', async () => {
    expect(await checkPdfFile(pdf('fake.pdf', ['GIF89a']))).toMatch(/PDF signature/)
  })
})

describe('describeUploadError', () => {
  it('mentions OCR tools when an OCR upload fails on the server', () => {
    const error = new ApiError('http', 'boom', { status: 500 })
    expect(describeUploadError(error, true).hint).toMatch(/Tesseract/)
    expect(describeUploadError(error, false).hint).not.toMatch(/Tesseract/)
  })

  it('shows the backend message for rejected files', () => {
    const error = new ApiError('http', 'PDF could not be read', {
      status: 400,
      detail: 'PDF could not be read',
    })
    expect(describeUploadError(error, false).message).toBe('PDF could not be read')
  })
})
