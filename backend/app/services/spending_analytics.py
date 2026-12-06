from collections import Counter
from decimal import Decimal, InvalidOperation


def summarize_invoice_totals(fields: list[dict]) -> dict:
    invoice_fields = [
        field
        for field in fields
        if field["field_name"] == "invoice_total"
    ]

    counts_by_document = Counter(
        field["document_id"]
        for field in invoice_fields
    )

    invoice_count = 0
    invoice_total = Decimal("0.00")
    skipped_count = 0

    for field in invoice_fields:
        if counts_by_document[field["document_id"]] > 1:
            skipped_count += 1
            continue

        value = field["normalized_value"]

        if value is None:
            skipped_count += 1
            continue

        try:
            amount = Decimal(value)
        except InvalidOperation:
            skipped_count += 1
            continue

        if not amount.is_finite():
            skipped_count += 1
            continue

        invoice_total += amount
        invoice_count += 1

    return {
        "invoice_count": invoice_count,
        "invoice_total": format(invoice_total, ".2f"),
        "skipped_count": skipped_count,
    }