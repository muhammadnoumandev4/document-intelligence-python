import { Fragment } from 'react'

/**
 * Renders a filename that can wrap after "_", "-" or "." on narrow screens
 * instead of breaking mid-word. The <wbr> hints don't change the text itself.
 */
export function FileName({ name }: { name: string }) {
  const parts = name.split(/(?<=[_.-])/)
  return (
    <>
      {parts.map((part, index) => (
        <Fragment key={index}>
          {index > 0 && <wbr />}
          {part}
        </Fragment>
      ))}
    </>
  )
}
