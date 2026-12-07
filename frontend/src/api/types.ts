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

export type FundingBand = 'weak' | 'fair' | 'strong'

export interface ReserveTextEvidence {
  value: string
  raw_value: string
  page_number: number
  evidence_snippet: string
}

export interface UpcomingReserveComponent {
  component_id: string
  component_name: string
  ul_raw: string | null
  rul_years: number
  current_cost_raw: string
  current_cost_normalized: string
  ideal_balance_normalized: string | null
  current_fund_balance_normalized: string | null
  monthly_contribution_normalized: string | null
  page_number: number
  table_number: number
  table_row_number: number
}

export interface YearlyReserveProjection {
  year: number
  beginning_fully_funded_balance: string
  beginning_reserve_balance: string
  beginning_percent_funded: number
  reserve_contributions: string
  interest_income: string
  reserve_expenses: string
  ending_reserve_balance: string
  ending_fully_funded_balance: string | null
  page_number: number
  evidence_snippet: string
}

/** GET /documents/{id}/reserve-health → ReserveHealthResponse (schemas/reserve_health.py) */
export interface ReserveHealth {
  document_id: number
  component_count: number
  parsed_balance_count: number
  skipped_balance_count: number
  source_pages: number[]
  total_current_cost: string
  total_ideal_balance: string
  total_current_fund_balance: string
  total_monthly_contribution: string
  percent_funded: string | null
  funding_band: FundingBand | null
  reported_percent_funded: ReserveTextEvidence | null
  budgeted_monthly_contribution: ReserveTextEvidence | null
  recommended_monthly_contribution: ReserveTextEvidence | null
  recommended_source: 'summary_text' | 'component_schedule' | null
  monthly_contribution_gap: string | null
  annual_contribution_gap: string | null
  upcoming_horizon_years: number
  upcoming_component_count: number
  upcoming_nonzero_cost_count: number
  upcoming_current_cost_total: string
  upcoming_unparsed_rul_count: number
  upcoming_components: UpcomingReserveComponent[]
  yearly_projection_page_number: number | null
  yearly_projection_5yr_expenses: string | null
  yearly_projections: YearlyReserveProjection[]
}

/** GET /health and GET /health/database */
export interface HealthResponse {
  status: string
}
