"""revisiones de preguntas y nota en reportes

Revision ID: c4f7a1e8b295
Revises: 7a2e5c1f9d34
Create Date: 2026-12-01 09:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4f7a1e8b295"
down_revision: str | Sequence[str] | None = "7a2e5c1f9d34"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _fecha(nombre: str) -> sa.Column[str]:
    return sa.Column(
        nombre, sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("reportes", sa.Column("nota", sa.String(length=1000), nullable=True))
    op.execute("UPDATE reportes SET estado = 'resuelto' WHERE estado = 'revisado'")
    op.create_table(
        "revisiones_preguntas",
        _fecha("creado_en"),
        _fecha("actualizado_en"),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("pregunta_id", sa.Uuid(), nullable=False),
        sa.Column("revisor_id", sa.Uuid(), nullable=False),
        sa.Column("voto", sqlmodel.sql.sqltypes.AutoString(length=10), nullable=False),
        sa.Column("comentario", sqlmodel.sql.sqltypes.AutoString(length=500), nullable=True),
        sa.Column("huella", sqlmodel.sql.sqltypes.AutoString(length=64), nullable=False),
        sa.ForeignKeyConstraint(
            ["pregunta_id"],
            ["preguntas.id"],
            name=op.f("fk_revisiones_preguntas_pregunta_id_preguntas"),
        ),
        sa.ForeignKeyConstraint(
            ["revisor_id"],
            ["usuarios.id"],
            name=op.f("fk_revisiones_preguntas_revisor_id_usuarios"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_revisiones_preguntas")),
        sa.UniqueConstraint(
            "pregunta_id",
            "revisor_id",
            "huella",
            name=op.f("uq_revisiones_preguntas_pregunta_id_revisor_id_huella"),
        ),
    )
    op.create_index(
        op.f("ix_revisiones_preguntas_pregunta_id"),
        "revisiones_preguntas",
        ["pregunta_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_revisiones_preguntas_revisor_id"),
        "revisiones_preguntas",
        ["revisor_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("revisiones_preguntas")
    op.execute("UPDATE reportes SET estado = 'revisado' WHERE estado = 'resuelto'")
    op.drop_column("reportes", "nota")
