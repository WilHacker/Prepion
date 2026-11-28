"""Tabla para registrar la última ejecución de cada tarea programada interna."""

from datetime import datetime

from sqlalchemy import Column, DateTime, Text
from sqlmodel import Field

from app.shared.infrastructure.persistence.tabla_base import TablaBase


class TareaProgramadaTabla(TablaBase, table=True):
    __tablename__ = "tareas_programadas"

    nombre: str = Field(max_length=60, unique=True, index=True)
    ultima_ejecucion_en: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    ultimo_estado: str = Field(default="pendiente", max_length=20)
    ultimo_resumen: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
