from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.document import Document
from app.models.reserve_component import ReserveComponent


def test_source_position_prevents_duplicate_rows():
    with Session(engine) as session:
        document = Document(
            filename="constraint-test.pdf",
            sha256=uuid4().hex * 2,
        )
        session.add(document)
        session.flush()

        def make_component(row_number):
            return ReserveComponent(
                document_id=document.id,
                page_number=10,
                table_number=1,
                table_row_number=row_number,
                component_id="502",
                component_name="Garage Doors",
                current_cost_raw="$630,000",
                current_cost_normalized=Decimal("630000.00"),
                source_cells=[None, "502", "Garage Doors"],
            )

        first = make_component(4)
        second = make_component(5)

        session.add_all([first, second])
        session.flush()

        assert first.id != second.id
        assert first.review_status == "needs_review"

        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(make_component(4))
                session.flush()

        session.rollback()