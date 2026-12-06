import { useMemo, useState } from 'react'
import { useLocation } from 'react-router'
import { api } from '../api/client'
import { DocumentTable } from '../components/DocumentTable'
import { Icon } from '../components/Icon'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingLines } from '../components/States'
import { UploadPanel } from '../components/UploadPanel'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { useResource } from '../hooks/useResource'
import { sortByIdDescending } from '../lib/documents'
import { formatCount } from '../lib/format'

export function DocumentsPage() {
  useDocumentTitle('Documents')
  const location = useLocation()
  const documents = useResource('documents', (signal) => api.listDocuments(signal))
  const sorted = useMemo(() => sortByIdDescending(documents.data ?? []), [documents.data])
  const [lastUpload, setLastUpload] = useState<{ id: number; matchedExisting: boolean } | null>(
    null,
  )

  // Links such as "Upload PDF" on the overview pass { focusUpload: true }.
  const focusUpload = (location.state as { focusUpload?: boolean } | null)?.focusUpload === true

  return (
    <>
      <PageHeader
        title="Documents"
        description="Upload a PDF to extract its page text and supported fields, then open a document to review what was found."
      />

      <UploadPanel
        autoFocus={focusUpload}
        onUploaded={(result, matchedExisting) => {
          setLastUpload({ id: result.id, matchedExisting })
          documents.reload()
        }}
      />

      <section className="panel" aria-labelledby="stored-title">
        <div className="panel__header">
          <div>
            <h2 id="stored-title" className="panel__title">
              Stored documents
            </h2>
            <p className="panel__note">
              {documents.data
                ? `${formatCount(documents.data.length, 'document')}, sorted by ID, highest first.`
                : 'Sorted by ID, highest first.'}{' '}
              The API doesn’t provide upload dates.
            </p>
          </div>
          <button
            type="button"
            className="btn btn--secondary btn--sm"
            onClick={documents.reload}
            disabled={documents.status === 'loading'}
          >
            <Icon name="refresh" size={16} />
            {documents.isRefreshing ? 'Refreshing…' : 'Refresh'}
          </button>
        </div>

        {documents.status === 'error' ? (
          <ErrorState error={documents.error} onRetry={documents.reload} />
        ) : documents.data === undefined ? (
          <LoadingLines label="Loading documents" lines={5} />
        ) : documents.data.length === 0 ? (
          <EmptyState title="No documents stored yet">
            Use the upload panel above. Each processed PDF is listed here with its ID and SHA-256
            fingerprint.
          </EmptyState>
        ) : (
          <DocumentTable
            documents={sorted}
            caption="Stored documents, sorted by ID, highest first"
            marked={
              lastUpload
                ? {
                    id: lastUpload.id,
                    label: lastUpload.matchedExisting ? 'Matched' : 'Just uploaded',
                  }
                : null
            }
          />
        )}
      </section>
    </>
  )
}
