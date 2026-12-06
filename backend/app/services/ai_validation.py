def validate_ai_field(pages: list[dict], result: dict) -> bool:
    evidence = result["evidence_snippet"]
    raw_value = result["raw_value"]
    page_number = result["page_number"]

    if not evidence.strip() or not raw_value.strip():
        return False

    if raw_value not in evidence:
        return False

    for page in pages:
        if page["page_number"] == page_number:
            return evidence in page["text"]

    return False
