import { useEffect, useRef } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'
import { BackendStatus } from './BackendStatus'
import { BrandMark, Icon, type IconName } from './Icon'
import './AppLayout.css'

const NAV_ITEMS: { to: string; label: string; icon: IconName; end?: boolean }[] = [
  { to: '/', label: 'Overview', icon: 'overview', end: true },
  { to: '/documents', label: 'Documents', icon: 'document' },
  { to: '/search', label: 'Search', icon: 'search' },
  { to: '/analytics', label: 'Analytics', icon: 'sum' },
]

export function AppLayout() {
  const { pathname } = useLocation()
  const mainRef = useRef<HTMLElement>(null)
  const previousPathname = useRef(pathname)

  // After client-side navigation, start at the top and move focus to the new
  // page's heading so keyboard and screen-reader users land on the content.
  // Comparing paths (not a "first render" flag) keeps the initial page load
  // untouched, even when React StrictMode runs effects twice in development.
  useEffect(() => {
    if (previousPathname.current === pathname) return
    previousPathname.current = pathname

    // A page may already have focused something on purpose (e.g. the upload picker).
    const active = document.activeElement
    if (active && active !== mainRef.current && mainRef.current?.contains(active)) return

    window.scrollTo(0, 0)
    const heading = mainRef.current?.querySelector<HTMLElement>('h1')
    ;(heading ?? mainRef.current)?.focus({ preventScroll: true })
  }, [pathname])

  return (
    <div className="app">
      <a className="skip-link" href="#main">
        Skip to main content
      </a>

      <header className="sidebar">
        <Link to="/" className="brand">
          <BrandMark />
          <span className="brand__text">
            <span className="brand__name">Document Intelligence</span>
          </span>
        </Link>

        <nav className="nav" aria-label="Main">
          <ul className="nav__list">
            {NAV_ITEMS.map((item) => (
              <li key={item.to}>
                <NavLink to={item.to} end={item.end} className="nav__link">
                  <Icon name={item.icon} />
                  <span>{item.label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div className="sidebar__footer">
          <BackendStatus />
        </div>
      </header>

      <main id="main" className="main" ref={mainRef} tabIndex={-1}>
        <div className="main__inner">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
