import uuid
from datetime import datetime

from sqlmodel import Session, col, select

from app.features.auth.infrastructure.persistence.tablas import UsuarioTabla
from app.features.preguntas.infrastructure.persistence.tablas import PreguntaTabla, TemaTabla
from app.features.ranking.domain.puntaje import RespuestaRanking
from app.features.sincronizacion.infrastructure.persistence.tablas import RespuestaTabla


class RepositorioRankingSql:
    def __init__(self, sesion: Session) -> None:
        self._sesion = sesion

    def respuestas(self, desde: datetime | None, materia: str | None) -> list[RespuestaRanking]:
        # ponytail: se agrupa en Python; con cientos de miles de respuestas pasar a SQL o cachear.
        consulta = select(RespuestaTabla)
        if materia is not None:
            consulta = (
                consulta.join(
                    PreguntaTabla, col(PreguntaTabla.id) == col(RespuestaTabla.pregunta_id)
                )
                .join(TemaTabla, col(TemaTabla.id) == col(PreguntaTabla.tema_id))
                .where(col(TemaTabla.materia) == materia)
            )
        if desde is not None:
            consulta = consulta.where(col(RespuestaTabla.respondida_en) >= desde)
        return [
            RespuestaRanking(
                r.usuario_id, r.pregunta_id, r.es_correcta, r.tiempo_ms, r.respondida_en
            )
            for r in self._sesion.exec(consulta).all()
        ]

    def aliases(self, ids: list[uuid.UUID]) -> dict[uuid.UUID, str | None]:
        if not ids:
            return {}
        filas = self._sesion.exec(
            select(UsuarioTabla.id, UsuarioTabla.alias).where(col(UsuarioTabla.id).in_(ids))
        ).all()
        return dict(filas)

    def alias_de(self, usuario_id: uuid.UUID) -> str | None:
        return self._sesion.exec(
            select(UsuarioTabla.alias).where(UsuarioTabla.id == usuario_id)
        ).first()

    def fijar_alias(self, usuario_id: uuid.UUID, alias: str | None) -> None:
        usuario = self._sesion.get(UsuarioTabla, usuario_id)
        if usuario is None:
            raise LookupError(str(usuario_id))
        usuario.alias = alias
        self._sesion.add(usuario)
        self._sesion.commit()
