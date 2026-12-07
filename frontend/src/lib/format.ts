/** Display helpers. All pure functions, covered by format.test.ts. */

/**
 * Add thousands separators to a decimal string ("4651.71" → "4,651.71").
 * Works on the string directly so large amounts never lose precision to floats.
 * Anything that isn't a plain decimal is returned unchanged.
 */
export function formatDecimal(value: string): string {
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(value.trim())
  if (!match) return value
  const [, sign, whole, fraction] = match
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  return `${sign}${grouped}${fraction ? `.${fraction}` : ''}`
}

/**
 * Format a US-dollar decimal string parsed from `$`-prefixed reserve cells.
 * Drops `.00` on whole-dollar amounts by default for readability while
 * preserving exact non-zero cents and avoiding float conversion.
 */
export function formatUsd(value: string, { trimWholeCents = true } = {}): string {
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(value.trim())
  if (!match) return value
  const [, sign, whole, fraction] = match
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  const keepFraction = fraction && (!trimWholeCents || !/^0+$/.test(fraction))
  return `${sign}$${grouped}${keepFraction ? `.${fraction}` : ''}`
}

/** File sizes in binary units, matching how the backend's 5 MiB limit is defined. */
export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} ${bytes === 1 ? 'byte' : 'bytes'}`
  const units = ['KiB', 'MiB', 'GiB']
  let value = bytes / 1024
  let unit = 0
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024
    unit += 1
  }
  return `${value < 10 ? value.toFixed(1) : Math.round(value)} ${units[unit]}`
}

export function formatCount(count: number, singular: string, plural = `${singular}s`): string {
  return `${count.toLocaleString('en-US')} ${count === 1 ? singular : plural}`
}

/** "needs_review" → "Needs review" */
export function humanize(value: string): string {
  const words = value.replace(/[_-]+/g, ' ').trim()
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : value
}

const FIELD_LABELS: Record<string, string> = {
  invoice_number: 'Invoice number',
  invoice_total: 'Invoice total',
  total_assets: 'Total assets',
}

export function fieldLabel(fieldName: string): string {
  return FIELD_LABELS[fieldName] ?? humanize(fieldName)
}

const METHOD_LABELS: Record<string, string> = {
  rule: 'Rule-based',
  ocr: 'OCR',
  digital: 'Digital text',
}

export function methodLabel(method: string): string {
  return METHOD_LABELS[method] ?? humanize(method)
}

export function textSourceLabel(source: string | null | undefined): string {
  if (!source) return 'Unknown'
  if (source === 'ocr') return 'OCR'
  if (source === 'digital') return 'Digital PDF text'
  return humanize(source)
}

/** First characters of a SHA-256 hash, enough to tell documents apart at a glance. */
export function shortHash(hash: string, length = 12): string {
  return hash.length > length ? `${hash.slice(0, length)}…` : hash
}

/** [1, 2, 3, 7] → "1–3, 7" */
export function formatPageList(pages: number[]): string {
  const sorted = [...new Set(pages)].sort((a, b) => a - b)
  const parts: string[] = []
  let start = sorted[0]
  let previous = sorted[0]

  for (let index = 1; index <= sorted.length; index += 1) {
    const page = sorted[index]
    if (page === previous + 1) {
      previous = page
      continue
    }
    if (start !== undefined) parts.push(start === previous ? `${start}` : `${start}–${previous}`)
    start = page
    previous = page
  }

  return parts.join(', ')
}

/** Parse a route parameter into a positive integer document ID, or null. */
export function parseDocumentId(value: string | undefined): number | null {
  if (!value || !/^\d+$/.test(value)) return null
  const id = Number(value)
  return Number.isSafeInteger(id) && id > 0 ? id : null
}
