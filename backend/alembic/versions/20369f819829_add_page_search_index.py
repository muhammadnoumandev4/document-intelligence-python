"""add page search index

Revision ID: 20369f819829
Revises: 09ac2d81291b
Create Date: 2026-12-03 22:48:56.065528

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20369f819829'
down_revision: Union[str, Sequence[str], None] = '09ac2d81291b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_document_pages_text_search",
        "document_pages",
        [sa.text("to_tsvector('simple'::regconfig, text)")],
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_document_pages_text_search",
        table_name="document_pages",
    )
