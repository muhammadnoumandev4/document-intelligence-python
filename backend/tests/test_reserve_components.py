import pytest
def test_parse_reserve_component_row():
    from app.services.reserve_extraction import parse_component_row

    row = [
        None,
        "106",
        "Tile Roof - Replace",
        "35",
        "17",
        "Approx 460,520 Sq.ft.",
        "$3,684,163",
        "$1,894,712",
        "$684,455",
        "$13,371.31",
        None,
    ]

    result = parse_component_row(row, page_number=10)

    assert result is not None
    assert result["component_id"] == "106"
    assert result["component_name"] == "Tile Roof - Replace"
    assert result["current_cost_raw"] == "$3,684,163"
    assert result["current_cost_normalized"] == "3684163.00"
    assert result["page_number"] == 10
    assert result["source_cells"] == row

@pytest.mark.parametrize(
    "row",
    [
        [
            None, "ID", "Component Name", "UL", "RUL", "Quantity",
            "Average Current Cost", "Ideal Balance", "Current Fund Balance",
            "Monthly", None,
        ],
        [
            None, "106", "Tile Roof - Replace", "35", "17", "Quantity",
            "$12,34", "$0", "$0", "$0", None,
        ],
        [
            None, "106", "Tile Roof - Replace", "35", "17", "Quantity",
            None, "$0", "$0", "$0", None,
        ],
    ],
)
def test_parser_skips_unsupported_rows(row):
    from app.services.reserve_extraction import parse_component_row

    assert parse_component_row(row, page_number=10) is None

def test_component_header_requires_expected_column_order():
    from app.services.reserve_extraction import is_supported_component_header

    header = [
        None,
        "ID",
        "Component Name",
        "UL",
        "RUL",
        "Quantity",
        "Average\nCurrent Cost",
        "Ideal\nBalance",
        "Current Fund\nBalance",
        "Monthly",
        None,
    ]

    assert is_supported_component_header(header) is True

    reordered_header = header.copy()
    reordered_header[6], reordered_header[7] = (
        reordered_header[7],
        reordered_header[6],
    )

    assert is_supported_component_header(reordered_header) is False

def test_parse_table_with_supported_header():
    from app.services.reserve_extraction import parse_component_table

    header = [
        None, "ID", "Component Name", "UL", "RUL", "Quantity",
        "Average Current Cost", "Ideal Balance", "Current Fund Balance",
        "Monthly", None,
    ]

    row = [
        None, "106", "Tile Roof - Replace", "35", "17",
        "Approx 460,520 Sq.ft.", "$3,684,163",
        "$1,894,712", "$684,455", "$13,371.31", None,
    ]

    components = parse_component_table([header, row], page_number=10)

    assert len(components) == 1
    assert components[0]["component_id"] == "106"
    assert components[0]["current_cost_normalized"] == "3684163.00"
    assert components[0]["page_number"] == 10


def test_parse_table_rejects_unsupported_header():
    from app.services.reserve_extraction import parse_component_table

    unsupported_table = [[None] * 11]

    with pytest.raises(ValueError, match="Unsupported component table"):
        parse_component_table(unsupported_table, page_number=10)

def test_table_diagnostics_reports_skipped_rows():
    from app.services.reserve_extraction import parse_table_with_diagnostics

    header = [
        None, "ID", "Component Name", "UL", "RUL", "Quantity",
        "Average Current Cost", "Ideal Balance", "Current Fund Balance",
        "Monthly", None,
    ]

    valid_row = [
        None, "106", "Tile Roof - Replace", "35", "17", "Quantity",
        "$3,684,163", "$0", "$0", "$0", None,
    ]

    unsupported_row = [
        None, "201", "Stucco - Repaint", "12", "6", "Quantity",
        "$12,34", "$0", "$0", "$0", None,
    ]

    result = parse_table_with_diagnostics(
        [header, valid_row, unsupported_row],
        page_number=10,
    )

    assert len(result["components"]) == 1
    assert result["components"][0]["component_id"] == "106"

    assert len(result["skipped_rows"]) == 1
    assert result["skipped_rows"][0]["row_number"] == 3
    assert result["skipped_rows"][0]["source_cells"] == unsupported_row

def test_table_keeps_rows_with_same_component_id():
    from app.services.reserve_extraction import parse_table_with_diagnostics

    header = [
        None, "ID", "Component Name", "UL", "RUL", "Quantity",
        "Average Current Cost", "Ideal Balance", "Current Fund Balance",
        "Monthly", None,
    ]

    first_row = [
        None, "502", "Garage Doors - Replace", "30", "10",
        "(175) Doors", "$630,000", "$420,000", "$420,000", "$2,667.61",
        None,
    ]

    second_row = [
        None, "502", "Garage Doors - Replace (Completed)", "30", "29",
        "(25) Doors", "$90,000", "$3,000", "$0", "$381.09",
        None,
    ]

    result = parse_table_with_diagnostics(
        [header, first_row, second_row],
        page_number=10,
    )

    components = result["components"]

    assert len(components) == 2
    assert components[0]["component_id"] == "502"
    assert components[1]["component_id"] == "502"
    assert components[0]["component_name"] != components[1]["component_name"]
    assert components[0]["table_row_number"] == 2
    assert components[1]["table_row_number"] == 3