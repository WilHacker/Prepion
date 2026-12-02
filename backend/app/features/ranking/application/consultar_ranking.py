import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal, Protocol

from app.features.ranking.domain.puntaje import (
    Estadistica,
    RespuestaRanking,
    calcular_estadisticas,
    etiqueta_publica,
)

Periodo = Literal["semanal", "general"]
DIAS_SEMANA = 7
LIMITE_MAXIMO = 20


class RepositorioRanking(Protocol):
    def respuestas(self, desde: datetime | None, materia: str | None) -> list[RespuestaRanking]: ...

    def aliases(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, str | None]: ...


@dataclass(frozen=True)
class FilaRanking:
    posicion: int
    alias: str
    puntaje: int
    racha_dias: int
    precision_porcentaje: int
    total_respondidas: int
    es_yo: bool


@dataclass(frozen=True)
class Ranking:
    periodo: Periodo
    materia: str | None
    top: list[FilaRanking]
    mi_posicion: FilaRanking | None
    total_participantes: int
    generado_en: datetime


def _fila(
    posicion: int,
    e: Estadistica,
    aliases: dict[uuid.UUID, str | None],
    solicitante: uuid.UUID | None,
) -> FilaRanking:
    return FilaRanking(
        posicion=posicion,
        alias=etiqueta_publica(e.usuario_id, aliases.get(e.usuario_id)),
        puntaje=e.puntaje,
        racha_dias=e.racha_dias,
        precision_porcentaje=e.precision_porcentaje,
        total_respondidas=e.total_respondidas,
        es_yo=e.usuario_id == solicitante,
    )


def consultar_ranking(
    repositorio: RepositorioRanking,
    *,
    periodo: Periodo,
    materia: str | None,
    limite: int,
    solicitante: uuid.UUID | None,
    ahora: datetime | None = None,
) -> Ranking:
    ahora = ahora or datetime.now(UTC)
    desde = ahora - timedelta(days=DIAS_SEMANA) if periodo == "semanal" else None
    estadisticas = calcular_estadisticas(repositorio.respuestas(desde, materia), ahora.date())
    limite = max(1, min(limite, LIMITE_MAXIMO))
    primeros = estadisticas[:limite]
    propia = next(
        ((i, e) for i, e in enumerate(estadisticas, start=1) if e.usuario_id == solicitante), None
    )
    ids = [e.usuario_id for e in primeros] + ([propia[1].usuario_id] if propia else [])
    aliases = repositorio.aliases(ids)
    return Ranking(
        periodo=periodo,
        materia=materia,
        top=[_fila(i, e, aliases, solicitante) for i, e in enumerate(primeros, start=1)],
        mi_posicion=None if propia is None else _fila(propia[0], propia[1], aliases, solicitante),
        total_participantes=len(estadisticas),
        generado_en=ahora,
    )
