"""Programador interno de tareas periódicas (scraping FCyT y recalibración IRT).

Reemplaza a n8n con ~0 MB extra de RAM: evalúa en segundo plano si corresponde
ejecutar cada tarea según `ultima_ejecucion_en` en PostgreSQL y usa un candado
advisory para evitar ejecuciones duplicadas con múltiples workers.
"""

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import FastAPI
from sqlalchemy import text
from sqlmodel import Session, select

from app.core.config import settings
from app.core.database import engine
from app.core.programador_tablas import TareaProgramadaTabla
from app.features.administracion.application.catalogo_portal import registrar_recoleccion
from app.features.administracion.infrastructure.analizador_pdf import analizar_pdf
from app.features.conocimiento.application.recalibrar_conocimiento import recalibrar_conocimiento
from app.features.conocimiento.domain.errores import SinBancoPublicadoError
from app.features.conocimiento.infrastructure.persistence.adaptadores_sql import (
    BancoPublicadoSql,
    PaquetesConocimientoSql,
    RespuestasRealesSql,
)
from app.features.examenes.application.recolectar_examenes import Portal, recolectar_examenes
from app.features.examenes.infrastructure.adapters.portal_fcyt import PortalFcyt

logger = logging.getLogger(__name__)

TAREA_RECOLECCION = "recoleccion_examenes"
TAREA_RECALIBRACION = "recalibrar_conocimiento"
_CLAVE_LOCK_POSTGRES = 702_026_001


def _a_utc(fecha: datetime) -> datetime:
    return fecha.replace(tzinfo=UTC) if fecha.tzinfo is None else fecha.astimezone(UTC)


def debe_ejecutar_recoleccion(
    ahora: datetime,
    ultima_ejecucion: datetime | None,
    meses: frozenset[int],
    cada_dias: int,
) -> tuple[bool, str]:
    """Decide si corresponde recolectar PDFs del portal en este momento."""
    ahora_utc = _a_utc(ahora)
    if meses and ahora_utc.month not in meses:
        return False, f"Mes {ahora_utc.month} fuera de temporada de exámenes."
    if ultima_ejecucion is None:
        return True, "Primera ejecución."
    transcurrido = ahora_utc - _a_utc(ultima_ejecucion)
    if transcurrido < timedelta(days=max(cada_dias, 1)):
        return False, f"Faltan menos de {cada_dias} días desde la última recolección."
    return True, "Intervalo cumplido."


def debe_ejecutar_recalibracion(
    ahora: datetime,
    ultima_ejecucion: datetime | None,
    cada_dias: int,
) -> tuple[bool, str]:
    """Decide si corresponde recalibrar el modelo de conocimiento."""
    ahora_utc = _a_utc(ahora)
    if ultima_ejecucion is None:
        return True, "Primera ejecución."
    transcurrido = ahora_utc - _a_utc(ultima_ejecucion)
    if transcurrido < timedelta(days=max(cada_dias, 1)):
        return False, f"Faltan menos de {cada_dias} días desde la última recalibración."
    return True, "Intervalo cumplido."


def _es_postgres(sesion: Session) -> bool:
    bind = sesion.get_bind()
    return getattr(bind.dialect, "name", "") == "postgresql"


def _tomar_candado(sesion: Session) -> bool:
    if not _es_postgres(sesion):
        return True
    resultado = sesion.execute(
        text("SELECT pg_try_advisory_lock(:clave)"), {"clave": _CLAVE_LOCK_POSTGRES}
    ).scalar()
    return bool(resultado)


def _soltar_candado(sesion: Session) -> None:
    if _es_postgres(sesion):
        sesion.execute(text("SELECT pg_advisory_unlock(:clave)"), {"clave": _CLAVE_LOCK_POSTGRES})


def _obtener_o_crear_tarea(sesion: Session, nombre: str) -> TareaProgramadaTabla:
    tarea = sesion.exec(
        select(TareaProgramadaTabla).where(TareaProgramadaTabla.nombre == nombre)
    ).first()
    if tarea is None:
        tarea = TareaProgramadaTabla(nombre=nombre)
        sesion.add(tarea)
        sesion.flush()
    return tarea


def _registrar_resultado(
    sesion: Session,
    tarea: TareaProgramadaTabla,
    *,
    estado: str,
    resumen: str,
    ahora: datetime,
    actualizar_fecha: bool,
) -> None:
    tarea.ultimo_estado = estado
    tarea.ultimo_resumen = resumen
    if actualizar_fecha:
        tarea.ultima_ejecucion_en = ahora
    sesion.add(tarea)
    sesion.commit()


def _ejecutar_tareas(
    sesion: Session,
    *,
    crear_portal: Callable[[], Portal],
    carpeta: Path,
    ahora: datetime,
    meses: frozenset[int],
    dias_rec: int,
    limite: int,
    dias_irt: int,
) -> dict[str, str]:
    if not _tomar_candado(sesion):
        return {"estado": "omitido_por_candado"}
    try:
        return {
            TAREA_RECOLECCION: _correr_recoleccion(
                sesion,
                crear_portal=crear_portal,
                carpeta=carpeta,
                ahora=ahora,
                meses=meses,
                cada_dias=dias_rec,
                limite=limite,
            ),
            TAREA_RECALIBRACION: _correr_recalibracion(sesion, ahora=ahora, cada_dias=dias_irt),
        }
    finally:
        _soltar_candado(sesion)


def ejecutar_ciclo_programado(
    *,
    sesion_factory: Callable[[], Session] | None = None,
    portal_factory: Callable[[], Portal] | None = None,
    carpeta: Path | None = None,
    reloj: Callable[[], datetime] | None = None,
    meses_recoleccion: frozenset[int] | None = None,
    recoleccion_cada_dias: int | None = None,
    recoleccion_limite: int | None = None,
    recalibracion_cada_dias: int | None = None,
) -> dict[str, str]:
    """Evalúa y ejecuta las tareas pendientes; nunca propaga errores fuera del ciclo."""
    crear_sesion = sesion_factory or (lambda: Session(engine))
    ahora = _a_utc((reloj or (lambda: datetime.now(UTC)))())
    with crear_sesion() as sesion:
        return _ejecutar_tareas(
            sesion,
            crear_portal=portal_factory or PortalFcyt,
            carpeta=carpeta or settings.examenes_pdf_dir,
            ahora=ahora,
            meses=settings.meses_de_recoleccion()
            if meses_recoleccion is None
            else meses_recoleccion,
            dias_rec=settings.recoleccion_cada_dias
            if recoleccion_cada_dias is None
            else recoleccion_cada_dias,
            limite=settings.recoleccion_limite
            if recoleccion_limite is None
            else recoleccion_limite,
            dias_irt=settings.recalibracion_cada_dias
            if recalibracion_cada_dias is None
            else recalibracion_cada_dias,
        )


def _correr_recoleccion(
    sesion: Session,
    *,
    crear_portal: Callable[[], Portal],
    carpeta: Path,
    ahora: datetime,
    meses: frozenset[int],
    cada_dias: int,
    limite: int,
) -> str:
    tarea = _obtener_o_crear_tarea(sesion, TAREA_RECOLECCION)
    debe, motivo = debe_ejecutar_recoleccion(ahora, tarea.ultima_ejecucion_en, meses, cada_dias)
    if not debe:
        return f"omitido: {motivo}"
    try:
        res = recolectar_examenes(crear_portal(), carpeta, limite)
        registrar_recoleccion(sesion, carpeta, analizar_pdf, res)
        resumen = (
            f"encontrados={res.encontrados}, nuevos={len(res.nuevos)}, "
            f"descargados={len(res.descargados)}, errores={len(res.errores)}"
        )
        _registrar_resultado(
            sesion, tarea, estado="ok", resumen=resumen, ahora=ahora, actualizar_fecha=True
        )
        logger.info("Recolección programada completada: %s", resumen)
        return f"ok: {resumen}"
    except Exception as error:
        sesion.rollback()
        tarea = _obtener_o_crear_tarea(sesion, TAREA_RECOLECCION)
        resumen = f"error: {error}"
        _registrar_resultado(
            sesion, tarea, estado="error", resumen=resumen, ahora=ahora, actualizar_fecha=False
        )
        logger.warning("Fallo en recolección programada: %s", error)
        return resumen


def _correr_recalibracion(sesion: Session, *, ahora: datetime, cada_dias: int) -> str:
    tarea = _obtener_o_crear_tarea(sesion, TAREA_RECALIBRACION)
    debe, motivo = debe_ejecutar_recalibracion(ahora, tarea.ultima_ejecucion_en, cada_dias)
    if not debe:
        return f"omitido: {motivo}"
    try:
        dto = recalibrar_conocimiento(
            BancoPublicadoSql(sesion), RespuestasRealesSql(sesion), PaquetesConocimientoSql(sesion)
        )
        resumen = (
            f"v{dto.version} ({dto.origen}), usuarios={dto.usuarios}, "
            f"preguntas={dto.preguntas}, temas={dto.temas}"
        )
        _registrar_resultado(
            sesion, tarea, estado="ok", resumen=resumen, ahora=ahora, actualizar_fecha=True
        )
        logger.info("Recalibración programada completada: %s", resumen)
        return f"ok: {resumen}"
    except SinBancoPublicadoError as aviso:
        resumen = f"omitido: {aviso}"
        _registrar_resultado(
            sesion, tarea, estado="omitido", resumen=resumen, ahora=ahora, actualizar_fecha=False
        )
        return resumen
    except Exception as error:
        sesion.rollback()
        tarea = _obtener_o_crear_tarea(sesion, TAREA_RECALIBRACION)
        resumen = f"error: {error}"
        _registrar_resultado(
            sesion, tarea, estado="error", resumen=resumen, ahora=ahora, actualizar_fecha=False
        )
        logger.warning("Fallo en recalibración programada: %s", error)
        return resumen


async def _bucle_programador(
    detener: asyncio.Event,
    intervalo_segundos: int,
    ejecutor: Callable[[], dict[str, str]],
) -> None:
    while not detener.is_set():
        await asyncio.to_thread(ejecutor)
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(detener.wait(), timeout=max(intervalo_segundos, 1))


def crear_lifespan(
    *,
    activo: bool,
    intervalo_segundos: int | None = None,
    ejecutor: Callable[[], dict[str, str]] | None = None,
) -> Callable[[FastAPI], contextlib.AbstractAsyncContextManager[None]]:
    """Crea el manejador de ciclo de vida de FastAPI para arrancar y parar el programador."""

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if not activo:
            yield
            return
        detener = asyncio.Event()
        tarea = asyncio.create_task(
            _bucle_programador(
                detener,
                settings.programador_intervalo_segundos
                if intervalo_segundos is None
                else intervalo_segundos,
                ejecutor or ejecutar_ciclo_programado,
            )
        )
        try:
            yield
        finally:
            detener.set()
            tarea.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await tarea

    return lifespan
