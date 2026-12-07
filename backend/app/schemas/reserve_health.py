from typing import Literal

from pydantic import BaseModel


class ReserveTextEvidence(BaseModel):
    value: str
    raw_value: str
    page_number: int
    evidence_snippet: str


class UpcomingReserveComponent(BaseModel):
    component_id: str
    component_name: str
    ul_raw: str | None
    rul_years: int
    current_cost_raw: str
    current_cost_normalized: str
    ideal_balance_normalized: str | None
    current_fund_balance_normalized: str | None
    monthly_contribution_normalized: str | None
    page_number: int
    table_number: int
    table_row_number: int


class YearlyReserveProjection(BaseModel):
    year: int
    beginning_fully_funded_balance: str
    beginning_reserve_balance: str
    beginning_percent_funded: int
    reserve_contributions: str
    interest_income: str
    reserve_expenses: str
    ending_reserve_balance: str
    ending_fully_funded_balance: str | None
    page_number: int
    evidence_snippet: str


class ReserveHealthResponse(BaseModel):
    document_id: int
    component_count: int
    parsed_balance_count: int
    skipped_balance_count: int
    source_pages: list[int]
    total_current_cost: str
    total_ideal_balance: str
    total_current_fund_balance: str
    total_monthly_contribution: str
    percent_funded: str | None
    funding_band: Literal["weak", "fair", "strong"] | None
    reported_percent_funded: ReserveTextEvidence | None
    budgeted_monthly_contribution: ReserveTextEvidence | None
    recommended_monthly_contribution: ReserveTextEvidence | None
    recommended_source: Literal["summary_text", "component_schedule"] | None
    monthly_contribution_gap: str | None
    annual_contribution_gap: str | None
    upcoming_horizon_years: int
    upcoming_component_count: int
    upcoming_nonzero_cost_count: int
    upcoming_current_cost_total: str
    upcoming_unparsed_rul_count: int
    upcoming_components: list[UpcomingReserveComponent]
    yearly_projection_page_number: int | None
    yearly_projection_5yr_expenses: str | None
    yearly_projections: list[YearlyReserveProjection]
