import re
from decimal import Decimal

def extract_invoice_total(pages: list[dict]) -> dict | None:
    amount_pattern = r"\$\s*(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)\.[0-9]{2}"

    for page in pages:
        lines = page["text"].splitlines()

        for index, line in enumerate(lines):
            same_line = re.fullmatch(
                rf"(?:Total:|Invoice Amount)\s*({amount_pattern})",
                line.strip(),
                flags=re.IGNORECASE,
            )

            if same_line:
                raw_value = same_line.group(1)
                evidence = line

            elif line.strip().lower() == "total" and index + 1 < len(lines):
                next_line = lines[index + 1]
                next_line_amount = re.fullmatch(amount_pattern, next_line.strip())

                if not next_line_amount:
                    continue

                raw_value = next_line_amount.group(0)
                evidence = line + "\n" + next_line
            elif (
                re.search(
                    r"\battached\s+invoice\s*#\s*[A-Za-z0-9][A-Za-z0-9-]*\b",
                    line,
                    flags=re.IGNORECASE,
                )
                and index + 1 < len(lines)
                and not line.rstrip().endswith((".", "!", "?"))
            ):
                next_line = lines[index + 1]
                evidence = line + "\n" + next_line

                if evidence.count("$") != 1:
                    continue

                amount_match = re.search(
                    rf"\bin the amount of\s*({amount_pattern})",
                    next_line,
                    flags=re.IGNORECASE,
                )

                if not amount_match:
                    continue

                raw_value = amount_match.group(1)
            else:
                continue

            amount = Decimal(raw_value[1:].replace(",", "").strip())

            return {
                "field_name": "invoice_total",
                "raw_value": raw_value,
                "normalized_value": format(amount, "f"),
                "page_number": page["page_number"],
                "evidence_snippet": evidence,
                "extraction_method": "rule",
                "text_source": page.get("extraction_method"),
            }

    return None

def extract_invoice_number(pages: list[dict]) -> dict | None:
    row_pattern = (
        r"(?:\d{3}[.\- ]\d{3}[.\- ]\d{4}\s+)?"
        r"\d{1,2}/\d{1,2}/\d{4}\s+"
        r"([A-Za-z0-9][A-Za-z0-9-]*)"
    )

    for page in pages:
        lines = page["text"].splitlines()

        for index, line in enumerate(lines):
            label = "invoice number:"
            label_position = line.lower().find(label)

            if label_position != -1:
                raw_value = line[label_position + len(label):].strip()

                if not raw_value:
                    continue

                return {
                    "field_name": "invoice_number",
                    "raw_value": raw_value,
                    "normalized_value": raw_value,
                    "page_number": page["page_number"],
                    "evidence_snippet": line,
                    "extraction_method": "rule",
                    "text_source": page.get("extraction_method"),
                }
            attached_invoice = re.search(
                r"\battached\s+invoice\s*#\s*([A-Za-z0-9][A-Za-z0-9-]*)\b",
                line,
                flags=re.IGNORECASE,
            )

            if attached_invoice:
                raw_value = attached_invoice.group(1)

                return {
                    "field_name": "invoice_number",
                    "raw_value": raw_value,
                    "normalized_value": raw_value,
                    "page_number": page["page_number"],
                    "evidence_snippet": line,
                    "extraction_method": "rule",
                    "text_source": page.get("extraction_method"),
                }
            header = re.fullmatch(
                r"date\s+invoice\s*#",
                line.strip(),
                flags=re.IGNORECASE,
            )

            if not header:
                continue

            for row_index in range(index + 1, min(index + 3, len(lines))):
                match = re.fullmatch(row_pattern, lines[row_index].strip())

                if match:
                    raw_value = match.group(1)
                    evidence = "\n".join(lines[index : row_index + 1])

                    return {
                        "field_name": "invoice_number",
                        "raw_value": raw_value,
                        "normalized_value": raw_value,
                        "page_number": page["page_number"],
                        "evidence_snippet": evidence,
                        "extraction_method": "rule",
                        "text_source": page.get("extraction_method"),
                    }

    return None

def extract_contract_number(pages: list[dict]) -> dict | None:
    pattern = r"Contract No\.\s+([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)"

    for page in pages:
        for line in page["text"].splitlines():
            match = re.fullmatch(pattern, line.strip(), flags=re.IGNORECASE)

            if match:
                raw_value = match.group(1)

                return {
                    "field_name": "contract_number",
                    "raw_value": raw_value,
                    "normalized_value": raw_value,
                    "page_number": page["page_number"],
                    "evidence_snippet": line,
                    "extraction_method": "rule",
                    "text_source": page.get("extraction_method"),
                }

    return None