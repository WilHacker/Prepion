"""Corregir preguntas publicadas y llevar la doble revisión (dos revisores distintos)."""

import copy
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.features.administracion.application.publicar_examen_curado import opciones_publicables
from app.features.preguntas.infrastructure.persistence.banco_repositorio import BancoRepositorioSql
from app.features.revisiones.application.verificacion import (
    marcar_verificadas,
    revisores_vigentes,
    uuid_o_none,
    votos_de,
)
from app.features.revisiones.domain.verificacion import APROBACIONES_NECESARIAS, huella_de
from app.features.revisiones.infrastructure.persistence.tablas import RevisionPreguntaTabla
from app.shared.domain.errores import ConflictoError, RecursoNoEncontradoError, ReglaDeNegocioError

_RESPUESTAS = ("A", "B", "C", "D", "E")


class AprobacionDuplicadaError(ConflictoError):
    """El mismo revisor intentó aprobar dos veces el mismo contenido."""


@dataclass(frozen=True)
class ResultadoCorreccion:
    version: int
    pregunta: dict[str, Any]


@dataclass(frozen=True)
class ResultadoAprobacion:
    aprobaciones: int
    verificada: bool
    version: int | None  # versión nueva del banco si esta aprobación completó la verificación


@dataclass(frozen=True)
class PendienteDeRevision:
    pregunta: dict[str, Any]
    aprobaciones: int
    aprobada_por_mi: bool


def _banco_actual(sesion: Session) -> tuple[BancoRepositorioSql, dict[str, Any], int]:
    repo = BancoRepositorioSql(sesion)
    actual = repo.obtener_actual()
    contenido = None if actual is None else repo.obtener_contenido(actual.version)
    if actual is None or contenido is None:
        raise RecursoNoEncontradoError("Todavía no hay un banco publicado.")
    return repo, copy.deepcopy(contenido), actual.version


def _buscar(contenido: dict[str, Any], pregunta_id: uuid.UUID) -> dict[str, Any]:
    for pregunta in contenido.get("preguntas", []):
        if str(pregunta.get("id")) == str(pregunta_id):
            found: dict[str, Any] = pregunta
            return found
    raise RecursoNoEncontradoError("Esa pregunta no está en el banco publicado.")


def _publicar_version(
    sesion: Session, repo: BancoRepositorioSql, contenido: dict[str, Any], version: int
) -> int:
    nueva = version + 1
    marcar_verificadas(sesion, contenido["preguntas"])
    contenido["version"] = nueva
    repo.guardar(nueva, len(contenido["preguntas"]), contenido)
    return nueva


def contenido_actual(sesion: Session) -> dict[str, Any]:
    """Banco publicado vigente (con 404 si todavía no hay)."""
    return _banco_actual(sesion)[1]


def obtener_pregunta(sesion: Session, pregunta_id: uuid.UUID) -> dict[str, Any]:
    _, contenido, _ = _banco_actual(sesion)
    pregunta = _buscar(contenido, pregunta_id)
    marcar_verificadas(sesion, [pregunta])
    return pregunta


def _aplicar_cambios(pregunta: dict[str, Any], cambios: dict[str, Any]) -> None:
    if not cambios:
        raise ReglaDeNegocioError("No hay nada que corregir: envía al menos un campo.")
    respuesta = str(cambios.get("respuesta", pregunta.get("respuesta") or "")).strip().upper()
    if respuesta not in _RESPUESTAS:
        raise ReglaDeNegocioError(f"Respuesta inválida '{respuesta}'.")
    crudas = cambios.get("opciones", pregunta.get("opciones") or [])
    pregunta["opciones"] = opciones_publicables(str(pregunta.get("codigo")), crudas, respuesta)
    pregunta["respuesta"] = respuesta
    for campo in ("enunciado", "explicacion"):
        if campo in cambios:
            pregunta[campo] = str(cambios[campo]).strip()


def corregir_pregunta(
    sesion: Session, pregunta_id: uuid.UUID, cambios: dict[str, Any]
) -> ResultadoCorreccion:
    """Aplica la corrección y publica una versión nueva del banco (pierde las aprobaciones)."""
    repo, contenido, version = _banco_actual(sesion)
    pregunta = _buscar(contenido, pregunta_id)
    _aplicar_cambios(pregunta, cambios)
    nueva = _publicar_version(sesion, repo, contenido, version)
    return ResultadoCorreccion(nueva, _buscar(contenido, pregunta_id))


def aprobar_revision(
    sesion: Session, pregunta_id: uuid.UUID, revisor_id: uuid.UUID, comentario: str | None
) -> ResultadoAprobacion:
    repo, contenido, version = _banco_actual(sesion)
    pregunta = _buscar(contenido, pregunta_id)
    huella = huella_de(pregunta)
    if revisor_id in revisores_vigentes(pregunta, votos_de(sesion, [pregunta_id])):
        raise AprobacionDuplicadaError(
            "Ya aprobaste esta pregunta: la segunda revisión es de otra persona."
        )
    sesion.add(
        RevisionPreguntaTabla(
            pregunta_id=pregunta_id, revisor_id=revisor_id, huella=huella, comentario=comentario
        )
    )
    try:
        sesion.commit()
    except IntegrityError as error:  # dos clics a la vez del mismo revisor
        sesion.rollback()
        raise AprobacionDuplicadaError("Ya aprobaste esta pregunta.") from error
    aprobaciones = len(revisores_vigentes(pregunta, votos_de(sesion, [pregunta_id])))
    verificada = aprobaciones >= APROBACIONES_NECESARIAS
    # Solo al completar la doble revisión se publica versión nueva: la app recibe la insignia.
    version_nueva = _publicar_version(sesion, repo, contenido, version) if verificada else None
    return ResultadoAprobacion(aprobaciones, verificada, version_nueva)


def pendientes_de_revision(sesion: Session, revisor_id: uuid.UUID) -> list[PendienteDeRevision]:
    """Preguntas sin verificar; primero las que ya tienen una aprobación (falta la segunda)."""
    _, contenido, _ = _banco_actual(sesion)
    preguntas: list[dict[str, Any]] = contenido.get("preguntas", [])
    votos = votos_de(sesion, [i for p in preguntas if (i := uuid_o_none(p.get("id")))])
    filas = []
    for pregunta in preguntas:
        revisores = revisores_vigentes(pregunta, votos)
        if len(revisores) >= APROBACIONES_NECESARIAS:
            continue
        pregunta["verificada"] = False
        filas.append(PendienteDeRevision(pregunta, len(revisores), revisor_id in revisores))
    return sorted(filas, key=lambda f: (-f.aprobaciones, str(f.pregunta.get("codigo"))))
