from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from sqlalchemy import func
from sqlmodel import Session, col, select

from app.core.database import get_session
from app.features.administracion.application.catalogo_portal import (
    Analizador,
    descargar_del_catalogo,
    listar_catalogo,
    registrar_recoleccion,
)
from app.features.administracion.application.publicar_examen_curado import (
    PreguntaExtraidaAdminDto,
    PublicarExamenRequestDto,
    ResultadoPublicacionExamenDto,
    extraer_preguntas_de_pdf,
    publicar_preguntas_al_banco,
    resolver_pdf,
    validar_nombre_pdf,
)
from app.features.administracion.infrastructure.analizador_pdf import analizar_pdf
from app.features.auth.infrastructure.persistence.tablas import UsuarioTabla
from app.features.conocimiento.application.recalibrar_conocimiento import (
    ResumenRecalibracionDto,
    recalibrar_conocimiento,
)
from app.features.conocimiento.infrastructure.persistence.adaptadores_sql import (
    BancoPublicadoSql,
    PaquetesConocimientoSql,
    RespuestasRealesSql,
)
from app.features.conocimiento.infrastructure.persistence.tablas import PaqueteConocimientoTabla
from app.features.cuentas.infrastructure.http.router import cuenta_admin
from app.features.examenes.application.recolectar_examenes import (
    Portal,
    ResultadoRecoleccionDto,
    recolectar_examenes,
)
from app.features.examenes.infrastructure.http.router import obtener_carpeta, obtener_portal
from app.features.examenes.infrastructure.persistence.tablas import ExamenPortalTabla
from app.features.preguntas.application.imagenes_preguntas import MAX_BYTES, guardar_imagen
from app.features.preguntas.infrastructure.http.router import obtener_carpeta_imagenes
from app.features.preguntas.infrastructure.persistence.tablas import (
    BancoVersionTabla,
    PreguntaTabla,
)
from app.features.sincronizacion.infrastructure.persistence.tablas import RespuestaTabla
from app.shared.domain.errores import ReglaDeNegocioError

router = APIRouter(prefix="/admin", tags=["administracion"], dependencies=[Depends(cuenta_admin)])
SesionDep = Annotated[Session, Depends(get_session)]


def obtener_analizador() -> Analizador:
    return analizar_pdf


class _Dto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class ResumenDto(_Dto):
    usuarios: int
    respuestas: int
    preguntas_publicadas: int
    banco_version: int | None
    paquete_version: int | None
    paquete_origen: str | None
    examenes_descargados: int


class ImagenSubidaDto(_Dto):
    ruta_imagen: str


class ExamenAnalizadoDto(_Dto):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    archivo: str
    titulo: str
    estado: str
    tamano_bytes: int | None
    paginas: int
    preguntas: int
    con_cinco_opciones: int
    veredicto: str
    motivo: str


def _contar(sesion: Session, tabla: type) -> int:
    return sesion.exec(select(func.count()).select_from(tabla)).one()


@router.get("/resumen")
def resumen(sesion: SesionDep, carpeta: Annotated[Path, Depends(obtener_carpeta)]) -> ResumenDto:
    banco = sesion.exec(
        select(col(BancoVersionTabla.version)).order_by(col(BancoVersionTabla.version).desc())
    ).first()
    paquete = sesion.exec(
        select(PaqueteConocimientoTabla).order_by(col(PaqueteConocimientoTabla.version).desc())
    ).first()
    return ResumenDto(
        usuarios=_contar(sesion, UsuarioTabla),
        respuestas=_contar(sesion, RespuestaTabla),
        preguntas_publicadas=sesion.exec(
            select(func.count())
            .select_from(PreguntaTabla)
            .where(col(PreguntaTabla.estado) == "publicada")
        ).one(),
        banco_version=banco,
        paquete_version=None if paquete is None else paquete.version,
        paquete_origen=None if paquete is None else str(paquete.contenido.get("origen")),
        examenes_descargados=len(list(carpeta.glob("*.pdf"))) if carpeta.exists() else 0,
    )


@router.get("/examenes")
def examenes(
    sesion: SesionDep,
    carpeta: Annotated[Path, Depends(obtener_carpeta)],
    analizador: Annotated[Analizador, Depends(obtener_analizador)],
    incluir_pendientes: Annotated[bool, Query(alias="incluirPendientes")] = False,
) -> list[ExamenAnalizadoDto]:
    filas = listar_catalogo(sesion, carpeta, analizador, incluir_pendientes=incluir_pendientes)
    return [ExamenAnalizadoDto.model_validate(f) for f in filas]


@router.post("/examenes/recolectar")
def recolectar(
    sesion: SesionDep,
    portal: Annotated[Portal, Depends(obtener_portal)],
    carpeta: Annotated[Path, Depends(obtener_carpeta)],
    analizador: Annotated[Analizador, Depends(obtener_analizador)],
    limite: Annotated[int, Query(ge=0, le=50)] = 10,
) -> ResultadoRecoleccionDto:
    """Con `limite=0` solo actualiza el catálogo, sin descargar."""
    resultado = recolectar_examenes(portal, carpeta, limite)
    registrar_recoleccion(sesion, carpeta, analizador, resultado)
    return ResultadoRecoleccionDto.desde(resultado)


@router.post("/examenes/{archivo}/descargar")
def descargar_examen(
    archivo: str,
    sesion: SesionDep,
    portal: Annotated[Portal, Depends(obtener_portal)],
    carpeta: Annotated[Path, Depends(obtener_carpeta)],
    analizador: Annotated[Analizador, Depends(obtener_analizador)],
) -> ExamenAnalizadoDto:
    fila: ExamenPortalTabla = descargar_del_catalogo(sesion, portal, carpeta, analizador, archivo)
    return ExamenAnalizadoDto.model_validate(fila)


# `:path` para que un `../` llegue a la validación y responda 422.
@router.get("/examenes/{archivo:path}/pdf", response_class=FileResponse)
def ver_pdf(archivo: str, carpeta: Annotated[Path, Depends(obtener_carpeta)]) -> FileResponse:
    return FileResponse(
        resolver_pdf(carpeta, archivo),
        media_type="application/pdf",
        filename=archivo,
        content_disposition_type="inline",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.get("/examenes/{archivo}/preguntas")
def preguntas_del_examen(
    archivo: str,
    carpeta: Annotated[Path, Depends(obtener_carpeta)],
) -> list[PreguntaExtraidaAdminDto]:
    return [
        PreguntaExtraidaAdminDto(
            codigo=p.codigo,
            materia=p.materia,
            enunciado=p.enunciado,
            opciones=list(p.opciones),
            requiere_imagen=p.requiere_imagen,
            duplicada_de=p.duplicada_de,
        )
        for p in extraer_preguntas_de_pdf(carpeta, archivo)
        if not p.duplicada_de
    ]


@router.put("/examenes/{archivo}/preguntas/{codigo}/imagen")
async def subir_imagen(
    archivo: str,
    codigo: str,
    peticion: Request,
    carpeta: Annotated[Path, Depends(obtener_carpeta_imagenes)],
) -> ImagenSubidaDto:
    """El cuerpo es la imagen cruda (sin multipart); sube o reemplaza la de una pregunta."""
    validar_nombre_pdf(archivo)
    if int(peticion.headers.get("content-length") or 0) > MAX_BYTES:
        raise ReglaDeNegocioError("La imagen debe pesar entre 1 byte y 2 MB.")
    tipo = peticion.headers.get("content-type", "")
    examen = archivo.removesuffix(".pdf").replace(".", "-")
    # ponytail: los archivos reemplazados quedan huérfanos en disco; limpiar si llegan a molestar.
    nombre = guardar_imagen(carpeta, examen, codigo, await peticion.body(), tipo)
    return ImagenSubidaDto(ruta_imagen=nombre)


@router.post("/examenes/{archivo}/publicar")
def publicar_examen(
    archivo: str,
    cuerpo: PublicarExamenRequestDto,
    sesion: SesionDep,
    carpeta: Annotated[Path, Depends(obtener_carpeta)],
    imagenes: Annotated[Path, Depends(obtener_carpeta_imagenes)],
) -> ResultadoPublicacionExamenDto:
    return publicar_preguntas_al_banco(sesion, carpeta, archivo, cuerpo.preguntas, imagenes)


@router.post("/conocimiento/recalibrar")
def recalibrar(sesion: SesionDep) -> ResumenRecalibracionDto:
    return recalibrar_conocimiento(
        BancoPublicadoSql(sesion), RespuestasRealesSql(sesion), PaquetesConocimientoSql(sesion)
    )
