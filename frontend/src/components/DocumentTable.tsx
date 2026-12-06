import type { MouseEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import type { DocumentSummary } from '../api/types'
import { shortHash } from '../lib/format'
import { FileName } from './FileName'
import { Icon } from './Icon'
import { DocumentStatus } from './DocumentStatus'

interface DocumentTableProps {
  documents: DocumentSummary[]
  /** Describes the table for screen readers, e.g. how it is sorted. */
  caption: string
  /** Mark one row, e.g. the document that was just uploaded. */
  marked?: { id: number; label: string } | null
}

export function DocumentTable({ documents, caption, marked }: DocumentTableProps) {
  const navigate = useNavigate()

  // Clicking anywhere on a row opens the document. Keyboard and screen-reader
  // users get the same action through the filename link.
  function openFromRow(event: MouseEvent<HTMLTableRowElement>, id: number) {
    const target = event.target as HTMLElement
    if (target.closest('a, button')) return
    if (window.getSelection()?.toString()) return
    navigate(`/documents/${id}`)
  }

  return (
    <div className="table-wrap">
      <table className="table documents-table">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Document</th>
            <th scope="col" className="num">
              ID
            </th>
            <th scope="col">SHA-256 fingerprint</th>
            <th scope="col">Extraction status</th>
          </tr>
        </thead>
        <tbody>
          {documents.map((document) => {
            const isMarked = marked?.id === document.id
            return (
              <tr
                key={document.id}
                className={isMarked ? 'is-clickable is-marked' : 'is-clickable'}
                onClick={(event) => openFromRow(event, document.id)}
              >
                <td>
                  <div className="documents-table__name">
                    <Icon name="document" className="documents-table__icon" />
                    <Link to={`/documents/${document.id}`} className="documents-table__link">
                      <FileName name={document.filename} />
                    </Link>
                    {isMarked && <span className="tag">{marked.label}</span>}
                  </div>
                </td>
                <td className="num">{document.id}</td>
                <td>
                  <code className="hash" title={document.sha256}>
                    {shortHash(document.sha256)}
                  </code>
                </td>
                <td><DocumentStatus document={document} /></td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
