from collections.abc import Sequence
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any, Literal


CURRENCY_CELL_RE = re.compile(
    r"^\$\s*([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.([0-9]{2}))?$"
)

REPORTED_PERCENT_FUNDED_RE = re.compile(
    r"\b(?:"
    r"percent\s+funded(?:\s+as\s+of\s+\S+)?"
    r"|current\s+(?:fund\s+)?balance\s+as\s+a\s+(?:%|percentage)\s+of\s+ideal\s+balance"
    r")\s*:?\s*(\d+(?:\.\d+)?)\s*%",
    re.IGNORECASE,
)

BUDGETED_MONTHLY_RE = re.compile(
    r"\bbudgeted(?:\s+monthly(?:\s+reserve)?\s+contribution)?\s*:?\s*"
    r"(\$\s*(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{2})?)",
    re.IGNORECASE,
)

RECOMMENDED_MONTHLY_RE = re.compile(
    r"\brecommended(?:\s+monthly(?:\s+reserve)?\s+contribution)?\s*:?\s*"
    r"(\$\s*(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{2})?)",
    re.IGNORECASE,
)

YEARLY_ROW_RE = re.compile(
    r"^(\d{4})\s+"
    r"(\$[0-9,]+(?:\.[0-9]{2})?)\s+"
    r"(\$[0-9,]+(?:\.[0-9]{2})?)\s+"
    r"(\d+)%\s+"
    r"(\$[0-9,]+(?:\.[0-9]{2})?)\s+"
    r"(\$[0-9,]+(?:\.[0-9]{2})?)\s+"
    r"(\$[0-9,]+(?:\.[0-9]{2})?)\s+"
    r"(\$[0-9,]+(?:\.[0-9]{2})?)\s+"
    r"(\$[0-9,]+(?:\.[0-9]{2})?|END)$"
)

# Column positions matching reserve_extraction.is_supported_component_header.
UL_CELL_INDEX = 3
RUL_CELL_INDEX = 4
IDEAL_BALANCE_CELL_INDEX = 7
CURRENT_BALANCE_CELL_INDEX = 8
MONTHLY_CELL_INDEX = 9


def _field(item: Any, name: str, default: Any = None) -> Any:
    if isinstance(item, dict):
        return item.get(name, default)
    return getattr(item, name, default)


def _format_money(value: Decimal) -> str:
    return format(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")


def _parse_currency(text: str | None) -> Decimal | None:
    if text is None:
        return None
    stripped = text.strip()
    match = CURRENCY_CELL_RE.fullmatch(stripped)
    if not match:
        return None
    whole = match.group(1).replace(",", "")
    cents = match.group(2) or "00"
    try:
        amount = Decimal(f"{whole}.{cents}")
    except InvalidOperation:
        return None
    return amount if amount.is_finite() else None


def _parse_nonneg_int(text: str | None) -> int | None:
    if text is None:
        return None
    stripped = text.strip()
    if not stripped.isdigit():
        return None
    return int(stripped)


def _classify_funding_band(percent: Decimal) -> Literal["weak", "fair", "strong"]:
    if percent <= Decimal("30"):
        return "weak"
    if percent < Decimal("70"):
        return "fair"
    return "strong"


def _clean_cell(cells: Sequence[str | None], index: int) -> str | None:
    if index >= len(cells):
        return None
    value = cells[index]
    if value is None:
        return None
    stripped = " ".join(value.split())
    return stripped or None


def _extract_summary_metrics(pages: Sequence[Any]) -> dict[str, dict | None]:
    reported_percent_funded = None
    budgeted_monthly = None
    recommended_monthly = None

    ordered_pages = sorted(pages, key=lambda page: int(_field(page, "page_number")))
    for page in ordered_pages:
        page_number = int(_field(page, "page_number"))
        text = _field(page, "text") or ""
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            if reported_percent_funded is None:
                match = REPORTED_PERCENT_FUNDED_RE.search(line)
                if match:
                    reported_percent_funded = {
                        "value": match.group(1),
                        "raw_value": f"{match.group(1)}%",
                        "page_number": page_number,
                        "evidence_snippet": line,
                    }

            if budgeted_monthly is None:
                match = BUDGETED_MONTHLY_RE.search(line)
                if match:
                    raw_amount = match.group(1).strip()
                    parsed = _parse_currency(raw_amount)
                    if parsed is not None:
                        budgeted_monthly = {
                            "value": _format_money(parsed),
                            "raw_value": raw_amount,
                            "page_number": page_number,
                            "evidence_snippet": line,
                        }

            if recommended_monthly is None:
                match = RECOMMENDED_MONTHLY_RE.search(line)
                if match:
                    raw_amount = match.group(1).strip()
                    parsed = _parse_currency(raw_amount)
                    if parsed is not None:
                        recommended_monthly = {
                            "value": _format_money(parsed),
                            "raw_value": raw_amount,
                            "page_number": page_number,
                            "evidence_snippet": line,
                        }

            if (
                reported_percent_funded is not None
                and budgeted_monthly is not None
                and recommended_monthly is not None
            ):
                break

    return {
        "reported_percent_funded": reported_percent_funded,
        "budgeted_monthly_contribution": budgeted_monthly,
        "recommended_monthly_contribution": recommended_monthly,
    }


def _extract_yearly_projections(pages: Sequence[Any]) -> tuple[int | None, list[dict]]:
    ordered_pages = sorted(pages, key=lambda page: int(_field(page, "page_number")))

    for page in ordered_pages:
        page_number = int(_field(page, "page_number"))
        text = _field(page, "text") or ""
        rows: list[dict] = []

        for raw_line in text.splitlines():
            line = raw_line.strip()
            match = YEARLY_ROW_RE.fullmatch(line)
            if not match:
                continue

            beg_ideal = _parse_currency(match.group(2))
            beg_reserve = _parse_currency(match.group(3))
            contributions = _parse_currency(match.group(5))
            interest = _parse_currency(match.group(6))
            expenses = _parse_currency(match.group(7))
            end_reserve = _parse_currency(match.group(8))
            end_ideal_token = match.group(9)
            end_ideal = (
                None if end_ideal_token == "END" else _parse_currency(end_ideal_token)
            )

            if any(
                val is None
                for val in (
                    beg_ideal,
                    beg_reserve,
                    contributions,
                    interest,
                    expenses,
                    end_reserve,
                )
            ):
                continue

            rows.append(
                {
                    "year": int(match.group(1)),
                    "beginning_fully_funded_balance": _format_money(beg_ideal),
                    "beginning_reserve_balance": _format_money(beg_reserve),
                    "beginning_percent_funded": int(match.group(4)),
                    "reserve_contributions": _format_money(contributions),
                    "interest_income": _format_money(interest),
                    "reserve_expenses": _format_money(expenses),
                    "ending_reserve_balance": _format_money(end_reserve),
                    "ending_fully_funded_balance": (
                        _format_money(end_ideal) if end_ideal is not None else None
                    ),
                    "page_number": page_number,
                    "evidence_snippet": line,
                }
            )

        if len(rows) >= 2:
            return page_number, rows

    return None, []


def summarize_reserve_health(
    *,
    document_id: int,
    components: Sequence[Any],
    pages: Sequence[Any],
    upcoming_horizon_years: int = 5,
) -> dict:
    """Aggregate reserve funding health, near-term due components, and summary cross-checks."""
    if not components:
        return {
            "document_id": document_id,
            "component_count": 0,
            "parsed_balance_count": 0,
            "skipped_balance_count": 0,
            "source_pages": [],
            "total_current_cost": "0.00",
            "total_ideal_balance": "0.00",
            "total_current_fund_balance": "0.00",
            "total_monthly_contribution": "0.00",
            "percent_funded": None,
            "funding_band": None,
            "reported_percent_funded": None,
            "budgeted_monthly_contribution": None,
            "recommended_monthly_contribution": None,
            "recommended_source": None,
            "monthly_contribution_gap": None,
            "annual_contribution_gap": None,
            "upcoming_horizon_years": upcoming_horizon_years,
            "upcoming_component_count": 0,
            "upcoming_nonzero_cost_count": 0,
            "upcoming_current_cost_total": "0.00",
            "upcoming_unparsed_rul_count": 0,
            "upcoming_components": [],
            "yearly_projection_page_number": None,
            "yearly_projection_5yr_expenses": None,
            "yearly_projections": [],
        }

    total_current_cost = Decimal("0.00")
    total_ideal_balance = Decimal("0.00")
    total_current_fund_balance = Decimal("0.00")
    total_monthly_contribution = Decimal("0.00")
    parsed_balance_count = 0
    skipped_balance_count = 0
    source_pages: set[int] = set()

    upcoming_components: list[dict] = []
    upcoming_current_cost_total = Decimal("0.00")
    upcoming_nonzero_cost_count = 0
    upcoming_unparsed_rul_count = 0

    for component in components:
        page_number = int(_field(component, "page_number"))
        table_number = int(_field(component, "table_number"))
        table_row_number = int(_field(component, "table_row_number"))
        source_pages.add(page_number)

        cost = Decimal(str(_field(component, "current_cost_normalized")))
        total_current_cost += cost

        cells = _field(component, "source_cells") or []
        ideal = _parse_currency(
            cells[IDEAL_BALANCE_CELL_INDEX] if len(cells) > IDEAL_BALANCE_CELL_INDEX else None
        )
        current = _parse_currency(
            cells[CURRENT_BALANCE_CELL_INDEX] if len(cells) > CURRENT_BALANCE_CELL_INDEX else None
        )
        monthly = _parse_currency(
            cells[MONTHLY_CELL_INDEX] if len(cells) > MONTHLY_CELL_INDEX else None
        )

        if ideal is not None and current is not None and monthly is not None:
            total_ideal_balance += ideal
            total_current_fund_balance += current
            total_monthly_contribution += monthly
            parsed_balance_count += 1
        else:
            skipped_balance_count += 1

        rul_years = _parse_nonneg_int(
            cells[RUL_CELL_INDEX] if len(cells) > RUL_CELL_INDEX else None
        )
        if rul_years is None:
            upcoming_unparsed_rul_count += 1
        elif rul_years < upcoming_horizon_years:
            upcoming_current_cost_total += cost
            if cost > Decimal("0.00"):
                upcoming_nonzero_cost_count += 1
            upcoming_components.append(
                {
                    "component_id": _field(component, "component_id"),
                    "component_name": " ".join(str(_field(component, "component_name")).split()),
                    "ul_raw": _clean_cell(cells, UL_CELL_INDEX),
                    "rul_years": rul_years,
                    "current_cost_raw": _field(component, "current_cost_raw"),
                    "current_cost_normalized": _format_money(cost),
                    "ideal_balance_normalized": _format_money(ideal) if ideal is not None else None,
                    "current_fund_balance_normalized": (
                        _format_money(current) if current is not None else None
                    ),
                    "monthly_contribution_normalized": (
                        _format_money(monthly) if monthly is not None else None
                    ),
                    "page_number": page_number,
                    "table_number": table_number,
                    "table_row_number": table_row_number,
                    "_sort_cost": cost,
                }
            )

    upcoming_components.sort(
        key=lambda item: (
            item["rul_years"],
            -item["_sort_cost"],
            item["page_number"],
            item["table_row_number"],
        )
    )
    for item in upcoming_components:
        item.pop("_sort_cost", None)

    percent_funded: str | None = None
    funding_band: Literal["weak", "fair", "strong"] | None = None
    if parsed_balance_count > 0 and total_ideal_balance > Decimal("0.00"):
        ratio = (total_current_fund_balance * Decimal("100")) / total_ideal_balance
        funding_band = _classify_funding_band(ratio)
        percent_funded = format(ratio.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP), ".1f")

    summary_metrics = _extract_summary_metrics(pages)
    budgeted = summary_metrics["budgeted_monthly_contribution"]
    recommended = summary_metrics["recommended_monthly_contribution"]

    recommended_source: Literal["summary_text", "component_schedule"] | None = None
    recommended_decimal: Decimal | None = None
    if recommended is not None:
        recommended_source = "summary_text"
        recommended_decimal = Decimal(recommended["value"])
    elif parsed_balance_count > 0:
        recommended_source = "component_schedule"
        recommended_decimal = total_monthly_contribution

    monthly_gap: str | None = None
    annual_gap: str | None = None
    if budgeted is not None and recommended_decimal is not None:
        gap = recommended_decimal - Decimal(budgeted["value"])
        monthly_gap = _format_money(gap)
        annual_gap = _format_money(gap * Decimal("12"))

    yearly_page_number, yearly_projections = _extract_yearly_projections(pages)
    yearly_5yr_expenses: str | None = None
    if yearly_projections:
        five_year_total = sum(
            (Decimal(row["reserve_expenses"]) for row in yearly_projections[:upcoming_horizon_years]),
            Decimal("0.00"),
        )
        yearly_5yr_expenses = _format_money(five_year_total)

    return {
        "document_id": document_id,
        "component_count": len(components),
        "parsed_balance_count": parsed_balance_count,
        "skipped_balance_count": skipped_balance_count,
        "source_pages": sorted(source_pages),
        "total_current_cost": _format_money(total_current_cost),
        "total_ideal_balance": _format_money(total_ideal_balance),
        "total_current_fund_balance": _format_money(total_current_fund_balance),
        "total_monthly_contribution": _format_money(total_monthly_contribution),
        "percent_funded": percent_funded,
        "funding_band": funding_band,
        "reported_percent_funded": summary_metrics["reported_percent_funded"],
        "budgeted_monthly_contribution": budgeted,
        "recommended_monthly_contribution": recommended,
        "recommended_source": recommended_source,
        "monthly_contribution_gap": monthly_gap,
        "annual_contribution_gap": annual_gap,
        "upcoming_horizon_years": upcoming_horizon_years,
        "upcoming_component_count": len(upcoming_components),
        "upcoming_nonzero_cost_count": upcoming_nonzero_cost_count,
        "upcoming_current_cost_total": _format_money(upcoming_current_cost_total),
        "upcoming_unparsed_rul_count": upcoming_unparsed_rul_count,
        "upcoming_components": upcoming_components,
        "yearly_projection_page_number": yearly_page_number,
        "yearly_projection_5yr_expenses": yearly_5yr_expenses,
        "yearly_projections": yearly_projections,
    }
