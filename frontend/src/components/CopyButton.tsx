import { useEffect, useState } from 'react'
import { Icon } from './Icon'

/** Copies a value to the clipboard. Hidden where the Clipboard API isn't available. */
export function CopyButton({ value, label }: { value: string; label: string }) {
  const [result, setResult] = useState<'idle' | 'copied' | 'failed'>('idle')

  useEffect(() => {
    if (result === 'idle') return
    const timer = setTimeout(() => setResult('idle'), 2000)
    return () => clearTimeout(timer)
  }, [result])

  if (typeof navigator === 'undefined' || !navigator.clipboard) return null

  async function copy() {
    try {
      await navigator.clipboard.writeText(value)
      setResult('copied')
    } catch {
      setResult('failed')
    }
  }

  return (
    <>
      <button type="button" className="btn btn--ghost btn--sm" onClick={copy}>
        <Icon name={result === 'copied' ? 'check' : 'copy'} size={16} />
        {result === 'copied' ? 'Copied' : result === 'failed' ? 'Copy failed' : 'Copy'}
        <span className="sr-only"> {label}</span>
      </button>
      <span className="sr-only" role="status">
        {result === 'copied' ? `${label} copied to clipboard` : ''}
      </span>
    </>
  )
}
