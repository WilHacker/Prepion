"""Catálogo de exámenes del portal guardado en la base: cada PDF se analiza una sola vez."""

import threading
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

from sqlmodel import Session, col, select

from app.features.administracion.domain.curabilidad import Curabilidad
from app.features.examenes.application.recolectar_examenes import (
    Portal,
    ResultadoRecoleccion,
    guardar_pdf,
)
from app.features.examenes.domain.examen_publicado import ExamenPublicado
from app.features.examenes.domain.parseo_catalogo import extraer_tamano_kb
from app.features.examenes.infrastructure.persistence.tablas import ExamenPortalTabla
from app.shared.domain.errores import RecursoNoEncontradoError

Analizador = Callable[[Path], Curabilidad]

NUEVO = "nuevo"
DESCARGADO = "descargado"
CON_ERROR = "con_error"

# ponytail: candado por proceso para no insertar dos veces la misma fila; con varios
# workers haría falta un candado en la base (como el del programador).
_candado = threading.Lock()


def _filas(sesion: Session) -> dict[str, ExamenPortalTabla]:
    return {f.archivo: f for f in sesion.exec(select(ExamenPortalTabla)).all()}


def _marcar_descargado(fila: ExamenPortalTabla, ruta: Path, analizador: Analizador) -> None:
    analisis = analizador(ruta)
    fila.estado = DESCARGADO
    fila.tamano_bytes = ruta.stat().st_size
    fila.paginas = analisis.paginas
    fila.preguntas = analisis.preguntas
    fila.con_cinco_opciones = analisis.con_cinco_opciones
    fila.veredicto = analisis.veredicto.value
    fila.motivo = analisis.motivo
    fila.analizado_en = datetime.now(UTC)


def _anotar_publicados(
    filas: dict[str, ExamenPortalTabla], publicados: Sequence[ExamenPublicado]
) -> None:
    for examen in publicados:
        fila = filas.setdefault(
            examen.archivo, ExamenPortalTabla(archivo=examen.archivo, titulo=examen.titulo)
        )
        fila.titulo = examen.titulo[:300]
        fila.url = examen.url
        if fila.estado != DESCARGADO:
            kb = extraer_tamano_kb(examen.tamano)
            fila.tamano_bytes = None if kb is None else kb * 1024


def _conciliar_con_disco(
    filas: dict[str, ExamenPortalTabla], carpeta: Path, analizador: Analizador
) -> None:
    en_disco = {p.name: p for p in carpeta.glob("*.pdf")} if carpeta.exists() else {}
    for archivo, ruta in en_disco.items():
        fila = filas.setdefault(archivo, ExamenPortalTabla(archivo=archivo, titulo=ruta.stem))
        if fila.estado != DESCARGADO:
            _marcar_descargado(fila, ruta, analizador)
    for archivo, fila in filas.items():
        if fila.estado == DESCARGADO and archivo not in en_disco:
            fila.estado = NUEVO


def sincronizar_catalogo(
    sesion: Session,
    carpeta: Path,
    analizador: Analizador,
    publicados: Sequence[ExamenPublicado] = (),
) -> None:
    """Registra lo que publica el portal e importa los PDF que ya están en disco."""
    with _candado:
        filas = _filas(sesion)
        _anotar_publicados(filas, publicados)
        _conciliar_con_disco(filas, carpeta, analizador)
        sesion.add_all(filas.values())
        sesion.commit()


def registrar_recoleccion(
    sesion: Session, carpeta: Path, analizador: Analizador, resultado: ResultadoRecoleccion
) -> None:
    sincronizar_catalogo(sesion, carpeta, analizador, resultado.catalogo)
    filas = _filas(sesion)
    for error in resultado.errores:
        fila = filas[error["archivo"]]
        fila.estado = CON_ERROR
        fila.motivo = error["motivo"]
        sesion.add(fila)
    sesion.commit()


def listar_catalogo(
    sesion: Session, carpeta: Path, analizador: Analizador, *, incluir_pendientes: bool
) -> Sequence[ExamenPortalTabla]:
    sincronizar_catalogo(sesion, carpeta, analizador)
    consulta = select(ExamenPortalTabla).order_by(col(ExamenPortalTabla.archivo))
    if not incluir_pendientes:
        consulta = consulta.where(ExamenPortalTabla.estado == DESCARGADO)
    return sesion.exec(consulta).all()


def descargar_del_catalogo(
    sesion: Session, portal: Portal, carpeta: Path, analizador: Analizador, archivo: str
) -> ExamenPortalTabla:
    """Baja un solo examen; el nombre solo se usa para buscar su fila en el catálogo."""
    sincronizar_catalogo(sesion, carpeta, analizador)
    fila = _filas(sesion).get(archivo)
    if fila is None or (fila.estado != DESCARGADO and not fila.url):
        raise RecursoNoEncontradoError(
            f"{archivo} no está en el catálogo del portal. Actualiza el catálogo."
        )
    if fila.estado == DESCARGADO:
        return fila
    publicado = ExamenPublicado(titulo=fila.titulo, archivo=fila.archivo, url=fila.url, tamano="")
    ruta = carpeta / fila.archivo
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        guardar_pdf(ruta, portal.descargar_pdf(publicado))
    except Exception as error:
        fila.estado = CON_ERROR
        fila.motivo = str(error)
        sesion.add(fila)
        sesion.commit()
        raise
    _marcar_descargado(fila, ruta, analizador)
    sesion.add(fila)
    sesion.commit()
    sesion.refresh(fila)
    return fila
