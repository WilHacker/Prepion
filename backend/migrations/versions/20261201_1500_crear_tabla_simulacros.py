"""crear tabla simulacros

Revision ID: e3a8d5b17c46
Revises: c4f7a1e8b295
Create Date: 2026-12-01 15:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e3a8d5b17c46"
down_revision: str | Sequence[str] | None = "c4f7a1e8b295"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _fecha(nombre: str) -> sa.Column[str]:
    return sa.Column(
        nombre, sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "simulacros",
        _fecha("creado_en"),
        _fecha("actualizado_en"),
        sa.Column("id_simulacro", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("modo", sqlmodel.sql.sqltypes.AutoString(length=10), nullable=False),
        sa.Column("total_preguntas", sa.Integer(), nullable=False),
        sa.Column("correctas", sa.Integer(), nullable=False),
        sa.Column("puntaje", sa.Integer(), nullable=False),
        sa.Column("aprobado", sa.Boolean(), nullable=False),
        sa.Column("tiempo_ms", sa.Integer(), nullable=False),
        sa.Column("limite_ms", sa.Integer(), nullable=False),
        sa.Column("entrega_automatica", sa.Boolean(), nullable=False),
        sa.Column("finalizado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("por_materia", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name=op.f("fk_simulacros_usuario_id_usuarios")
        ),
        sa.PrimaryKeyConstraint("id_simulacro", name=op.f("pk_simulacros")),
    )
    op.create_index(op.f("ix_simulacros_usuario_id"), "simulacros", ["usuario_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("simulacros")
