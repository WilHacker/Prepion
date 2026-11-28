"""crear tabla tareas programadas

Revision ID: 9c4e2a7f1b08
Revises: 3b7c1d9e4a52
Create Date: 2026-11-28 15:20:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel  # noqa: F401
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9c4e2a7f1b08"
down_revision: str | Sequence[str] | None = "3b7c1d9e4a52"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "tareas_programadas",
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "actualizado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sqlmodel.sql.sqltypes.AutoString(length=60), nullable=False),
        sa.Column("ultima_ejecucion_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ultimo_estado", sqlmodel.sql.sqltypes.AutoString(length=20), nullable=False),
        sa.Column("ultimo_resumen", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tareas_programadas")),
    )
    op.create_index(
        op.f("ix_tareas_programadas_nombre"), "tareas_programadas", ["nombre"], unique=True
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_tareas_programadas_nombre"), table_name="tareas_programadas")
    op.drop_table("tareas_programadas")
