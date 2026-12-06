/**
 * TypeScript shapes of the FastAPI responses.
 *
 * Each interface mirrors a Pydantic schema in backend/app/schemas/ (or, for the
 * search routes that have no response_model, the columns their SQL selects).
 * If a backend schema changes, update the matching interface here.
 */

/** GET /documents → list of DocumentResponse (schemas/document.py) */
export interface DocumentSummary {
  id: number
  filename: string
  sha256: string
  text_status: TextStatus | null
  field_count: number
  reserve_component_count: number
  needs_review_count: number
}

/** How much digital text the backend found across a PDF's pages. */
export type TextStatus = 'text_extracted' | 'partial_text' | 'no_text'

/** POST /documents/upload → UploadResponse (schemas/upload.py) */
export interface UploadResult {
  id: number
  filename: string
  text_status: TextStatus
  /** 1-based page numbers where no text was extracted. */
  pages_without_text: number[]
  ai_status: 'not_requested' | 'not_configured' | 'not_needed' | 'no_text' | 'extracted' | 'no_valid_result' | 'failed'
}

export interface UploadConfiguration {
  max_upload_mib: number
  max_upload_bytes: number
}

/** GET /documents/{id}/fields → list of ExtractedFieldResponse (schemas/extracted_field.py) */
export interface ExtractedField {
  field_name: string
  raw_value: string
  normalized_value: string | null
  page_number: number
  evidence_snippet: string
  extraction_method: string
  text_source: string | null
  review_status: string
}

/** GET /documents/{id}/reserve-components → list of ReserveComponentResponse (schemas/reserve_component.py) */
export interface ReserveComponent {
  component_id: string
  component_name: string
  current_cost_raw: string
  /** Decimal serialized as a string, e.g. "3684163.00". */
  current_cost_normalized: string
  page_number: number
  table_number: number
  table_row_number: number
  /** Every cell of the source table row, exactly as extracted. */
  source_cells: (string | null)[]
  review_status: string
}

/** GET /search?q= → rows selected from extracted_fields (api/search.py) */
export interface FieldSearchResult {
  document_id: number
  field_name: string
  raw_value: string
  page_number: number
  evidence_snippet: string
}

/** GET /search/pages?q= → rows selected from document_pages (api/search.py) */
export interface PageSearchResult {
  document_id: number
  page_number: number
  /** Full extracted text of the matching page. */
  text: string
}

/** GET /analytics/invoice-totals → InvoiceTotalsResponse (schemas/analytics.py) */
export interface InvoiceTotals {
  invoice_count: number
  /** Decimal serialized as a string, e.g. "4651.71". */
  invoice_total: string
  skipped_count: number
}

/** GET /health and GET /health/database */
export interface HealthResponse {
  status: string
}
