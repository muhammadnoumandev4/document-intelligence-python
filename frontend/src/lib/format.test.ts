import { describe, expect, it } from 'vitest'
import {
  fieldLabel,
  formatBytes,
  formatDecimal,
  formatPageList,
  formatUsd,
  humanize,
  parseDocumentId,
  shortHash,
  textSourceLabel,
} from './format'

describe('formatDecimal', () => {
  it('adds thousands separators without touching the fraction', () => {
    expect(formatDecimal('4651.71')).toBe('4,651.71')
    expect(formatDecimal('3684163.00')).toBe('3,684,163.00')
    expect(formatDecimal('0.00')).toBe('0.00')
    expect(formatDecimal('-1250')).toBe('-1,250')
  })

  it('keeps precision beyond what a float can hold', () => {
    expect(formatDecimal('12345678901234567890.12')).toBe('12,345,678,901,234,567,890.12')
  })

  it('returns anything else unchanged', () => {
    expect(formatDecimal('n/a')).toBe('n/a')
    expect(formatDecimal('1e5')).toBe('1e5')
  })
})

describe('formatUsd', () => {
  it('formats US dollar decimals cleanly without float precision loss', () => {
    expect(formatUsd('2833538.00')).toBe('$2,833,538')
    expect(formatUsd('13371.31')).toBe('$13,371.31')
    expect(formatUsd('-50.00')).toBe('-$50')
    expect(formatUsd('1200.00', { trimWholeCents: false })).toBe('$1,200.00')
  })
})

describe('formatBytes', () => {
  it('uses binary units like the backend limit', () => {
    expect(formatBytes(512)).toBe('512 bytes')
    expect(formatBytes(5000)).toBe('4.9 KiB')
    expect(formatBytes(11756)).toBe('11 KiB')
    expect(formatBytes(5 * 1024 * 1024)).toBe('5.0 MiB')
    expect(formatBytes(34926428)).toBe('33 MiB')
  })
})

describe('formatPageList', () => {
  it('collapses consecutive pages into ranges', () => {
    expect(formatPageList([1, 2, 3, 7])).toBe('1–3, 7')
    expect(formatPageList([5])).toBe('5')
    expect(formatPageList([4, 2, 2, 3])).toBe('2–4')
    expect(formatPageList([])).toBe('')
  })
})

describe('labels', () => {
  it('labels OCR, digital and unknown text sources', () => {
    expect(textSourceLabel('ocr')).toBe('OCR')
    expect(textSourceLabel('digital')).toBe('Digital PDF text')
    expect(textSourceLabel(null)).toBe('Unknown')
    expect(textSourceLabel('other_source')).toBe('Other source')
  })

  it('names known fields and humanizes the rest', () => {
    expect(fieldLabel('invoice_total')).toBe('Invoice total')
    expect(fieldLabel('due_date')).toBe('Due date')
    expect(humanize('needs_review')).toBe('Needs review')
  })

  it('shortens hashes', () => {
    expect(shortHash('a4eb1b6a64a0a3e3e5b3900a3ebdf5cf')).toBe('a4eb1b6a64a0…')
    expect(shortHash('abc')).toBe('abc')
  })
})

describe('parseDocumentId', () => {
  it('accepts positive integers only', () => {
    expect(parseDocumentId('40')).toBe(40)
    expect(parseDocumentId('0')).toBeNull()
    expect(parseDocumentId('-1')).toBeNull()
    expect(parseDocumentId('4.5')).toBeNull()
    expect(parseDocumentId('abc')).toBeNull()
    expect(parseDocumentId(undefined)).toBeNull()
  })
})
