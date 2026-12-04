from pydantic import BaseModel


class ReserveComponentResponse(BaseModel):
    component_id: str
    component_name: str
    current_cost_raw: str
    current_cost_normalized: str
    page_number: int
    table_number: int
    table_row_number: int
    source_cells: list[str | None]
    review_status: str