import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime
from sqlmodel import Field

from app.shared.infrastructure.persistence.tabla_base import ConMarcasDeTiempo


class SimulacroTabla(ConMarcasDeTiempo, table=True):
    """Un simulacro entregado. El celular genera el id: si se reenvía, no se duplica."""

    __tablename__ = "simulacros"

    id_simulacro: uuid.UUID = Field(primary_key=True)
    usuario_id: uuid.UUID = Field(foreign_key="usuarios.id", index=True)
    modo: str = Field(max_length=10)  # completo o rapido
    total_preguntas: int
    correctas: int
    puntaje: int  # sobre 100, calculado aquí
    aprobado: bool  # puntaje >= 51, calculado aquí
    tiempo_ms: int
    limite_ms: int
    entrega_automatica: bool  # se acabó el tiempo
    finalizado_en: datetime = Field(sa_type=DateTime(timezone=True))
    por_materia: list[dict[str, Any]] = Field(default_factory=list, sa_type=JSON)
