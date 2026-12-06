import { useMemo, useRef, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api } from '../api/client'
import type { DocumentSummary, FieldSearchResult, PageSearchResult } from '../api/types'
import { EvidenceSlip, HighlightedText } from '../components/EvidenceSlip'
import { FileName } from '../components/FileName'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingLines } from '../components/States'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { useResource } from '../hooks/useResource'
import { indexById } from '../lib/documents'
import { fieldLabel, formatCount } from '../lib/format'
import { buildExcerpt, findTermRanges, queryTerms } from '../lib/highlight'
import './SearchPage.css'

type Mode = 'fields' | 'pages'

type SearchData =
  | { mode: 'fields'; results: FieldSearchResult[] }
  | { mode: 'pages'; results: PageSearchResult[] }

const MODES: { value: Mode; label: string; description: string }[] = [
  {
    value: 'fields',
    label: 'Extracted fields',
    description: 'Values and their evidence snippets',
  },
  {
    value: 'pages',
    label: 'Page text',
    description: 'The full text of every stored page',
  },
]

/** Results are rendered in batches so a broad page search stays responsive. */
const BATCH_SIZE = 25

export function SearchPage() {
  useDocumentTitle('Search')
  const [params, setParams] = useSearchParams()
  const mode: Mode = params.get('in') === 'pages' ? 'pages' : 'fields'
  const urlQuery = params.get('q') ?? ''
  const query = urlQuery.trim()

  // The input keeps a draft, re-synced whenever the URL changes (e.g. Back/Forward).
  const [draft, setDraft] = useState(urlQuery)
  const [syncedQuery, setSyncedQuery] = useState(urlQuery)
  if (urlQuery !== syncedQuery) {
    setSyncedQuery(urlQuery)
    setDraft(urlQuery)
  }

  const [validation, setValidation] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const searchKey = query ? `search/${mode}/${query}` : null
  const search = useResource<SearchData>(searchKey, async (signal) =>
    mode === 'fields'
      ? { mode, results: await api.searchFields(query, signal) }
      : { mode, results: await api.searchPages(query, signal) },
  )

  // Only used to show filenames next to document IDs; results still show if this fails.
  const documents = useResource('documents', (signal) => api.listDocuments(signal))
  const byId = useMemo(() => indexById(documents.data), [documents.data])
  const terms = useMemo(() => queryTerms(query), [query])

  const [visibleCount, setVisibleCount] = useState(BATCH_SIZE)
  const [visibleFor, setVisibleFor] = useState(searchKey)
  if (visibleFor !== searchKey) {
    setVisibleFor(searchKey)
    setVisibleCount(BATCH_SIZE)
  }

  function runSearch(term: string, nextMode: Mode) {
    if (term === query && nextMode === mode) search.reload()
    else setParams({ q: term, in: nextMode })
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const term = draft.trim()
    if (!term) {
      setValidation('Enter a word or phrase to search for.')
      inputRef.current?.focus()
      return
    }
    setValidation(null)
    runSearch(term, mode)
  }

  function changeMode(nextMode: Mode) {
    setValidation(null)
    const term = draft.trim()
    if (term) runSearch(term, nextMode)
    else setParams({ in: nextMode }, { replace: true })
  }

  const results = search.data?.results ?? []

  return (
    <>
      <PageHeader
        title="Search"
        description="Matching ignores case and works on whole words, so “roof” doesn’t match “roofing”. Every word you enter must appear."
      />

      <form className="search-form" role="search" onSubmit={handleSubmit} noValidate>
        <fieldset className="segmented">
          <legend className="segmented__legend">Search in</legend>
          <div className="segmented__options">
            {MODES.map((option) => (
              <div key={option.value} className="segmented__option">
                <input
                  type="radio"
                  id={`mode-${option.value}`}
                  name="mode"
                  value={option.value}
                  checked={mode === option.value}
                  onChange={() => changeMode(option.value)}
                />
                <label htmlFor={`mode-${option.value}`}>
                  <span className="segmented__label">{option.label}</span>
                  <span className="segmented__description">{option.description}</span>
                </label>
              </div>
            ))}
          </div>
        </fieldset>

        <div className="search-form__row">
          <label htmlFor="search-query" className="sr-only">
            Search term
          </label>
          <div className="search-input">
            <Icon name="search" className="search-input__icon" />
            <input
              ref={inputRef}
              id="search-query"
              type="search"
              value={draft}
              maxLength={200}
              autoComplete="off"
              placeholder={mode === 'fields' ? 'Search extracted fields' : 'Search page text'}
              onChange={(event) => {
                setDraft(event.target.value)
                if (validation) setValidation(null)
              }}
              aria-invalid={validation ? true : undefined}
              aria-describedby={validation ? 'search-validation' : undefined}
            />
          </div>
          <button type="submit" className="btn btn--primary">
            Search
          </button>
        </div>
        {validation && (
          <p id="search-validation" className="search-form__error">
            <Icon name="alert" size={16} />
            {validation}
          </p>
        )}
      </form>

      <section className="results" aria-labelledby="results-title">
        <h2 id="results-title" className="sr-only">
          Results
        </h2>

        {!query ? (
          <EmptyState framed icon="search" title="No search yet">
            Results list the document, the page and the matching text, with a link to open the
            document.
          </EmptyState>
        ) : search.status === 'error' ? (
          <ErrorState
            framed
            announce
            title="The search couldn’t be completed"
            error={search.error}
            onRetry={search.reload}
          />
        ) : search.data === undefined || search.status === 'loading' ? (
          <LoadingLines framed label="Searching" lines={4} />
        ) : results.length === 0 ? (
          <div role="status">
            <EmptyState
              framed
              icon="search"
              title={
                mode === 'fields'
                  ? `No extracted fields match “${query}”`
                  : `No pages match “${query}”`
              }
              action={
                <button
                  type="button"
                  className="btn btn--secondary btn--sm"
                  onClick={() => runSearch(query, mode === 'fields' ? 'pages' : 'fields')}
                >
                  {mode === 'fields' ? 'Search page text instead' : 'Search extracted fields instead'}
                </button>
              }
            >
              Check the spelling, or try a shorter or different word.
            </EmptyState>
          </div>
        ) : (
          <>
            <p className="results__summary" role="status">
              {mode === 'fields'
                ? `${formatCount(results.length, 'extracted field')} ${results.length === 1 ? 'matches' : 'match'} “${query}”`
                : `${formatCount(results.length, 'page')} ${results.length === 1 ? 'matches' : 'match'} “${query}”`}
              {results.length > visibleCount && `. Showing the first ${visibleCount}.`}
            </p>

            <ol className="result-list">
              {search.data.mode === 'fields'
                ? search.data.results
                    .slice(0, visibleCount)
                    .map((result, index) => (
                      <FieldResult
                        key={`${result.document_id}-${result.field_name}-${result.page_number}-${index}`}
                        result={result}
                        document={byId.get(result.document_id)}
                        terms={terms}
                      />
                    ))
                : search.data.results
                    .slice(0, visibleCount)
                    .map((result) => (
                      <PageResult
                        key={`${result.document_id}-${result.page_number}`}
                        result={result}
                        document={byId.get(result.document_id)}
                        terms={terms}
                      />
                    ))}
            </ol>

            {results.length > visibleCount && (
              <div className="results__more">
                <button
                  type="button"
                  className="btn btn--secondary"
                  onClick={() => setVisibleCount((count) => count + BATCH_SIZE)}
                >
                  Show {Math.min(BATCH_SIZE, results.length - visibleCount)} more
                </button>
              </div>
            )}
          </>
        )}
      </section>
    </>
  )
}

function ResultSource({
  documentId,
  page,
  document,
}: {
  documentId: number
  page: number
  document: DocumentSummary | undefined
}) {
  return (
    <div className="result__source">
      <Link to={`/documents/${documentId}`} className="result__document">
        <Icon name="document" size={16} />
        {/* The span keeps the name one flex item, so its <wbr> hints don't split it. */}
        <span>{document ? <FileName name={document.filename} /> : `Document ${documentId}`}</span>
      </Link>
      <span className="result__position">
        Document {documentId}, page {page}
      </span>
    </div>
  )
}

function FieldResult({
  result,
  document,
  terms,
}: {
  result: FieldSearchResult
  document: DocumentSummary | undefined
  terms: string[]
}) {
  return (
    <li className="result">
      <ResultSource documentId={result.document_id} page={result.page_number} document={document} />
      <div className="result__field">
        <span className="result__field-name">{fieldLabel(result.field_name)}</span>
        <span className="result__field-value">{result.raw_value}</span>
      </div>
      <EvidenceSlip
        page={result.page_number}
        text={result.evidence_snippet}
        ranges={findTermRanges(result.evidence_snippet, terms)}
      />
    </li>
  )
}

function PageResult({
  result,
  document,
  terms,
}: {
  result: PageSearchResult
  document: DocumentSummary | undefined
  terms: string[]
}) {
  const ranges = findTermRanges(result.text, terms)
  const excerpt = buildExcerpt(result.text, ranges)

  return (
    <li className="result">
      <ResultSource documentId={result.document_id} page={result.page_number} document={document} />
      <EvidenceSlip
        page={result.page_number}
        text={excerpt.text}
        ranges={excerpt.ranges}
        clippedStart={excerpt.clippedStart}
        clippedEnd={excerpt.clippedEnd}
      />
      {(excerpt.clippedStart || excerpt.clippedEnd) && (
        <details className="result__full">
          <summary>Show full page text</summary>
          <pre
            className="result__full-text"
            tabIndex={0}
            aria-label={`Full text of page ${result.page_number}`}
          >
            <HighlightedText text={result.text} ranges={ranges} />
          </pre>
        </details>
      )}
    </li>
  )
}
