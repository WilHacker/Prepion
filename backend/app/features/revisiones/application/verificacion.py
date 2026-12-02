"""Aprobaciones vigentes de cada pregunta (compartido con la publicación de exámenes)."""

import uuid
from collections.abc import Iterable
from typing import Any

from sqlmodel import Session, col, select

from app.features.revisiones.domain.verificacion import APROBACIONES_NECESARIAS, huella_de
from app.features.revisiones.infrastructure.persistence.tablas import RevisionPreguntaTabla


def uuid_o_none(valor: object) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(valor))
    except ValueError:
        return None


def votos_de(sesion: Session, ids: Iterable[uuid.UUID]) -> list[RevisionPreguntaTabla]:
    ids = list(ids)
    if not ids:
        return []
    consulta = select(RevisionPreguntaTabla).where(col(RevisionPreguntaTabla.pregunta_id).in_(ids))
    return list(sesion.exec(consulta).all())


def revisores_vigentes(
    pregunta: dict[str, Any], votos: list[RevisionPreguntaTabla]
) -> set[uuid.UUID]:
    id_pregunta, huella = uuid_o_none(pregunta.get("id")), huella_de(pregunta)
    return {v.revisor_id for v in votos if v.pregunta_id == id_pregunta and v.huella == huella}


def marcar_verificadas(sesion: Session, preguntas: list[dict[str, Any]]) -> None:
    """Pone `verificada` en cada pregunta según las aprobaciones vigentes de su contenido."""
    ids = [i for p in preguntas if (i := uuid_o_none(p.get("id"))) is not None]
    votos = votos_de(sesion, ids)
    for p in preguntas:
        p["verificada"] = len(revisores_vigentes(p, votos)) >= APROBACIONES_NECESARIAS
