def test_summarize_invoice_totals():
    from app.services.spending_analytics import summarize_invoice_totals

    fields = [
        {
            "document_id": 1,
            "field_name": "invoice_total",
            "normalized_value": "1250.00",
        },
        {
            "document_id": 2,
            "field_name": "invoice_total",
            "normalized_value": "3401.71",
        },
        {
            "document_id": 3,
            "field_name": "total_assets",
            "normalized_value": "109866",
        },
    ]

    result = summarize_invoice_totals(fields)

    assert result["invoice_count"] == 2
    assert result["invoice_total"] == "4651.71"

def test_summarize_invoice_totals_reports_missing_values():
    from app.services.spending_analytics import summarize_invoice_totals

    fields = [
        {
            "document_id": 1,
            "field_name": "invoice_total",
            "normalized_value": "1250.00",
        },
        {
            "document_id": 2,
            "field_name": "invoice_total",
            "normalized_value": None,
        },
    ]

    result = summarize_invoice_totals(fields)

    assert result["invoice_count"] == 1
    assert result["invoice_total"] == "1250.00"
    assert result["skipped_count"] == 1
def test_summarize_invoice_totals_reports_invalid_values():
    from app.services.spending_analytics import summarize_invoice_totals

    fields = [
        {
            "document_id": 1,
            "field_name": "invoice_total",
            "normalized_value": "1250.00",
        },
        {
            "document_id": 2,
            "field_name": "invoice_total",
            "normalized_value": "not-a-number",
        },
        {
            "document_id": 3,
            "field_name": "invoice_total",
            "normalized_value": "NaN",
        },
    ]
    result = summarize_invoice_totals(fields)

    assert result["invoice_count"] == 1
    assert result["invoice_total"] == "1250.00"
    assert result["skipped_count"] == 2

def test_summarize_skips_duplicate_totals_for_same_document():
    from app.services.spending_analytics import summarize_invoice_totals

    fields = [
        {
            "document_id": 1,
            "field_name": "invoice_total",
            "normalized_value": "100.00",
        },
        {
            "document_id": 1,
            "field_name": "invoice_total",
            "normalized_value": "150.00",
        },
        {
            "document_id": 2,
            "field_name": "invoice_total",
            "normalized_value": "200.00",
        },
    ]

    result = summarize_invoice_totals(fields)

    assert result["invoice_count"] == 1
    assert result["invoice_total"] == "200.00"
    assert result["skipped_count"] == 2