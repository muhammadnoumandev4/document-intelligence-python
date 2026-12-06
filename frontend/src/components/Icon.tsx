import type { ReactElement } from 'react'

/** A small set of line icons drawn for this app (24×24 grid, 1.75px stroke). */
const PATHS = {
  overview: (
    <>
      <rect x="4" y="4" width="6.5" height="6.5" rx="1.5" />
      <rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5" />
      <rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5" />
      <rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5" />
    </>
  ),
  document: (
    <>
      <path d="M14 3.5H7.5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V8z" />
      <path d="M14 3.5V8h4.5" />
      <path d="M9 12.5h6M9 16h4" />
    </>
  ),
  search: (
    <>
      <circle cx="11" cy="11" r="6.25" />
      <path d="m19.5 19.5-4-4" />
    </>
  ),
  sum: <path d="M17 5H7.5l5.5 7-5.5 7H17" />,
  upload: (
    <>
      <path d="M12 15V4.5" />
      <path d="m7.5 9 4.5-4.5L16.5 9" />
      <path d="M4.5 14.5v3.5a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-3.5" />
    </>
  ),
  arrowLeft: (
    <>
      <path d="M19 12H5.5" />
      <path d="m11 18-6-6 6-6" />
    </>
  ),
  check: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="m8.5 12.25 2.5 2.5 4.75-5" />
    </>
  ),
  alert: (
    <>
      <path d="M10.4 4.6 3 17.4a1.85 1.85 0 0 0 1.6 2.8h14.8a1.85 1.85 0 0 0 1.6-2.8L13.6 4.6a1.85 1.85 0 0 0-3.2 0z" />
      <path d="M12 9.5v4" />
      <path d="M12 16.75h.01" />
    </>
  ),
  info: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 11v5" />
      <path d="M12 7.75h.01" />
    </>
  ),
  copy: (
    <>
      <rect x="9" y="9" width="10.5" height="10.5" rx="2" />
      <path d="M15 9V6.5a2 2 0 0 0-2-2H6.5a2 2 0 0 0-2 2V13a2 2 0 0 0 2 2H9" />
    </>
  ),
  refresh: (
    <>
      <path d="M19.5 12a7.5 7.5 0 1 1-2.2-5.3" />
      <path d="M19.5 4.5v4.25h-4.25" />
    </>
  ),
  chevronDown: <path d="m6.5 9.5 5.5 5.5 5.5-5.5" />,
  close: <path d="M6.5 6.5l11 11M17.5 6.5l-11 11" />,
} satisfies Record<string, ReactElement>

export type IconName = keyof typeof PATHS

interface IconProps {
  name: IconName
  size?: number
  className?: string
}

/** Decorative icon: hidden from screen readers, so pair it with visible text or a label. */
export function Icon({ name, size = 18, className }: IconProps) {
  return (
    <svg
      className={className ? `icon ${className}` : 'icon'}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {PATHS[name]}
    </svg>
  )
}

/** The product mark: a page with one highlighted line, i.e. a value found in a document. */
export function BrandMark({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <rect width="32" height="32" rx="8" fill="var(--color-accent)" />
      <path
        d="M10.5 6.5h8l4.5 4.5v13.5a1 1 0 0 1-1 1H10.5a1 1 0 0 1-1-1v-17a1 1 0 0 1 1-1z"
        fill="#fff"
      />
      <path d="M18.5 6.5V11H23" fill="none" stroke="var(--color-accent)" strokeOpacity=".3" strokeWidth="1.2" />
      <rect x="12" y="13.6" width="8.5" height="1.5" rx=".75" fill="#A9BDBA" />
      <rect x="11.4" y="16.8" width="9.7" height="2.8" rx=".7" fill="#8FD3C7" />
      <rect x="12" y="21.3" width="5.5" height="1.5" rx=".75" fill="#A9BDBA" />
    </svg>
  )
}
