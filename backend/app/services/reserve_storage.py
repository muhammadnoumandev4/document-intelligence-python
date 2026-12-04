from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.reserve_component import ReserveComponent

from sqlalchemy import select


def save_reserve_component(
    session: Session,
    document_id: int,
    table_number: int,
    component: dict,
) -> ReserveComponent:
    existing = session.scalar(
        select(ReserveComponent).where(
            ReserveComponent.document_id == document_id,
            ReserveComponent.page_number == component["page_number"],
            ReserveComponent.table_number == table_number,
            ReserveComponent.table_row_number == component["table_row_number"],
        )
    )

    if existing is not None:
        return existing

    record = ReserveComponent(
        document_id=document_id,
        page_number=component["page_number"],
        table_number=table_number,
        table_row_number=component["table_row_number"],
        component_id=component["component_id"],
        component_name=component["component_name"],
        current_cost_raw=component["current_cost_raw"],
        current_cost_normalized=Decimal(
            component["current_cost_normalized"]
        ),
        source_cells=component["source_cells"],
    )

    session.add(record)
    session.flush()

    return record
