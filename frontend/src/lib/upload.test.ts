import { describe, expect, it } from 'vitest'
import { ApiError } from '../api/client'
import { checkPdfFile, describeUploadError } from './upload'

const FIVE_MIB = 5 * 1024 * 1024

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
    const big = pdf('big.pdf', ['%PDF-', new Uint8Array(FIVE_MIB)])
    expect(await checkPdfFile(big, FIVE_MIB)).toBe('This file is 5.01 MiB. The backend accepts PDFs up to 5 MiB.')
  })

  it('uses the configured upload limit', async () => {
    const file = pdf('larger.pdf', ['%PDF-', new Uint8Array(6 * 1024 * 1024)])
    expect(await checkPdfFile(file, 12 * 1024 * 1024)).toBeNull()
    expect(await checkPdfFile(file, 4 * 1024 * 1024)).toMatch(/up to 4 MiB/)
  })

  it('lets the backend validate the size when the limit is unavailable', async () => {
    const file = pdf('larger.pdf', ['%PDF-', new Uint8Array(6 * 1024 * 1024)])
    expect(await checkPdfFile(file)).toBeNull()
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
