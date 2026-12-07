from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.document import Document
from app.models.reserve_component import ReserveComponent


def test_process_reserve_table_saves_components():
    from app.services.reserve_ingestion import process_reserve_table

    header = [
        None, "ID", "Component Name", "UL", "RUL", "Quantity",
        "Average Current Cost", "Ideal Balance", "Current Fund Balance",
        "Monthly", None,
    ]
    component_row = [
        None, "106", "Tile Roof - Replace", "35", "17", "Quantity",
        "$3,684,163", "$0", "$0", "$0", None,
    ]
    summary_row = [
        None, "Grand Total:", None, None, None, None,
        "$3,684,163", None, None, None, None,
    ]

    with Session(engine) as session:
        document = Document(
            filename="reserve-table-test.pdf",
            sha256=uuid4().hex * 2,
        )
        session.add(document)
        session.flush()

        result = process_reserve_table(
            session,
            document_id=document.id,
            page_number=10,
            table_number=1,
            table=[header, component_row, summary_row],
        )

        records = session.scalars(
            select(ReserveComponent).where(
                ReserveComponent.document_id == document.id
            )
        ).all()

        assert len(records) == 1
        assert records[0].component_name == "Tile Roof - Replace"
        assert records[0].table_row_number == 2
        assert len(result["skipped_rows"]) == 1
        assert result["skipped_rows"][0]["row_number"] == 3

        session.rollback()


def test_ingest_reserve_pdf_saves_components(sample_reserve_pdf):
    from app.services.ingestion import ingest_pdf

    with Session(engine) as session:
        document = ingest_pdf(session, sample_reserve_pdf)
        session.flush()

        component = session.scalar(
            select(ReserveComponent).where(
                ReserveComponent.document_id == document.id,
                ReserveComponent.component_name == "Courtyard paving",
            )
        )

        assert component is not None
        assert (component.page_number, component.table_number, component.table_row_number) == (2, 1, 2)
        assert component.source_cells[6] == "$48,000"
        assert str(component.current_cost_normalized) == "48000.00"

        session.rollback()


def test_ingesting_reserve_pdf_twice_does_not_duplicate_components(sample_reserve_pdf):
    from app.services.ingestion import ingest_pdf

    with Session(engine) as session:
        first = ingest_pdf(session, sample_reserve_pdf)
        second = ingest_pdf(session, sample_reserve_pdf)
        session.flush()

        rows = session.scalars(
            select(ReserveComponent)
            .where(ReserveComponent.document_id == first.id)
            .order_by(ReserveComponent.table_row_number)
        ).all()

        assert first.id == second.id
        assert [(row.component_id, row.component_name) for row in rows] == [
            ("101", "Courtyard paving"),
            ("205", "Lift pump - east"),
            ("205", "Lift pump - west"),
        ]

        session.rollback()
