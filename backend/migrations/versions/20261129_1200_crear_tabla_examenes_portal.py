"""crear tabla examenes portal

Revision ID: 5d8f3b2c6e17
Revises: 9c4e2a7f1b08
Create Date: 2026-11-29 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5d8f3b2c6e17"
down_revision: str | Sequence[str] | None = "9c4e2a7f1b08"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _texto(nombre: str, largo: int | None = None) -> sa.Column[str]:
    return sa.Column(nombre, sqlmodel.sql.sqltypes.AutoString(length=largo), nullable=False)


def _fecha(nombre: str) -> sa.Column[str]:
    return sa.Column(
        nombre, sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "examenes_portal",
        _fecha("creado_en"),
        _fecha("actualizado_en"),
        sa.Column("id", sa.Uuid(), nullable=False),
        _texto("archivo", 200),
        _texto("titulo", 300),
        _texto("url"),
        sa.Column("tamano_bytes", sa.Integer(), nullable=True),
        _texto("estado", 20),
        sa.Column("paginas", sa.Integer(), nullable=False),
        sa.Column("preguntas", sa.Integer(), nullable=False),
        sa.Column("con_cinco_opciones", sa.Integer(), nullable=False),
        _texto("veredicto", 20),
        _texto("motivo"),
        sa.Column("analizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_examenes_portal")),
        sa.UniqueConstraint("archivo", name=op.f("uq_examenes_portal_archivo")),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("examenes_portal")
