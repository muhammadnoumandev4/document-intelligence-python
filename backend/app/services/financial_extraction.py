import re


def extract_total_assets(pages: list[dict]) -> dict | None:
    pattern = r"Total assets\s+([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)"

    for page in pages:
        for line in page["text"].splitlines():
            match = re.fullmatch(
                pattern,
                line.strip(),
                flags=re.IGNORECASE,
            )

            if match:
                raw_value = match.group(1)

                return {
                    "field_name": "total_assets",
                    "raw_value": raw_value,
                    "normalized_value": raw_value.replace(",", ""),
                    "page_number": page["page_number"],
                    "evidence_snippet": line,
                    "extraction_method": "rule",
                    "text_source": page.get("extraction_method"),
                }

    return None