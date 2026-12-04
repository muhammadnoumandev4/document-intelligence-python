from sqlalchemy.orm import Session

from app.services.reserve_extraction import parse_table_with_diagnostics
from app.services.reserve_storage import save_reserve_component

from pathlib import Path

import pdfplumber

from app.services.reserve_extraction import is_supported_component_header

def process_reserve_table(
    session: Session,
    *,
    document_id: int,
    page_number: int,
    table_number: int,
    table: list[list[str | None]],
) -> dict:
    result = parse_table_with_diagnostics(table, page_number)

    saved_components = []

    for component in result["components"]:
        saved = save_reserve_component(
            session,
            document_id=document_id,
            table_number=table_number,
            component=component,
        )
        saved_components.append(saved)

    return {
        "components": saved_components,
        "skipped_rows": result["skipped_rows"],
    }

def process_reserve_pdf(
    session: Session,
    document_id: int,
    pdf_path: Path,
) -> None:
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()

            for table_number, table in enumerate(tables, start=1):
                supported = any(
                    is_supported_component_header(row)
                    for row in table
                )

                if supported:
                    process_reserve_table(
                        session,
                        document_id=document_id,
                        page_number=page.page_number,
                        table_number=table_number,
                        table=table,
                    )