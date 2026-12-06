import { Link } from 'react-router'
import { PageHeader } from '../components/PageHeader'
import { EmptyState } from '../components/States'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

export function NotFoundPage() {
  useDocumentTitle('Page not found')
  return (
    <>
      <PageHeader title="Page not found" />
      <EmptyState
        framed
        title="This address doesn’t match any page"
        action={
          <Link to="/" className="btn btn--secondary">
            Go to the overview
          </Link>
        }
      >
        Use the navigation to open the overview, documents, search or analytics.
      </EmptyState>
    </>
  )
}
