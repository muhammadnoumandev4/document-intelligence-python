def extract_invoice_number(pages: list[dict]) -> dict | None:
    for page in pages:
        for line in page["text"].splitlines():
            if line.lower().startswith("invoice number:"):
                raw_value = line.split(":", 1)[1].strip()

                if not raw_value:
                    continue

                return {
                    "field_name": "invoice_number",
                    "raw_value": raw_value,
                    "normalized_value": raw_value,
                    "page_number": page["page_number"],
                    "evidence_snippet": line,
                    "extraction_method": "rule",
                }

    return None