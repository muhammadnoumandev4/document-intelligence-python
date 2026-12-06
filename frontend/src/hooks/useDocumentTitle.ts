import { useEffect } from 'react'

const APP_NAME = 'Document Intelligence'

/** Set the browser tab title for the current page. */
export function useDocumentTitle(title: string | null): void {
  useEffect(() => {
    document.title = title ? `${title} – ${APP_NAME}` : APP_NAME
  }, [title])
}
