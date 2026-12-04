from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.document import Document
from app.models.reserve_component import ReserveComponent


def test_save_reserve_component():
    from app.services.reserve_storage import save_reserve_component

    component = {
        "component_id": "106",
        "component_name": "Tile Roof - Replace",
        "current_cost_raw": "$3,684,163",
        "current_cost_normalized": "3684163.00",
        "page_number": 10,
        "table_row_number": 4,
        "source_cells": [None, "106", "Tile Roof - Replace"],
    }

    with Session(engine) as session:
        document = Document(
            filename="reserve-test.pdf",
            sha256=uuid4().hex * 2,
        )
        session.add(document)
        session.flush()

        saved = save_reserve_component(
            session,
            document_id=document.id,
            table_number=1,
            component=component,
        )

        stored = session.scalar(
            select(ReserveComponent).where(ReserveComponent.id == saved.id)
        )

        assert stored is not None
        assert stored.document_id == document.id
        assert stored.component_id == "106"
        assert stored.current_cost_normalized == Decimal("3684163.00")
        assert stored.page_number == 10
        assert stored.table_row_number == 4
        assert stored.source_cells == component["source_cells"]
        assert stored.review_status == "needs_review"

        session.rollback()

def test_saving_same_source_twice_preserves_existing_record():
    from app.services.reserve_storage import save_reserve_component

    component = {
        "component_id": "106",
        "component_name": "Tile Roof - Replace",
        "current_cost_raw": "$3,684,163",
        "current_cost_normalized": "3684163.00",
        "page_number": 10,
        "table_row_number": 4,
        "source_cells": [None, "106", "Tile Roof - Replace"],
    }

    with Session(engine) as session:
        document = Document(
            filename="duplicate-test.pdf",
            sha256=uuid4().hex * 2,
        )
        session.add(document)
        session.flush()

        first = save_reserve_component(
            session,
            document_id=document.id,
            table_number=1,
            component=component,
        )

        first.component_name = "Verified roof"
        first.review_status = "reviewed"
        session.flush()

        second = save_reserve_component(
            session,
            document_id=document.id,
            table_number=1,
            component=component,
        )

        assert second.id == first.id
        assert second.component_name == "Verified roof"
        assert second.review_status == "reviewed"

        records = session.scalars(
            select(ReserveComponent).where(
                ReserveComponent.document_id == document.id
            )
        ).all()

        assert len(records) == 1

        session.rollback()