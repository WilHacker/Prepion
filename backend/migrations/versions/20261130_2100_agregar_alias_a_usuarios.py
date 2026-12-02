"""agregar alias a usuarios

Revision ID: 7a2e5c1f9d34
Revises: 5d8f3b2c6e17
Create Date: 2026-11-30 21:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7a2e5c1f9d34"
down_revision: str | Sequence[str] | None = "5d8f3b2c6e17"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("usuarios", sa.Column("alias", sa.String(length=24), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("usuarios", "alias")
