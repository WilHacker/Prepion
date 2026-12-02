"""Reglas del ranking: puntaje, racha, etiqueta pública y alias."""

import hashlib
import re
import unicodedata
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from app.shared.domain.errores import ReglaDeNegocioError

MIN_TIEMPO_MS = 1000  # responder más rápido que esto no cuenta (azar o clics)
DIAS_DE_CONSTANCIA = 30  # tope del bono por días activos
_ALIAS = re.compile(r"^[\w .-]{3,24}$")


@dataclass(frozen=True)
class RespuestaRanking:
    usuario_id: uuid.UUID
    pregunta_id: uuid.UUID
    es_correcta: bool
    tiempo_ms: int
    respondida_en: datetime


@dataclass(frozen=True)
class Estadistica:
    usuario_id: uuid.UUID
    puntaje: int
    racha_dias: int
    precision_porcentaje: int
    total_respondidas: int


def _dia(momento: datetime) -> date:
    # ponytail: el día se cuenta en UTC; Bolivia es UTC-4, así que de noche puede adelantarse.
    return (momento if momento.tzinfo else momento.replace(tzinfo=UTC)).astimezone(UTC).date()


def _racha(dias: set[date], hoy: date) -> int:
    """Días seguidos hasta hoy; si hoy aún no practicó, cuenta desde ayer."""
    dia = hoy if hoy in dias else hoy - timedelta(days=1)
    racha = 0
    while dia in dias:
        racha += 1
        dia -= timedelta(days=1)
    return racha


def _validas(respuestas: Iterable[RespuestaRanking]) -> dict[uuid.UUID, list[RespuestaRanking]]:
    """Descarta las muy rápidas y deja una por (usuario, pregunta, día): la primera."""
    vistas: dict[tuple[uuid.UUID, uuid.UUID, date], RespuestaRanking] = {}
    for r in sorted(respuestas, key=lambda r: r.respondida_en):
        if r.tiempo_ms < MIN_TIEMPO_MS:
            continue
        vistas.setdefault((r.usuario_id, r.pregunta_id, _dia(r.respondida_en)), r)
    por_usuario: dict[uuid.UUID, list[RespuestaRanking]] = {}
    for r in vistas.values():
        por_usuario.setdefault(r.usuario_id, []).append(r)
    return por_usuario


def _estadistica(usuario_id: uuid.UUID, lista: list[RespuestaRanking], hoy: date) -> Estadistica:
    total = len(lista)
    correctas = sum(r.es_correcta for r in lista)
    dias = {_dia(r.respondida_en) for r in lista}
    precision = correctas / total
    # correctas × precisión (adivinar al azar rinde poco) y hasta ×2 por constancia.
    bono = 1 + min(len(dias), DIAS_DE_CONSTANCIA) / DIAS_DE_CONSTANCIA
    return Estadistica(
        usuario_id=usuario_id,
        puntaje=round(correctas * precision * bono),
        racha_dias=_racha(dias, hoy),
        precision_porcentaje=round(precision * 100),
        total_respondidas=total,
    )


def calcular_estadisticas(respuestas: Iterable[RespuestaRanking], hoy: date) -> list[Estadistica]:
    """Ordenadas de mejor a peor; el desempate es estable (precisión, volumen, id)."""
    estadisticas = [_estadistica(u, lista, hoy) for u, lista in _validas(respuestas).items()]
    return sorted(
        estadisticas,
        key=lambda e: (
            -e.puntaje,
            -e.precision_porcentaje,
            -e.total_respondidas,
            str(e.usuario_id),
        ),
    )


def etiqueta_publica(usuario_id: uuid.UUID, alias: str | None) -> str:
    """Lo único que se ve de alguien en el ranking: nunca el correo ni el UUID."""
    if alias:
        return alias
    numero = int.from_bytes(hashlib.sha256(usuario_id.bytes).digest()[:4]) % 10_000
    return f"Postulante #{numero:04d}"


def limpiar_alias(texto: str) -> str:
    alias = " ".join(unicodedata.normalize("NFC", texto).split())
    if not _ALIAS.fullmatch(alias):
        raise ReglaDeNegocioError(
            "El alias debe tener de 3 a 24 caracteres: letras, números, espacios, . - o _."
        )
    if alias.lower().startswith("postulante #"):
        raise ReglaDeNegocioError('El alias no puede empezar con "Postulante #".')
    return alias
