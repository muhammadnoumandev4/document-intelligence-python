import re
from decimal import Decimal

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

def extract_invoice_total(pages: list[dict]) -> dict | None:
    pattern = r"Total:\s*(\$(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)\.[0-9]{2})"

    for page in pages:
        for line in page["text"].splitlines():
            match = re.fullmatch(pattern, line.strip(), flags=re.IGNORECASE)

            if match:
                raw_value = match.group(1)
                amount = Decimal(raw_value[1:].replace(",", ""))

                return {
                    "field_name": "invoice_total",
                    "raw_value": raw_value,
                    "normalized_value": format(amount, "f"),
                    "page_number": page["page_number"],
                    "evidence_snippet": line,
                    "extraction_method": "rule",
                }

    return None