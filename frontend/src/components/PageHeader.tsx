import type { ReactNode } from 'react'

interface PageHeaderProps {
  title: ReactNode
  description?: ReactNode
  actions?: ReactNode
  /** Rendered above the title, e.g. a breadcrumb. */
  before?: ReactNode
  /** Rendered under the description, e.g. document metadata. */
  children?: ReactNode
}

/** Page title block. The h1 is focusable so focus can move to it after navigation. */
export function PageHeader({ title, description, actions, before, children }: PageHeaderProps) {
  return (
    <header className="page-header">
      {before}
      <div className="page-header__row">
        <div className="page-header__text">
          <h1 className="page-header__title" tabIndex={-1}>
            {title}
          </h1>
          {description && <p className="page-header__description">{description}</p>}
        </div>
        {actions && <div className="page-header__actions">{actions}</div>}
      </div>
      {children}
    </header>
  )
}
