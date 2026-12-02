import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from sqlmodel import Session

from app.core.database import get_session
from app.features.auth.application.use_cases.asegurar_usuario_anonimo import AsegurarUsuarioAnonimo
from app.features.auth.infrastructure.persistence.repositorio_usuarios_sql import (
    RepositorioUsuariosSql,
)
from app.features.cuentas.infrastructure.persistence.repositorio_cuentas_sql import (
    RepositorioCuentasSql,
)
from app.features.cuentas.infrastructure.tokens import leer_token
from app.features.ranking.application.consultar_ranking import (
    LIMITE_MAXIMO,
    FilaRanking,
    Periodo,
    Ranking,
    consultar_ranking,
)
from app.features.ranking.domain.puntaje import etiqueta_publica, limpiar_alias
from app.features.ranking.infrastructure.persistence.repositorio_ranking_sql import (
    RepositorioRankingSql,
)
from app.shared.domain.errores import NoAutorizadoError

router = APIRouter(tags=["ranking"])
SesionDep = Annotated[Session, Depends(get_session)]


class _Dto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class FilaRankingDto(_Dto):
    posicion: int
    alias: str
    puntaje: int
    racha_dias: int
    precision_porcentaje: int
    total_respondidas: int
    es_yo: bool


class RankingDto(_Dto):
    periodo: str
    materia: str | None
    top: list[FilaRankingDto]
    mi_posicion: FilaRankingDto | None
    total_participantes: int
    generado_en: datetime


class AliasEntrada(_Dto):
    alias: str | None = Field(default=None, max_length=60)


class AliasDto(_Dto):
    alias: str | None
    etiqueta_publica: str


def _fila(f: FilaRanking) -> FilaRankingDto:
    return FilaRankingDto(**vars(f))


def _ranking(r: Ranking) -> RankingDto:
    return RankingDto(
        periodo=r.periodo,
        materia=r.materia,
        top=[_fila(f) for f in r.top],
        mi_posicion=None if r.mi_posicion is None else _fila(r.mi_posicion),
        total_participantes=r.total_participantes,
        generado_en=r.generado_en,
    )


def solicitante_opcional(
    authorization: Annotated[str | None, Header()] = None,
    x_usuario_id: Annotated[str | None, Header(alias="X-Usuario-Id")] = None,
) -> uuid.UUID | None:
    """Quién pregunta: la cuenta del token o el UUID anónimo del celular; si no hay, nadie."""
    esquema, _, token = (authorization or "").partition(" ")
    if esquema.lower() == "bearer" and token.strip():
        return leer_token(token.strip())
    try:
        return uuid.UUID((x_usuario_id or "").strip())
    except ValueError:
        return None


def _solicitante_obligatorio(
    sesion: SesionDep,
    authorization: Annotated[str | None, Header()] = None,
    x_usuario_id: Annotated[str | None, Header(alias="X-Usuario-Id")] = None,
) -> uuid.UUID:
    """Para editar: la cuenta con su token, o un anónimo con su UUID (nunca una cuenta por UUID)."""
    esquema, _, token = (authorization or "").partition(" ")
    if esquema.lower() == "bearer" and token.strip():
        return leer_token(token.strip())
    solicitante = solicitante_opcional(None, x_usuario_id)
    if solicitante is None:
        raise NoAutorizadoError("Identifícate (sesión o X-Usuario-Id) para editar tu alias.")
    cuenta = RepositorioCuentasSql(sesion).buscar_por_id(solicitante)
    if cuenta is not None and not cuenta.es_anonimo:
        raise NoAutorizadoError(
            "Las cuentas registradas deben iniciar sesión para editar su alias."
        )
    if cuenta is None:
        AsegurarUsuarioAnonimo(RepositorioUsuariosSql(sesion)).ejecutar(solicitante)
    return solicitante


@router.get("/ranking")
def ranking(
    sesion: SesionDep,
    solicitante: Annotated[uuid.UUID | None, Depends(solicitante_opcional)],
    periodo: Periodo = "semanal",
    materia: Annotated[str | None, Query(max_length=60)] = None,
    limite: Annotated[int, Query(ge=1, le=LIMITE_MAXIMO)] = LIMITE_MAXIMO,
) -> RankingDto:
    """Top público (solo alias y cifras) y, si se identifica, la posición de quien pregunta."""
    return _ranking(
        consultar_ranking(
            RepositorioRankingSql(sesion),
            periodo=periodo,
            materia=materia,
            limite=limite,
            solicitante=solicitante,
        )
    )


def _alias_dto(usuario_id: uuid.UUID, alias: str | None) -> AliasDto:
    return AliasDto(alias=alias, etiqueta_publica=etiqueta_publica(usuario_id, alias))


@router.get("/cuentas/alias")
def ver_alias(
    usuario_id: Annotated[uuid.UUID, Depends(_solicitante_obligatorio)], sesion: SesionDep
) -> AliasDto:
    return _alias_dto(usuario_id, RepositorioRankingSql(sesion).alias_de(usuario_id))


@router.patch("/cuentas/alias")
def cambiar_alias(
    datos: AliasEntrada,
    usuario_id: Annotated[uuid.UUID, Depends(_solicitante_obligatorio)],
    sesion: SesionDep,
) -> AliasDto:
    """Un alias vacío o nulo vuelve a la etiqueta "Postulante #XXXX"."""
    texto = (datos.alias or "").strip()
    alias = limpiar_alias(texto) if texto else None
    RepositorioRankingSql(sesion).fijar_alias(usuario_id, alias)
    return _alias_dto(usuario_id, alias)
