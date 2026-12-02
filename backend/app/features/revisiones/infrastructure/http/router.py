import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from sqlmodel import Session

from app.core.database import get_session
from app.features.cuentas.domain.cuenta import Cuenta
from app.features.cuentas.infrastructure.http.router import cuenta_revisor
from app.features.reportes.domain.reporte import ESTADO_PENDIENTE, Reporte
from app.features.reportes.infrastructure.persistence.repositorio_reportes_sql import (
    RepositorioReportesSql,
)
from app.features.revisiones.application import revisar_preguntas as revisar
from app.shared.domain.errores import ConflictoError, RecursoNoEncontradoError

router = APIRouter(prefix="/admin", tags=["revisiones"], dependencies=[Depends(cuenta_revisor)])
SesionDep = Annotated[Session, Depends(get_session)]
RevisorDep = Annotated[Cuenta, Depends(cuenta_revisor)]


class _Dto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class PreguntaAdminDto(_Dto):
    id: str
    codigo: str
    enunciado: str
    opciones: list[str]
    respuesta: str
    explicacion: str
    ruta_imagen: str | None
    verificada: bool

    @classmethod
    def desde(cls, p: dict[str, Any]) -> "PreguntaAdminDto":
        return cls(
            id=str(p["id"]),
            codigo=str(p.get("codigo", "")),
            enunciado=str(p.get("enunciado", "")),
            opciones=[str(o) for o in p.get("opciones", [])],
            respuesta=str(p.get("respuesta") or ""),
            explicacion=str(p.get("explicacion") or ""),
            ruta_imagen=p.get("rutaImagen"),
            verificada=bool(p.get("verificada", False)),
        )


class ReporteAdminDto(_Dto):
    id: uuid.UUID
    pregunta_id: uuid.UUID
    codigo: str | None
    enunciado: str | None
    motivo: str
    comentario: str | None
    estado: str
    nota: str | None
    creado_en: datetime


class CerrarReporteRequest(_Dto):
    estado: Literal["resuelto", "descartado"]
    nota: str | None = Field(default=None, max_length=1000)


class CorreccionRequest(_Dto):
    enunciado: str | None = Field(default=None, min_length=1, max_length=4000)
    opciones: list[str] | None = Field(default=None, max_length=5)
    respuesta: str | None = Field(default=None, min_length=1, max_length=1)
    explicacion: str | None = Field(default=None, min_length=1, max_length=500)


class CorreccionDto(_Dto):
    version: int
    pregunta: PreguntaAdminDto


class AprobacionRequest(_Dto):
    comentario: str | None = Field(default=None, max_length=500)


class AprobacionDto(_Dto):
    aprobaciones: int
    verificada: bool
    version: int | None


class PendienteDto(_Dto):
    pregunta: PreguntaAdminDto
    aprobaciones: int
    aprobada_por_mi: bool


def _resumen_de_preguntas(sesion: Session) -> dict[str, dict[str, Any]]:
    try:
        return {p["id"]: p for p in revisar.contenido_actual(sesion).get("preguntas", [])}
    except RecursoNoEncontradoError:
        return {}  # aún no hay banco: los reportes se listan sin el texto de la pregunta


def _reporte_dto(r: Reporte, preguntas: dict[str, dict[str, Any]]) -> ReporteAdminDto:
    pregunta = preguntas.get(str(r.pregunta_id), {})
    return ReporteAdminDto(
        id=r.id,
        pregunta_id=r.pregunta_id,
        codigo=pregunta.get("codigo"),
        enunciado=pregunta.get("enunciado"),
        motivo=r.motivo,
        comentario=r.comentario,
        estado=r.estado,
        nota=r.nota,
        creado_en=r.creado_en,
    )


@router.get("/reportes")
def listar_reportes(
    sesion: SesionDep,
    estado: Literal["pendiente", "resuelto", "descartado"] | None = None,
    limite: Annotated[int, Query(ge=1, le=500)] = 200,
) -> list[ReporteAdminDto]:
    reportes = RepositorioReportesSql(sesion).listar(estado, limite)
    preguntas = _resumen_de_preguntas(sesion)
    return [_reporte_dto(r, preguntas) for r in reportes]


@router.patch("/reportes/{reporte_id}")
def cerrar_reporte(
    reporte_id: uuid.UUID, datos: CerrarReporteRequest, sesion: SesionDep
) -> ReporteAdminDto:
    repositorio = RepositorioReportesSql(sesion)
    actual = repositorio.obtener(reporte_id)
    if actual is None:
        raise RecursoNoEncontradoError("No existe ese reporte.")
    if actual.estado != ESTADO_PENDIENTE:
        raise ConflictoError("Ese reporte ya está cerrado.")
    nota = (datos.nota or "").strip() or None
    cerrado = repositorio.cerrar(reporte_id, datos.estado, nota)
    if cerrado is None:  # se borró entre la lectura y el cierre
        raise RecursoNoEncontradoError("No existe ese reporte.")
    return _reporte_dto(cerrado, _resumen_de_preguntas(sesion))


@router.get("/preguntas/{pregunta_id}")
def ver_pregunta(pregunta_id: uuid.UUID, sesion: SesionDep) -> PreguntaAdminDto:
    return PreguntaAdminDto.desde(revisar.obtener_pregunta(sesion, pregunta_id))


@router.patch("/preguntas/{pregunta_id}")
def corregir_pregunta(
    pregunta_id: uuid.UUID, datos: CorreccionRequest, sesion: SesionDep
) -> CorreccionDto:
    """Corrige y publica una versión nueva del banco; las aprobaciones anteriores se anulan."""
    cambios = datos.model_dump(exclude_none=True)
    resultado = revisar.corregir_pregunta(sesion, pregunta_id, cambios)
    return CorreccionDto(
        version=resultado.version, pregunta=PreguntaAdminDto.desde(resultado.pregunta)
    )


@router.post("/preguntas/{pregunta_id}/aprobar-revision")
def aprobar_revision(
    pregunta_id: uuid.UUID, datos: AprobacionRequest, sesion: SesionDep, revisor: RevisorDep
) -> AprobacionDto:
    """Dos revisores distintos verifican; el mismo no puede aprobar dos veces (409)."""
    comentario = (datos.comentario or "").strip() or None
    r = revisar.aprobar_revision(sesion, pregunta_id, revisor.id, comentario)
    return AprobacionDto(aprobaciones=r.aprobaciones, verificada=r.verificada, version=r.version)


@router.get("/revisiones/pendientes")
def revisiones_pendientes(sesion: SesionDep, revisor: RevisorDep) -> list[PendienteDto]:
    return [
        PendienteDto(
            pregunta=PreguntaAdminDto.desde(f.pregunta),
            aprobaciones=f.aprobaciones,
            aprobada_por_mi=f.aprobada_por_mi,
        )
        for f in revisar.pendientes_de_revision(sesion, revisor.id)
    ]
