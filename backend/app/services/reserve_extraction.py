import re
from decimal import Decimal


def parse_component_row(
    row: list[str | None],
    page_number: int,
) -> dict | None:
    if len(row) != 11:
        return None

    component_id = row[1]
    component_name = row[2]
    current_cost_raw = row[6]

    if not component_id or not component_id.strip().isdigit():
        return None

    if not component_name or not component_name.strip():
        return None

    cost_pattern = r"\$(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{2})?"

    if not current_cost_raw or not re.fullmatch(
        cost_pattern, current_cost_raw.strip()
    ):
        return None

    amount_text = current_cost_raw.strip()[1:].replace(",", "")
    amount = Decimal(amount_text)

    return {
        "component_id": component_id.strip(),
        "component_name": component_name.strip(),
        "current_cost_raw": current_cost_raw,
        "current_cost_normalized": format(amount, ".2f"),
        "page_number": page_number,
        "source_cells": list(row),
    }

def is_supported_component_header(row: list[str | None]) -> bool:
    if len(row) != 11:
        return False

    expected_columns = [
        "id",
        "component name",
        "ul",
        "rul",
        "quantity",
        "average current cost",
        "ideal balance",
        "current fund balance",
        "monthly",
    ]

    actual_columns = [
        " ".join((cell or "").split()).casefold()
        for cell in row[1:10]
    ]

    return actual_columns == expected_columns

def parse_component_table(
    table: list[list[str | None]],
    page_number: int,
) -> list[dict]:
    header_index = None

    for index, row in enumerate(table):
        if is_supported_component_header(row):
            header_index = index
            break

    if header_index is None:
        raise ValueError("Unsupported component table")

    components = []

    for row in table[header_index + 1:]:
        component = parse_component_row(row, page_number)

        if component is not None:
            components.append(component)

    return components

def parse_table_with_diagnostics(
    table: list[list[str | None]],
    page_number: int,
) -> dict:
    header_index = None

    for index, row in enumerate(table):
        if is_supported_component_header(row):
            header_index = index
            break

    if header_index is None:
        raise ValueError("Unsupported component table")

    components = []
    skipped_rows = []

    for index in range(header_index + 1, len(table)):
        row = table[index]
        component = parse_component_row(row, page_number)

        if component is not None:
            component["table_row_number"] = index + 1
            components.append(component)
        else:
            skipped_rows.append({
                "row_number": index + 1,
                "source_cells": list(row),
            })

    return {
        "components": components,
        "skipped_rows": skipped_rows,
    }