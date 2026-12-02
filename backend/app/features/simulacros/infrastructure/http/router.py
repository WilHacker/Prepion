import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, Self

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.core.database import get_session
from app.core.limites import LIMITE_SINCRONIZACION, limiter
from app.features.auth.domain.identidad import IdentidadUsuario
from app.features.auth.infrastructure.http.dependencias import asegurar_identidad_en_bd
from app.features.simulacros.domain.calificacion import calificar
from app.features.simulacros.infrastructure.persistence.tablas import SimulacroTabla
from app.shared.domain.errores import ConflictoError

router = APIRouter(prefix="/simulacros", tags=["simulacros"])
SesionDep = Annotated[Session, Depends(get_session)]
IdentidadDep = Annotated[IdentidadUsuario, Depends(asegurar_identidad_en_bd)]

MAX_PREGUNTAS = 100
MAX_MATERIAS = 10
MAX_DURACION_MS = 6 * 60 * 60 * 1000


class _Dto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class MateriaResultadoDto(_Dto):
    materia: str = Field(min_length=1, max_length=60)
    correctas: int = Field(ge=0)
    total: int = Field(ge=1)

    @model_validator(mode="after")
    def _coherente(self) -> Self:
        if self.correctas > self.total:
            raise ValueError("Hay más correctas que preguntas en una materia.")
        return self


class SimulacroEntradaDto(_Dto):
    id_simulacro: uuid.UUID
    modo: Literal["completo", "rapido"]
    total_preguntas: int = Field(ge=1, le=MAX_PREGUNTAS)
    correctas: int = Field(ge=0)
    tiempo_ms: int = Field(ge=0, le=MAX_DURACION_MS)
    limite_ms: int = Field(ge=1, le=MAX_DURACION_MS)
    entrega_automatica: bool = False
    finalizado_en: datetime
    por_materia: list[MateriaResultadoDto] = Field(max_length=MAX_MATERIAS)

    @model_validator(mode="after")
    def _coherente(self) -> Self:
        if self.correctas > self.total_preguntas:
            raise ValueError("Hay más correctas que preguntas.")
        if self.tiempo_ms > self.limite_ms:
            raise ValueError("El tiempo empleado no puede pasar del límite.")
        if (
            sum(m.total for m in self.por_materia) != self.total_preguntas
            or sum(m.correctas for m in self.por_materia) != self.correctas
        ):
            raise ValueError("El desglose por materia no suma el total del simulacro.")
        return self


class SimulacroDto(_Dto):
    id_simulacro: uuid.UUID
    modo: str
    total_preguntas: int
    correctas: int
    puntaje: int
    aprobado: bool
    tiempo_ms: int
    limite_ms: int
    entrega_automatica: bool
    finalizado_en: datetime
    por_materia: list[dict[str, Any]]

    @classmethod
    def desde(cls, f: SimulacroTabla) -> "SimulacroDto":
        return cls(
            id_simulacro=f.id_simulacro,
            modo=f.modo,
            total_preguntas=f.total_preguntas,
            correctas=f.correctas,
            puntaje=f.puntaje,
            aprobado=f.aprobado,
            tiempo_ms=f.tiempo_ms,
            limite_ms=f.limite_ms,
            entrega_automatica=f.entrega_automatica,
            finalizado_en=f.finalizado_en,
            por_materia=f.por_materia,
        )


def _fila_nueva(datos: SimulacroEntradaDto, usuario_id: uuid.UUID) -> SimulacroTabla:
    # El puntaje y el aprobado se calculan aquí: el celular no puede mandar otra nota.
    puntaje, aprobado = calificar(datos.correctas, datos.total_preguntas)
    return SimulacroTabla(
        id_simulacro=datos.id_simulacro,
        usuario_id=usuario_id,
        modo=datos.modo,
        total_preguntas=datos.total_preguntas,
        correctas=datos.correctas,
        puntaje=puntaje,
        aprobado=aprobado,
        tiempo_ms=datos.tiempo_ms,
        limite_ms=datos.limite_ms,
        entrega_automatica=datos.entrega_automatica,
        finalizado_en=datos.finalizado_en,
        por_materia=[m.model_dump(by_alias=True) for m in datos.por_materia],
    )


def _existente(
    sesion: Session, datos: SimulacroEntradaDto, usuario_id: uuid.UUID
) -> SimulacroTabla | None:
    fila = sesion.get(SimulacroTabla, datos.id_simulacro)
    if fila is not None and fila.usuario_id != usuario_id:
        raise ConflictoError("Ese identificador de simulacro ya está en uso.")
    return fila


@router.post("", status_code=201)
@limiter.limit(LIMITE_SINCRONIZACION)
def registrar_simulacro(
    request: Request,
    datos: SimulacroEntradaDto,
    identidad: IdentidadDep,
    sesion: SesionDep,
    respuesta: Response,
) -> SimulacroDto:
    """Guarda un simulacro entregado; reenviarlo es seguro (devuelve el ya guardado con 200)."""
    fila = _existente(sesion, datos, identidad.usuario_id)
    if fila is None:
        sesion.add(_fila_nueva(datos, identidad.usuario_id))
        try:
            sesion.commit()
        except IntegrityError:  # dos envíos simultáneos del mismo simulacro
            sesion.rollback()
            respuesta.status_code = 200
        fila = _existente(sesion, datos, identidad.usuario_id)
    else:
        respuesta.status_code = 200
    if fila is None:  # no debería pasar: se guardó o ya existía
        raise ConflictoError("No se pudo guardar el simulacro; reintenta.")
    return SimulacroDto.desde(fila)


@router.get("/mios")
def mis_simulacros(
    identidad: IdentidadDep,
    sesion: SesionDep,
    limite: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[SimulacroDto]:
    consulta = (
        select(SimulacroTabla)
        .where(SimulacroTabla.usuario_id == identidad.usuario_id)
        .order_by(col(SimulacroTabla.finalizado_en).desc())
        .limit(limite)
    )
    return [SimulacroDto.desde(f) for f in sesion.exec(consulta).all()]
