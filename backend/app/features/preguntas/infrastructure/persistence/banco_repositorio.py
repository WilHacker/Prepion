import uuid
from typing import Any

from sqlmodel import Session, col, select

from app.features.examenes.infrastructure.persistence.tablas import ExamenTabla
from app.features.preguntas.domain.banco import BancoVersion
from app.features.preguntas.infrastructure.persistence.tablas import (
    BancoVersionTabla,
    PreguntaTabla,
    TemaTabla,
)


def _a_uuid(val: Any) -> uuid.UUID:
    if isinstance(val, uuid.UUID):
        return val
    try:
        return uuid.UUID(str(val))
    except (ValueError, TypeError):
        return uuid.uuid5(uuid.NAMESPACE_DNS, str(val))


class BancoRepositorioSql:
    def __init__(self, sesion: Session) -> None:
        self._sesion = sesion

    def obtener_actual(self) -> BancoVersion | None:
        consulta = (
            select(BancoVersionTabla).order_by(col(BancoVersionTabla.version).desc()).limit(1)
        )
        fila = self._sesion.exec(consulta).first()
        if fila is None:
            return None
        return BancoVersion(fila.version, fila.cantidad, fila.creado_en)

    def obtener_contenido(self, version: int) -> dict[str, Any] | None:
        consulta = select(BancoVersionTabla).where(BancoVersionTabla.version == version)
        fila = self._sesion.exec(consulta).first()
        return None if fila is None else fila.contenido

    def existe_version(self, version: int) -> bool:
        consulta = select(BancoVersionTabla.id).where(BancoVersionTabla.version == version)
        return self._sesion.exec(consulta).first() is not None

    def guardar(self, version: int, cantidad: int, contenido: dict[str, Any]) -> None:
        self._sesion.add(BancoVersionTabla(version=version, cantidad=cantidad, contenido=contenido))
        self._persistir_tablas_relacionales(contenido)
        self._sesion.commit()

    def volcar_a_tablas(self, contenido: dict[str, Any]) -> None:
        self._persistir_tablas_relacionales(contenido)
        self._sesion.commit()

    def _persistir_tablas_relacionales(self, contenido: dict[str, Any]) -> None:
        self._persistir_examenes(contenido.get("examenes"))
        self._persistir_temas(contenido.get("temas"))
        self._persistir_preguntas(contenido.get("preguntas"))

    def _persistir_examenes(self, examenes: Any) -> None:
        if not isinstance(examenes, list):
            return
        for fila in examenes:
            if isinstance(fila, dict):
                self._upsert_examen(fila)
        self._sesion.flush()

    def _upsert_examen(self, datos: dict[str, Any]) -> None:
        e_id = _a_uuid(datos.get("id") or uuid.uuid4())
        archivo = str(datos.get("archivo") or f"examen_{e_id}.pdf")
        existente = (
            self._sesion.get(ExamenTabla, e_id)
            or self._sesion.exec(select(ExamenTabla).where(ExamenTabla.archivo == archivo)).first()
        )
        if existente:
            existente.archivo = archivo
            existente.gestion = str(datos.get("gestion") or existente.gestion)
            existente.tipo = str(datos.get("tipo") or existente.tipo)
            existente.url = str(datos.get("url") or existente.url or "")
            self._sesion.add(existente)
            return
        self._sesion.add(
            ExamenTabla(
                id=e_id,
                archivo=archivo,
                gestion=str(datos.get("gestion") or ""),
                tipo=str(datos.get("tipo") or ""),
                url=str(datos.get("url") or ""),
            )
        )

    def _persistir_temas(self, temas: Any) -> None:
        if not isinstance(temas, list):
            return
        for fila in temas:
            if isinstance(fila, dict):
                self._upsert_tema(fila)
        self._sesion.flush()

    def _upsert_tema(self, datos: dict[str, Any]) -> None:
        t_id = _a_uuid(datos.get("id") or uuid.uuid4())
        materia = str(datos.get("materia") or "")
        nombre = str(datos.get("nombre") or "")
        existente = self._sesion.get(TemaTabla, t_id)
        if not existente and materia and nombre:
            existente = self._sesion.exec(
                select(TemaTabla).where(TemaTabla.materia == materia, TemaTabla.nombre == nombre)
            ).first()
        if existente:
            existente.materia = materia or existente.materia
            existente.nombre = nombre or existente.nombre
            self._sesion.add(existente)
            return
        self._sesion.add(TemaTabla(id=t_id, materia=materia, nombre=nombre))

    def _persistir_preguntas(self, preguntas: Any) -> None:
        if not isinstance(preguntas, list):
            return
        default_examen_id = uuid.uuid5(uuid.NAMESPACE_DNS, "default_examen")
        for idx, fila in enumerate(preguntas):
            if isinstance(fila, dict):
                self._upsert_pregunta(fila, idx, default_examen_id)
        self._sesion.flush()

    def _asegurar_referencias_pregunta(self, ex_id: uuid.UUID, tm_id: uuid.UUID | None) -> None:
        if not self._sesion.get(ExamenTabla, ex_id):
            self._sesion.add(
                ExamenTabla(
                    id=ex_id,
                    archivo=f"examen_{ex_id}.pdf",
                    gestion="2-2026",
                    tipo="1op",
                    url="",
                )
            )
            self._sesion.flush()
        if tm_id and not self._sesion.get(TemaTabla, tm_id):
            self._sesion.add(TemaTabla(id=tm_id, materia="General", nombre="General"))
            self._sesion.flush()

    def _upsert_pregunta(
        self, datos: dict[str, Any], idx: int, default_examen_id: uuid.UUID
    ) -> None:
        p_id = _a_uuid(datos.get("id") or uuid.uuid4())
        ex_id = _a_uuid(datos["examenId"]) if datos.get("examenId") else default_examen_id
        tm_id = _a_uuid(datos["temaId"]) if datos.get("temaId") else None
        self._asegurar_referencias_pregunta(ex_id, tm_id)

        codigo = str(datos.get("codigo") or f"P{idx + 1}")
        existente = (
            self._sesion.get(PreguntaTabla, p_id)
            or self._sesion.exec(
                select(PreguntaTabla).where(
                    PreguntaTabla.examen_id == ex_id, PreguntaTabla.codigo == codigo
                )
            ).first()
        )
        enunciado = str(datos.get("enunciado") or "")
        opciones = [str(o) for o in (datos.get("opciones") or [])]
        imagen_cruda = datos.get("rutaImagen") or datos.get("imagen")
        imagen = str(imagen_cruda) if imagen_cruda is not None else None
        respuesta_cruda = datos.get("respuesta")
        respuesta = str(respuesta_cruda) if respuesta_cruda is not None else None
        explicacion_cruda = datos.get("explicacion")
        explicacion = str(explicacion_cruda) if explicacion_cruda is not None else None
        fuente_cruda = datos.get("fuente")
        fuente = str(fuente_cruda) if fuente_cruda is not None else None
        estado = str(datos.get("estado") or "publicada")

        if existente:
            existente.examen_id = ex_id
            existente.codigo = codigo
            existente.tema_id = tm_id
            existente.enunciado = enunciado or existente.enunciado
            existente.opciones = opciones or existente.opciones
            if "rutaImagen" in datos or "imagen" in datos:
                existente.imagen = imagen  # `None` quita la imagen
            existente.respuesta = respuesta or existente.respuesta
            existente.explicacion = explicacion or existente.explicacion
            existente.fuente = fuente or existente.fuente
            existente.estado = estado
            self._sesion.add(existente)
            return
        self._sesion.add(
            PreguntaTabla(
                id=p_id,
                examen_id=ex_id,
                codigo=codigo,
                tema_id=tm_id,
                enunciado=enunciado,
                opciones=opciones,
                imagen=imagen,
                respuesta=respuesta,
                explicacion=explicacion,
                fuente=fuente,
                estado=estado,
            )
        )
