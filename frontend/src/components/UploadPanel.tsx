import { useEffect, useRef, useState, type ChangeEvent, type DragEvent } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import type { UploadResult } from '../api/types'
import { useResource } from '../hooks/useResource'
import { formatBytes, formatCount, formatPageList } from '../lib/format'
import { checkPdfFile, describeUploadError } from '../lib/upload'
import { FileName } from './FileName'
import { Icon } from './Icon'
import { TextStatusLabel } from './StatusLabel'
import './UploadPanel.css'

/** Every state the panel can be in, from choosing a file to seeing the result. */
type Phase =
  | { name: 'empty' }
  | { name: 'checking'; file: File }
  | { name: 'ready'; file: File }
  | { name: 'invalid'; file: File; problem: string }
  | { name: 'uploading'; file: File; useOcr: boolean; progress: number }
  | { name: 'processing'; file: File; useOcr: boolean }
  | {
      name: 'done'
      file: File
      useOcr: boolean
      result: UploadResult
      matchedExisting: boolean
      retriedWithOcr: boolean
      attempt: number
    }
  | { name: 'failed'; file: File; useOcr: boolean; message: string; hint: string | null }

interface UploadPanelProps {
  /** Called after a successful upload so the page can refresh its document list. */
  onUploaded: (result: UploadResult, matchedExisting: boolean) => void
  /** Scroll to the panel and focus the file picker when it first renders. */
  autoFocus?: boolean
}

function hasFiles(event: DragEvent): boolean {
  return Array.from(event.dataTransfer.types).includes('Files')
}

export function UploadPanel({ onUploaded, autoFocus = false }: UploadPanelProps) {
  const uploadConfig = useResource('upload-configuration', (signal) => api.uploadConfiguration(signal))
  const [phase, setPhase] = useState<Phase>({ name: 'empty' })
  const [useOcr, setUseOcr] = useState(false)
  const [useAi, setUseAi] = useState(false)
  const [dragDepth, setDragDepth] = useState(0)
  const [notice, setNotice] = useState<string | null>(null)
  const panelRef = useRef<HTMLElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const selectionRef = useRef(0) // Lets a slow file check notice it has been superseded.
  const attemptRef = useRef(0)

  const busy = phase.name === 'uploading' || phase.name === 'processing'
  const isDragging = dragDepth > 0 && !busy

  useEffect(() => {
    if (!autoFocus) return
    panelRef.current?.scrollIntoView({ block: 'start' })
    inputRef.current?.focus({ preventScroll: true })
  }, [autoFocus])

  // A PDF dropped next to the drop zone would make the browser open it and
  // leave the app, so file drops are ignored everywhere else on the page.
  useEffect(() => {
    const ignoreFileDrop = (event: globalThis.DragEvent) => {
      if (event.dataTransfer?.types.includes('Files')) event.preventDefault()
    }
    const resetDrag = () => setDragDepth(0)
    window.addEventListener('dragover', ignoreFileDrop)
    window.addEventListener('drop', ignoreFileDrop)
    window.addEventListener('drop', resetDrag)
    window.addEventListener('dragend', resetDrag)
    return () => {
      window.removeEventListener('dragover', ignoreFileDrop)
      window.removeEventListener('drop', ignoreFileDrop)
      window.removeEventListener('drop', resetDrag)
      window.removeEventListener('dragend', resetDrag)
    }
  }, [])

  async function selectFile(file: File) {
    const selection = ++selectionRef.current
    setPhase({ name: 'checking', file })
    const problem = await checkPdfFile(file, uploadConfig.data?.max_upload_bytes)
    if (selection !== selectionRef.current) return
    setPhase(problem ? { name: 'invalid', file, problem } : { name: 'ready', file })
  }

  async function upload(file: File, withOcr: boolean, retriedWithOcr = false) {
    const attempt = ++attemptRef.current
    setNotice(null)
    setPhase({ name: 'uploading', file, useOcr: withOcr, progress: 0 })

    // The backend returns the existing record when a file's SHA-256 is already
    // stored. Knowing which IDs existed beforehand lets the result say so.
    const knownIds = await api.listDocuments().then(
      (documents) => new Set(documents.map((document) => document.id)),
      () => null,
    )

    try {
      const result = await api.uploadDocument(file, {
        useOcr: withOcr,
        useAi,
        onProgress: (progress) =>
          setPhase((current) => (current.name === 'uploading' ? { ...current, progress } : current)),
        onSent: () =>
          setPhase((current) =>
            current.name === 'uploading' ? { name: 'processing', file, useOcr: withOcr } : current,
          ),
      })
      const matchedExisting = knownIds?.has(result.id) ?? false
      setPhase({ name: 'done', file, useOcr: withOcr, result, matchedExisting, retriedWithOcr, attempt })
      onUploaded(result, matchedExisting)
    } catch (error) {
      setPhase({ name: 'failed', file, useOcr: withOcr, ...describeUploadError(error, withOcr) })
    }
  }

  function reset() {
    selectionRef.current += 1
    setNotice(null)
    setPhase({ name: 'empty' })
    inputRef.current?.focus()
  }

  function handleInputChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = '' // Allows choosing the same file again later.
    if (!file) return
    setNotice(null)
    void selectFile(file)
  }

  function handleDragEnter(event: DragEvent) {
    if (!hasFiles(event)) return
    event.preventDefault()
    setDragDepth((depth) => depth + 1)
  }

  function handleDragOver(event: DragEvent) {
    if (!hasFiles(event)) return
    event.preventDefault()
    event.dataTransfer.dropEffect = busy ? 'none' : 'copy'
  }

  function handleDragLeave(event: DragEvent) {
    if (!hasFiles(event)) return
    setDragDepth((depth) => Math.max(0, depth - 1))
  }

  function handleDrop(event: DragEvent) {
    event.preventDefault()
    setDragDepth(0)
    if (busy) return
    const files = Array.from(event.dataTransfer.files)
    const [first] = files
    if (!first) return
    setNotice(
      files.length > 1
        ? `${files.length} files were dropped. Only the first one, ${first.name}, was selected.`
        : null,
    )
    void selectFile(first)
  }

  const liveMessage = describePhase(phase)

  return (
    <section ref={panelRef} className="panel upload" aria-labelledby="upload-title">
      <div className="panel__header">
        <h2 id="upload-title" className="panel__title">
          Upload a PDF
        </h2>
      </div>

      <div className="upload__grid">
        <div className="upload__drop">
          <input
            ref={inputRef}
            id="pdf-file"
            className="file-input"
            type="file"
            accept="application/pdf,.pdf"
            disabled={busy}
            onChange={handleInputChange}
            aria-label="Choose a PDF to upload"
            aria-describedby="pdf-file-hint"
          />
          <label
            htmlFor="pdf-file"
            className={isDragging ? 'dropzone is-dragging' : 'dropzone'}
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <span className="dropzone__glyph">
              <Icon name="upload" size={22} />
            </span>
            <span className="dropzone__title">
              {isDragging ? (
                'Release to select this PDF'
              ) : (
                <>
                  Drag a PDF here or <span className="dropzone__browse">choose a file</span>
                </>
              )}
            </span>
            <span id="pdf-file-hint" className="dropzone__hint">
              {uploadConfig.data
                ? `PDF only, up to ${uploadConfig.data.max_upload_mib} MiB, one file at a time`
                : 'PDF only, one file at a time. The server checks the upload size.'}
            </span>
          </label>
        </div>

        <div className="upload__options">
          <div className="checkbox">
            <input
              id="use-ocr"
              type="checkbox"
              checked={useOcr}
              disabled={busy}
              onChange={(event) => setUseOcr(event.target.checked)}
              aria-describedby="use-ocr-help"
            />
            <label htmlFor="use-ocr">Use OCR for pages without text</label>
          </div>
          <p id="use-ocr-help" className="checkbox__help">
            Reads pages that have no digital text. Requires Tesseract and Poppler on the backend
            host, and makes uploads slower.
          </p>
          <div className="checkbox">
            <input id="use-ai" type="checkbox" checked={useAi} disabled={busy}
              onChange={(event) => setUseAi(event.target.checked)} aria-describedby="use-ai-help" />
            <label htmlFor="use-ai">Use Gemini for missing contract number</label>
          </div>
          <p id="use-ai-help" className="checkbox__help">
            If no contract number is found, the first five pages containing text are sent to Google.
            Results require review. Requires a configured Gemini API key.
          </p>
          <p className="upload__scope">
            The current rules extract invoice numbers, invoice totals, balance-sheet total assets
            and reserve-study component tables in one supported layout.
          </p>
        </div>
      </div>

      <p className="sr-only" role="status">
        {liveMessage}
      </p>

      {notice && (
        <p className="upload__notice">
          <Icon name="info" size={16} />
          {notice}
        </p>
      )}

      {phase.name !== 'empty' && (
        <div className="upload__status">
          {phase.name === 'done' ? (
            <>
            {phase.result.ai_status !== 'not_requested' && (
              <p role="status">Gemini fallback: {phase.result.ai_status.replaceAll('_', ' ')}</p>
            )}
            <UploadOutcome
              phase={phase}
              onUploadAgainWithOcr={() => {
                setUseOcr(true)
                void upload(phase.file, true, true)
              }}
              onUploadAnother={reset}
            />
            </>
          ) : (
            <>
              <FileRow
                file={phase.file}
                invalid={phase.name === 'invalid'}
                onRemove={busy ? undefined : reset}
              />

              {phase.name === 'checking' && <p className="upload__message">Checking the file…</p>}

              {phase.name === 'invalid' && (
                <p className="upload__problem">
                  <Icon name="alert" size={16} />
                  {phase.problem}
                </p>
              )}

              {phase.name === 'ready' && (
                <div className="upload__actions">
                  <button
                    type="button"
                    className="btn btn--primary"
                    onClick={() => void upload(phase.file, useOcr)}
                  >
                    <Icon name="upload" size={16} />
                    Upload and extract
                  </button>
                  <span className="upload__message">
                    {useOcr ? 'OCR is on for pages without text.' : 'OCR is off.'}
                  </span>
                </div>
              )}

              {phase.name === 'uploading' && (
                <ProgressBar
                  value={phase.progress}
                  label={`Uploading… ${Math.round(phase.progress * 100)}%`}
                />
              )}

              {phase.name === 'processing' && (
                <ProgressBar
                  label={
                    phase.useOcr
                      ? 'Extracting text and fields. OCR is on, so this can take a minute or more.'
                      : 'Extracting text and fields…'
                  }
                />
              )}

              {phase.name === 'failed' && (
                <div className="upload__failure" role="alert">
                  <p className="upload__failure-title">Upload failed</p>
                  <p>{phase.message}</p>
                  {phase.hint && <p className="upload__failure-hint">{phase.hint}</p>}
                  <div className="upload__actions">
                    <button
                      type="button"
                      className="btn btn--primary"
                      onClick={() => void upload(phase.file, useOcr)}
                    >
                      Try again
                    </button>
                    <button
                      type="button"
                      className="btn btn--secondary"
                      onClick={() => inputRef.current?.click()}
                    >
                      Choose another file
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </section>
  )
}

/** Short sentence for screen readers whenever the upload phase changes. */
function describePhase(phase: Phase): string {
  switch (phase.name) {
    case 'empty':
    case 'checking':
      return ''
    case 'ready':
      return `${phase.file.name} is ready to upload.`
    case 'invalid':
      return `${phase.file.name} can’t be uploaded. ${phase.problem}`
    case 'uploading':
      return `Uploading ${phase.file.name}.`
    case 'processing':
      return 'Upload complete. Extracting text and fields.'
    case 'done':
      return `Finished processing ${phase.result.filename}.`
    case 'failed':
      return '' // The failure box uses role="alert" and announces itself.
  }
}

function FileRow({
  file,
  invalid,
  onRemove,
}: {
  file: File
  invalid: boolean
  onRemove?: () => void
}) {
  return (
    <div className={invalid ? 'file-row is-invalid' : 'file-row'}>
      <Icon name="document" className="file-row__icon" />
      <div className="file-row__text">
        <span className="file-row__name">
          <FileName name={file.name} />
        </span>
        <span className="file-row__meta">{formatBytes(file.size)}</span>
      </div>
      {onRemove && (
        <button type="button" className="btn btn--ghost btn--sm" onClick={onRemove}>
          <Icon name="close" size={16} />
          Remove
          <span className="sr-only"> {file.name}</span>
        </button>
      )}
    </div>
  )
}

/** Determinate when `value` (0–1) is given, otherwise an indeterminate "working" bar. */
function ProgressBar({ value, label }: { value?: number; label: string }) {
  const percent = value === undefined ? undefined : Math.round(value * 100)
  return (
    <div className="progress">
      <div
        className="progress__track"
        role="progressbar"
        aria-label={label}
        aria-valuemin={percent === undefined ? undefined : 0}
        aria-valuemax={percent === undefined ? undefined : 100}
        aria-valuenow={percent}
      >
        <div
          className={percent === undefined ? 'progress__bar is-indeterminate' : 'progress__bar'}
          style={percent === undefined ? undefined : { width: `${percent}%` }}
        />
      </div>
      <p className="progress__label">{label}</p>
    </div>
  )
}

function textGapMessage(result: UploadResult, usedOcr: boolean): string {
  const count = result.pages_without_text.length
  const which =
    result.text_status === 'no_text'
      ? 'No page returned any text.'
      : `${count === 1 ? 'Page' : 'Pages'} ${formatPageList(result.pages_without_text)} returned no text.`
  const why =
    count === 1
      ? 'A page without text may be a scanned image, or it may be blank.'
      : 'Pages without text may be scanned images, or they may be blank.'
  const next = usedOcr
    ? 'OCR ran on these pages and still found no text.'
    : 'Uploading again with OCR turned on will try to read them.'
  return `${which} ${why} ${next}`
}

function UploadOutcome({
  phase,
  onUploadAgainWithOcr,
  onUploadAnother,
}: {
  phase: Extract<Phase, { name: 'done' }>
  onUploadAgainWithOcr: () => void
  onUploadAnother: () => void
}) {
  const { result, matchedExisting, retriedWithOcr, useOcr, attempt } = phase
  const missing = result.pages_without_text

  // The upload response has no field counts, so ask the API what was stored.
  const counts = useResource(`upload-counts/${result.id}/${attempt}`, async (signal) => {
    const [fields, components] = await Promise.all([
      api.listFields(result.id, signal),
      api.listReserveComponents(result.id, signal),
    ])
    return {
      fields: fields.length,
      components: components.length,
      needsReview: [...fields, ...components].filter((item) => item.review_status === 'needs_review').length,
    }
  })

  const title = retriedWithOcr
    ? 'Uploaded again with OCR'
    : matchedExisting
      ? 'Matched an existing document'
      : 'Document processed'

  return (
    <div className="outcome">
      <div className="outcome__head">
        <span className="outcome__icon">
          <Icon name="check" size={20} />
        </span>
        <div className="outcome__heading">
          <p className="outcome__title">{title}</p>
          <p className="outcome__file">
            <span className="outcome__filename">
              <FileName name={result.filename} />
            </span>
            <span className="outcome__id">Document {result.id}</span>
          </p>
        </div>
      </div>

      <dl className="outcome__facts">
        <div>
          <dt>Text status</dt>
          <dd>
            <TextStatusLabel status={result.text_status} />
            <code className="enum">{result.text_status}</code>
          </dd>
        </div>
        <div>
          <dt>Pages without text</dt>
          <dd>{missing.length === 0 ? 'None' : formatPageList(missing)}</dd>
        </div>
        <div>
          <dt>Extracted results</dt>
          <dd>
            {counts.status === 'success' && counts.data
              ? `${formatCount(counts.data.fields, 'field')}, ${formatCount(counts.data.components, 'reserve component')}`
              : counts.status === 'error'
                ? 'Counts unavailable'
                : 'Checking…'}
          </dd>
        </div>
      </dl>

      {counts.status === 'success' && counts.data && (
        <p className="outcome__note">
          {counts.data.needsReview > 0
            ? `Review required for ${formatCount(counts.data.needsReview, 'result')}.`
            : counts.data.fields + counts.data.components === 0 && result.text_status !== 'no_text'
              ? 'No supported fields or reserve components found in the extracted text.'
              : counts.data.fields + counts.data.components === 0
                ? 'No fields or reserve components extracted.'
                : 'No results are marked needs review.'}
        </p>
      )}

      {matchedExisting && !retriedWithOcr && (
        <p className="outcome__note">
          This file has the same SHA-256 fingerprint as document {result.id}, so the backend
          returned that record instead of creating a new one.
        </p>
      )}
      {missing.length > 0 && <p className="outcome__note">{textGapMessage(result, useOcr)}</p>}

      <div className="upload__actions">
        <Link to={`/documents/${result.id}`} className="btn btn--primary">
          Review extracted data
        </Link>
        {missing.length > 0 && !useOcr && (
          <button type="button" className="btn btn--secondary" onClick={onUploadAgainWithOcr}>
            Upload again with OCR
          </button>
        )}
        <button type="button" className="btn btn--ghost" onClick={onUploadAnother}>
          Upload another PDF
        </button>
      </div>
    </div>
  )
}
