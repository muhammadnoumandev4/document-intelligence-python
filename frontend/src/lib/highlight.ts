/**
 * Helpers for marking text inside evidence snippets and page text.
 * Highlighting is presentation only: which records match is decided by the backend.
 */

export interface TextRange {
  start: number
  end: number
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/** Combine overlapping or touching ranges and sort them. */
export function mergeRanges(ranges: TextRange[]): TextRange[] {
  const sorted = [...ranges].sort((a, b) => a.start - b.start || a.end - b.end)
  const merged: TextRange[] = []
  for (const range of sorted) {
    const last = merged[merged.length - 1]
    if (last && range.start <= last.end) last.end = Math.max(last.end, range.end)
    else merged.push({ ...range })
  }
  return merged
}

/** Split a search query into the words to highlight ("Roof, tile" → ["Roof", "tile"]). */
export function queryTerms(query: string): string[] {
  const words = query
    .trim()
    .split(/\s+/)
    .map((word) => word.replace(/^[^\p{L}\p{N}$]+|[^\p{L}\p{N}]+$/gu, ''))
    .filter(Boolean)
  return [...new Set(words)]
}

/**
 * Find whole-word, case-insensitive occurrences of each term. This mirrors the
 * backend's PostgreSQL "simple" text search, which matches whole words only.
 */
export function findTermRanges(text: string, terms: string[]): TextRange[] {
  const ranges: TextRange[] = []
  for (const term of terms) {
    const pattern = new RegExp(`(?<![\\p{L}\\p{N}])${escapeRegExp(term)}(?![\\p{L}\\p{N}])`, 'giu')
    for (const match of text.matchAll(pattern)) {
      ranges.push({ start: match.index, end: match.index + match[0].length })
    }
  }
  return mergeRanges(ranges)
}

/** Find where an extracted value appears inside its evidence snippet. */
export function findValueRanges(text: string, value: string): TextRange[] {
  const needle = value.trim()
  if (!needle) return []
  const pattern = new RegExp(escapeRegExp(needle), 'giu')
  return [...text.matchAll(pattern)].map((match) => ({
    start: match.index,
    end: match.index + match[0].length,
  }))
}

export interface Excerpt {
  text: string
  ranges: TextRange[]
  /** True when text before the excerpt was cut off. */
  clippedStart: boolean
  /** True when text after the excerpt was cut off. */
  clippedEnd: boolean
}

/**
 * A readable window of a long page around its first highlighted range.
 * The window starts at a line (or word) boundary so it doesn't open mid-word.
 */
export function buildExcerpt(
  text: string,
  ranges: TextRange[],
  { before = 120, after = 260 }: { before?: number; after?: number } = {},
): Excerpt {
  if (text.length <= before + after) {
    return { text, ranges, clippedStart: false, clippedEnd: false }
  }

  const first = ranges[0] ?? { start: 0, end: 0 }
  let start = Math.max(0, first.start - before)
  let end = Math.min(text.length, first.end + after)

  if (start > 0) {
    const lineStart = text.indexOf('\n', start)
    const wordStart = text.indexOf(' ', start)
    if (lineStart !== -1 && lineStart < first.start) start = lineStart + 1
    else if (wordStart !== -1 && wordStart < first.start) start = wordStart + 1
  }

  if (end < text.length) {
    const lineEnd = text.lastIndexOf('\n', end)
    const wordEnd = text.lastIndexOf(' ', end)
    if (lineEnd > first.end) end = lineEnd
    else if (wordEnd > first.end) end = wordEnd
  }

  const visible = ranges
    .filter((range) => range.end > start && range.start < end)
    .map((range) => ({
      start: Math.max(range.start, start) - start,
      end: Math.min(range.end, end) - start,
    }))

  return {
    text: text.slice(start, end),
    ranges: visible,
    clippedStart: start > 0,
    clippedEnd: end < text.length,
  }
}
