from decimal import Decimal

from app.services.reserve_health import summarize_reserve_health


def _make_component(
    *,
    component_id: str,
    component_name: str,
    ul: str | None,
    rul: str | None,
    cost: str,
    ideal: str | None,
    current: str | None,
    monthly: str | None,
    page_number: int = 2,
    table_number: int = 1,
    table_row_number: int = 2,
) -> dict:
    numeric_cost = cost.replace("$", "").replace(",", "")
    return {
        "component_id": component_id,
        "component_name": component_name,
        "current_cost_raw": cost,
        "current_cost_normalized": Decimal(numeric_cost),
        "page_number": page_number,
        "table_number": table_number,
        "table_row_number": table_row_number,
        "source_cells": [
            None,
            component_id,
            component_name,
            ul,
            rul,
            "1 unit",
            cost,
            ideal,
            current,
            monthly,
            None,
        ],
    }


def test_summarize_reserve_health_empty_components():
    result = summarize_reserve_health(
        document_id=1,
        components=[],
        pages=[{"page_number": 1, "text": "Budgeted $100\nPercent funded 50%"}],
    )

    assert result["document_id"] == 1
    assert result["component_count"] == 0
    assert result["percent_funded"] is None
    assert result["funding_band"] is None
    assert result["reported_percent_funded"] is None
    assert result["budgeted_monthly_contribution"] is None
    assert result["upcoming_components"] == []
    assert result["yearly_projections"] == []


def test_summarize_reserve_health_computes_band_gap_and_upcoming():
    components = [
        _make_component(
            component_id="101",
            component_name="Paving",
            ul="20",
            rul="3",
            cost="$40,000",
            ideal="$30,000",
            current="$10,000",
            monthly="$250.00",
            page_number=10,
            table_row_number=2,
        ),
        _make_component(
            component_id="102",
            component_name="Lights (Operating Expense)",
            ul="N/A",
            rul="0",
            cost="$0",
            ideal="$0",
            current="$0",
            monthly="$0.00",
            page_number=10,
            table_row_number=3,
        ),
        _make_component(
            component_id="103",
            component_name="Roof",
            ul="30",
            rul="12",
            cost="$100,000",
            ideal="$70,000",
            current="$35,000",
            monthly="$500.00",
            page_number=10,
            table_row_number=4,
        ),
    ]
    pages = [
        {
            "page_number": 3,
            "text": "Executive Summary\nPercent Funded as of 7/1/2025 45%",
        },
        {
            "page_number": 8,
            "text": (
                "Budgeted Monthly Reserve Contribution $400\n"
                "Recommended Monthly Reserve Contribution $750\n"
            ),
        },
    ]

    result = summarize_reserve_health(
        document_id=7,
        components=components,
        pages=pages,
    )

    assert result["component_count"] == 3
    assert result["parsed_balance_count"] == 3
    assert result["skipped_balance_count"] == 0
    assert result["source_pages"] == [10]
    assert result["total_current_cost"] == "140000.00"
    assert result["total_ideal_balance"] == "100000.00"
    assert result["total_current_fund_balance"] == "45000.00"
    assert result["total_monthly_contribution"] == "750.00"
    assert result["percent_funded"] == "45.0"
    assert result["funding_band"] == "fair"

    assert result["reported_percent_funded"] == {
        "value": "45",
        "raw_value": "45%",
        "page_number": 3,
        "evidence_snippet": "Percent Funded as of 7/1/2025 45%",
    }
    assert result["budgeted_monthly_contribution"]["value"] == "400.00"
    assert result["budgeted_monthly_contribution"]["page_number"] == 8
    assert result["recommended_monthly_contribution"]["value"] == "750.00"
    assert result["recommended_source"] == "summary_text"
    assert result["monthly_contribution_gap"] == "350.00"
    assert result["annual_contribution_gap"] == "4200.00"

    assert result["upcoming_component_count"] == 2
    assert result["upcoming_nonzero_cost_count"] == 1
    assert result["upcoming_current_cost_total"] == "40000.00"
    assert result["upcoming_unparsed_rul_count"] == 0
    # Sorted by rul_years ascending (0 before 3).
    assert [c["component_id"] for c in result["upcoming_components"]] == ["102", "101"]


def test_summarize_reserve_health_funding_bands_and_fallback_recommended():
    weak_component = _make_component(
        component_id="1",
        component_name="Fence",
        ul="10",
        rul="bad",
        cost="$10,000",
        ideal="$10,000",
        current="$3,000",
        monthly="$100",
    )
    weak_result = summarize_reserve_health(
        document_id=1,
        components=[weak_component],
        pages=[{"page_number": 1, "text": "Budgeted $150"}],
    )
    assert weak_result["percent_funded"] == "30.0"
    assert weak_result["funding_band"] == "weak"
    assert weak_result["recommended_source"] == "component_schedule"
    assert weak_result["monthly_contribution_gap"] == "-50.00"
    assert weak_result["upcoming_unparsed_rul_count"] == 1

    strong_component = _make_component(
        component_id="2",
        component_name="Gate",
        ul="15",
        rul="4",
        cost="$10,000",
        ideal="$10,000",
        current="$7,000",
        monthly="$100",
    )
    strong_result = summarize_reserve_health(
        document_id=2,
        components=[strong_component],
        pages=[],
    )
    assert strong_result["percent_funded"] == "70.0"
    assert strong_result["funding_band"] == "strong"
    assert strong_result["upcoming_component_count"] == 1


def test_summarize_reserve_health_skips_unparseable_balance_cells_and_parses_yearly():
    components = [
        _make_component(
            component_id="1",
            component_name="Valid",
            ul="10",
            rul="2",
            cost="$5,000",
            ideal="$5,000",
            current="$4,000",
            monthly="$50",
            table_row_number=2,
        ),
        _make_component(
            component_id="2",
            component_name="Missing cell",
            ul="10",
            rul="1",
            cost="$2,000",
            ideal="N/A",
            current="$0",
            monthly="$20",
            table_row_number=3,
        ),
    ]
    pages = [
        {
            "page_number": 11,
            "text": (
                "Yearly Summary\n"
                "2026 $6,651,449 $2,833,538 43% $636,000 $26,916 $944,425 $2,552,029 $6,307,979\n"
                "2027 $6,307,979 $2,552,029 40% $663,030 $28,968 $0 $3,244,027 $6,939,855\n"
                "2028 $6,939,855 $3,244,027 47% $691,209 $35,255 $160,435 $3,810,057 $7,438,718\n"
                "2029 $7,438,718 $3,810,057 51% $720,585 $41,785 $21,855 $4,550,573 $8,108,962\n"
                "2030 $8,108,962 $4,550,573 56% $751,210 $49,488 $0 $5,351,271 $8,835,912\n"
                "2055 $10,473,167 $10,543,319 101% $1,173,938 $110,749 $212,091 $11,615,915 END\n"
            ),
        }
    ]

    result = summarize_reserve_health(
        document_id=9,
        components=components,
        pages=pages,
    )

    assert result["parsed_balance_count"] == 1
    assert result["skipped_balance_count"] == 1
    assert result["total_current_cost"] == "7000.00"
    assert result["total_ideal_balance"] == "5000.00"
    assert result["yearly_projection_page_number"] == 11
    assert result["yearly_projection_5yr_expenses"] == "1126715.00"
    assert len(result["yearly_projections"]) == 6
    assert result["yearly_projections"][-1]["ending_fully_funded_balance"] is None
