import { describe, expect, it } from 'vitest'
import { buildExcerpt, findTermRanges, findValueRanges, mergeRanges, queryTerms } from './highlight'

describe('queryTerms', () => {
  it('splits on whitespace and trims surrounding punctuation', () => {
    expect(queryTerms('  Roof,  tile ')).toEqual(['Roof', 'tile'])
    expect(queryTerms('INV-001')).toEqual(['INV-001'])
    expect(queryTerms('$1,250.00')).toEqual(['$1,250.00'])
    expect(queryTerms('roof roof')).toEqual(['roof'])
  })
})

describe('findTermRanges', () => {
  it('matches whole words, ignoring case', () => {
    const text = 'Tile Roof - Replace. Roofing contractor.'
    expect(findTermRanges(text, ['roof'])).toEqual([{ start: 5, end: 9 }])
  })

  it('matches terms that contain punctuation', () => {
    const text = 'Invoice Number: INV-001'
    expect(findTermRanges(text, ['INV-001'])).toEqual([{ start: 16, end: 23 }])
  })

  it('returns sorted, merged ranges for several terms', () => {
    const text = 'Invoice Amount $ 3,401.71'
    expect(findTermRanges(text, ['amount', 'invoice'])).toEqual([
      { start: 0, end: 7 },
      { start: 8, end: 14 },
    ])
  })
})

describe('findValueRanges', () => {
  it('finds the extracted value inside its evidence', () => {
    expect(findValueRanges('Total: $1,250.00', '$1,250.00')).toEqual([{ start: 7, end: 16 }])
    expect(findValueRanges('Total\n$3,360.25', '$3,360.25')).toEqual([{ start: 6, end: 15 }])
  })

  it('returns nothing when the value is absent or blank', () => {
    expect(findValueRanges('Total: $1,250.00', '$9.99')).toEqual([])
    expect(findValueRanges('Total', '  ')).toEqual([])
  })
})

describe('mergeRanges', () => {
  it('joins overlapping and touching ranges', () => {
    expect(
      mergeRanges([
        { start: 10, end: 12 },
        { start: 0, end: 4 },
        { start: 3, end: 6 },
        { start: 6, end: 8 },
      ]),
    ).toEqual([
      { start: 0, end: 8 },
      { start: 10, end: 12 },
    ])
  })
})

describe('buildExcerpt', () => {
  it('returns short text unchanged', () => {
    const excerpt = buildExcerpt('Vendor: Example Roofing', [{ start: 16, end: 23 }])
    expect(excerpt).toEqual({
      text: 'Vendor: Example Roofing',
      ranges: [{ start: 16, end: 23 }],
      clippedStart: false,
      clippedEnd: false,
    })
  })

  it('clips long text around the first match and shifts the ranges', () => {
    const before = 'lorem ipsum '.repeat(30)
    const after = ' dolor sit amet'.repeat(40)
    const text = `${before}\nTile Roof - Replace${after}`
    const start = text.indexOf('Roof')
    const excerpt = buildExcerpt(text, [{ start, end: start + 4 }])

    expect(excerpt.clippedStart).toBe(true)
    expect(excerpt.clippedEnd).toBe(true)
    expect(excerpt.text.startsWith('Tile Roof')).toBe(true)
    const [range] = excerpt.ranges
    expect(excerpt.text.slice(range.start, range.end)).toBe('Roof')
  })
})
