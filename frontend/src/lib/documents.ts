import type { DocumentSummary } from '../api/types'

/**
 * The API has no upload dates, so lists are ordered by document ID, highest
 * first. IDs are assigned by the database; the UI never presents them as dates.
 */
export function sortByIdDescending(documents: DocumentSummary[]): DocumentSummary[] {
  return [...documents].sort((a, b) => b.id - a.id)
}

/** Look up documents by ID, e.g. to show filenames next to search results. */
export function indexById(documents: DocumentSummary[] | undefined): Map<number, DocumentSummary> {
  return new Map((documents ?? []).map((document) => [document.id, document]))
}
