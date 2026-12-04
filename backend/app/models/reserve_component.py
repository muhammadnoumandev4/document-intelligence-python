from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.document import Base


class ReserveComponent(Base):
    __tablename__ = "reserve_components"

    __table_args__ = (
        CheckConstraint(
            "page_number > 0 AND table_number > 0 AND table_row_number > 0",
            name="ck_reserve_components_source_position",
        ),
        UniqueConstraint(
            "document_id",
            "page_number",
            "table_number",
            "table_row_number",
            name="uq_reserve_components_source_position",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    document_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("documents.id"), nullable=False
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    table_number: Mapped[int] = mapped_column(Integer, nullable=False)
    table_row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    component_id: Mapped[str] = mapped_column(Text, nullable=False)
    component_name: Mapped[str] = mapped_column(Text, nullable=False)
    current_cost_raw: Mapped[str] = mapped_column(Text, nullable=False)
    current_cost_normalized: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False
    )
    source_cells: Mapped[list[str | None]] = mapped_column(JSONB, nullable=False)
    review_status: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="needs_review"
    )
