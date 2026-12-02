"""Datos abiertos para la página web: no piden sesión ni exponen datos personales."""

import random
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from sqlmodel import Session

from app.core.database import get_session
from app.core.limites import LIMITE_DEMO, limiter
from app.features.preguntas.infrastructure.persistence.banco_repositorio import BancoRepositorioSql
from app.features.publico.application.demo_simulacro import armar_demo
from app.shared.domain.errores import RecursoNoEncontradoError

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


class PreguntaDemoDto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str
    codigo: str
    materia: str
    enunciado: str
    opciones: list[str]
    respuesta: str
    explicacion: str
    ruta_imagen: str | None
    verificada: bool


class DemoSimulacroDto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    preguntas: list[PreguntaDemoDto]
    puntos_por_pregunta: int


def _a_dto(p: dict[str, object]) -> PreguntaDemoDto:
    return PreguntaDemoDto(
        id=str(p["id"]),
        codigo=str(p.get("codigo", "")),
        materia=str(p["materia"]),
        enunciado=str(p.get("enunciado", "")),
        opciones=[str(o) for o in p.get("opciones", [])],  # type: ignore[attr-defined]
        respuesta=str(p["respuesta"]),
        explicacion=str(p.get("explicacion") or ""),
        ruta_imagen=p.get("rutaImagen") or None,  # type: ignore[arg-type]
        verificada=bool(p.get("verificada", False)),
    )


@router.get("/demo-simulacro")
@limiter.limit(LIMITE_DEMO)
def demo_simulacro(
    request: Request, sesion: Annotated[Session, Depends(get_session)]
) -> DemoSimulacroDto:
    """5 preguntas reales para probar en la web. Ya son públicas: el banco se descarga abierto."""
    repo = BancoRepositorioSql(sesion)
    actual = repo.obtener_actual()
    contenido = None if actual is None else repo.obtener_contenido(actual.version)
    if contenido is None:
        raise RecursoNoEncontradoError("Todavía no hay un banco publicado.")
    preguntas = [_a_dto(p) for p in armar_demo(contenido, random.Random())]  # noqa: S311
    return DemoSimulacroDto(preguntas=preguntas, puntos_por_pregunta=100 // max(len(preguntas), 1))
