"""Datos abiertos para la página web: no piden sesión ni exponen datos personales."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from sqlmodel import Session

from app.core.database import get_session
from app.features.preguntas.infrastructure.persistence.banco_repositorio import BancoRepositorioSql

router = APIRouter(prefix="/publico", tags=["publico"])


class ResumenPublicoDto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    preguntas_publicadas: int
    banco_version: int | None
    ultima_actualizacion: datetime | None


@router.get("/resumen")
def resumen(sesion: Annotated[Session, Depends(get_session)]) -> ResumenPublicoDto:
    banco = BancoRepositorioSql(sesion).obtener_actual()
    return ResumenPublicoDto(
        preguntas_publicadas=0 if banco is None else banco.cantidad,
        banco_version=None if banco is None else banco.version,
        ultima_actualizacion=None if banco is None else banco.publicada_en,
    )
