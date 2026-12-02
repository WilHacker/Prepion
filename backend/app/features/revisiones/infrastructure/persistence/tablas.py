import uuid

from sqlalchemy import UniqueConstraint
from sqlmodel import Field

from app.shared.infrastructure.persistence.tabla_base import TablaBase


class RevisionPreguntaTabla(TablaBase, table=True):
    """Una aprobación de una pregunta, atada a la huella del contenido que se revisó."""

    __tablename__ = "revisiones_preguntas"
    __table_args__ = (UniqueConstraint("pregunta_id", "revisor_id", "huella"),)

    pregunta_id: uuid.UUID = Field(foreign_key="preguntas.id", index=True)
    revisor_id: uuid.UUID = Field(foreign_key="usuarios.id", index=True)
    voto: str = Field(default="aprobada", max_length=10)
    comentario: str | None = Field(default=None, max_length=500)
    # Si la pregunta cambia, la huella cambia y las aprobaciones viejas dejan de valer.
    huella: str = Field(max_length=64)
