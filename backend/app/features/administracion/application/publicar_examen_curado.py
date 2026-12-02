"""Extrae preguntas de un PDF descargado y las publica en una nueva versión del banco."""

import copy
import re
import tempfile
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel
from sqlmodel import Session

from app.features.examenes.domain.parseo_catalogo import inferir_gestion_y_tipo
from app.features.examenes.domain.pregunta_extraida import PreguntaExtraida
from app.features.examenes.infrastructure.adapters.extractor_pdf import extraer_preguntas
from app.features.preguntas.application.imagenes_preguntas import resolver_imagen
from app.features.preguntas.infrastructure.persistence.banco_repositorio import BancoRepositorioSql
from app.features.revisiones.application.verificacion import marcar_verificadas
from app.shared.domain.errores import RecursoNoEncontradoError, ReglaDeNegocioError

_NOMBRE_PDF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*\.pdf$")
_RESPUESTAS_VALIDAS = frozenset({"A", "B", "C", "D", "E"})
_ETIQUETA_TIPO = {
    "1op": "1.ª opción",
    "2op": "2.ª opción",
    "3op": "3.ª opción",
    "unica": "opción única",
    "preu": "curso preuniversitario",
    "propedeutico": "curso propedéutico",
}


class _Dto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class PreguntaExtraidaAdminDto(_Dto):
    codigo: str
    materia: str
    enunciado: str
    opciones: list[str]
    requiere_imagen: bool
    duplicada_de: str | None = None


class PreguntaCuradaEntradaDto(_Dto):
    codigo: str
    respuesta: str = Field(min_length=1, max_length=1)
    tema: str = Field(min_length=1, max_length=120)
    explicacion: str = Field(min_length=1, max_length=500)
    # Correcciones del curador; si faltan se usa lo que extrajo el PDF.
    enunciado: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
        | None
    ) = None
    opciones: list[Annotated[str, StringConstraints(max_length=500)]] | None = Field(
        default=None, max_length=5
    )
    # Ausente: se conserva la imagen publicada; `null`: se quita; nombre: la subida por el admin.
    ruta_imagen: str | None = None


class PublicarExamenRequestDto(_Dto):
    preguntas: list[PreguntaCuradaEntradaDto] = Field(min_length=1)


class ResultadoPublicacionExamenDto(_Dto):
    version: int
    agregadas: int
    total_banco: int


def validar_nombre_pdf(archivo: str) -> None:
    if not _NOMBRE_PDF.fullmatch(archivo) or ".." in archivo:
        raise ReglaDeNegocioError(f"Nombre de archivo no permitido: {archivo}")


def resolver_pdf(carpeta: Path, archivo: str) -> Path:
    validar_nombre_pdf(archivo)
    ruta = carpeta / archivo
    if not ruta.is_file():
        raise RecursoNoEncontradoError(f"No se encontró el examen descargado {archivo}.")
    return ruta


def extraer_preguntas_de_pdf(carpeta: Path, archivo: str) -> list[PreguntaExtraida]:
    """Ejecuta PyMuPDF sobre el PDF descargado (sin escribir imágenes permanentes)."""
    ruta = resolver_pdf(carpeta, archivo)
    with tempfile.TemporaryDirectory() as temporal:
        extraidas = extraer_preguntas(ruta, Path(temporal))
    unicas: dict[str, PreguntaExtraida] = {}
    for p in extraidas:
        if p.duplicada_de:
            continue
        anterior = unicas.get(p.codigo)
        if anterior is None or _contar_opciones(p) > _contar_opciones(anterior):
            unicas[p.codigo] = p
    return list(unicas.values())


def _contar_opciones(pregunta: PreguntaExtraida) -> int:
    return sum(1 for o in pregunta.opciones if o.strip())


def _id_estable(*partes: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "prepion:" + ":".join(partes)))


def _fuente_legible(gestion: str, tipo: str, codigo: str) -> str:
    etiqueta = _ETIQUETA_TIPO.get(tipo, tipo)
    return f"Examen de ingreso FCyT · {etiqueta} · {gestion} · pregunta {codigo}"


def _cargar_base_banco(repo: BancoRepositorioSql) -> tuple[dict[str, Any], int]:
    actual = repo.obtener_actual()
    if actual is None:
        return {}, 1
    base_cruda = repo.obtener_contenido(actual.version)
    return (copy.deepcopy(base_cruda) if base_cruda else {}), actual.version + 1


def _asegurar_examen_en_banco(
    examenes: list[dict[str, Any]], archivo: str, gestion: str, tipo: str
) -> str:
    existente = next((e for e in examenes if e.get("archivo") == archivo), None)
    if existente is not None:
        return str(existente["id"])
    examen_id = _id_estable("examen", archivo)
    examenes.append({"id": examen_id, "gestion": gestion, "tipo": tipo, "archivo": archivo})
    return examen_id


def _asegurar_tema_en_banco(
    temas: list[dict[str, Any]],
    tema_por_clave: dict[tuple[str, str], str],
    materia: str,
    nombre_tema: str,
) -> str:
    clave = (materia, nombre_tema)
    tema_id = tema_por_clave.get(clave)
    if tema_id is not None:
        return tema_id
    tema_id = _id_estable("tema", materia, nombre_tema)
    tema_por_clave[clave] = tema_id
    temas.append({"id": tema_id, "materia": materia, "nombre": nombre_tema})
    return tema_id


def opciones_publicables(codigo: str, crudas: Sequence[str], respuesta: str) -> list[str]:
    """La posición define la letra: solo se pueden recortar las vacías del final."""
    opciones = [o.strip() for o in crudas]
    while opciones and not opciones[-1]:
        opciones.pop()
    if len(opciones) < 2:
        raise ReglaDeNegocioError(f"La pregunta {codigo} no tiene al menos 2 opciones de texto.")
    if not all(opciones):
        raise ReglaDeNegocioError(
            f"La pregunta {codigo} tiene una opción vacía entre otras con texto."
        )
    if ord(respuesta) - ord("A") >= len(opciones):
        raise ReglaDeNegocioError(f"La pregunta {codigo} no tiene la opción {respuesta}.")
    return opciones


def _imagen_a_publicar(
    entrada: PreguntaCuradaEntradaDto, imagenes: Path, previa: object
) -> str | None:
    if "ruta_imagen" not in entrada.model_fields_set:
        return None if previa is None else str(previa)
    if entrada.ruta_imagen is None:
        return None
    resolver_imagen(imagenes, entrada.ruta_imagen)  # rechaza nombres raros y archivos inexistentes
    return entrada.ruta_imagen


def _validar_y_construir_fila(
    entrada: PreguntaCuradaEntradaDto,
    por_codigo: dict[str, PreguntaExtraida],
    *,
    archivo: str,
    examen_id: str,
    gestion: str,
    tipo: str,
    temas: list[dict[str, Any]],
    tema_por_clave: dict[tuple[str, str], str],
    ruta_imagen: str | None,
) -> dict[str, Any]:
    pregunta = por_codigo.get(entrada.codigo)
    if pregunta is None:
        raise ReglaDeNegocioError(f"La pregunta {entrada.codigo} no existe en {archivo}.")
    respuesta = entrada.respuesta.strip().upper()
    if respuesta not in _RESPUESTAS_VALIDAS:
        raise ReglaDeNegocioError(f"Respuesta inválida '{entrada.respuesta}' en {entrada.codigo}.")
    crudas = pregunta.opciones if entrada.opciones is None else entrada.opciones
    opciones = opciones_publicables(entrada.codigo, crudas, respuesta)
    tema_id = _asegurar_tema_en_banco(temas, tema_por_clave, pregunta.materia, entrada.tema.strip())
    return {
        "id": _id_estable("pregunta", archivo, pregunta.codigo),
        "examenId": examen_id,
        "codigo": pregunta.codigo,
        "temaId": tema_id,
        "enunciado": entrada.enunciado
        or pregunta.enunciado.strip()
        or f"Pregunta {pregunta.codigo}",
        "opciones": opciones,
        "respuesta": respuesta,
        "explicacion": entrada.explicacion.strip(),
        "rutaImagen": ruta_imagen,
        "fuente": _fuente_legible(gestion, tipo, pregunta.codigo),
    }


def publicar_preguntas_al_banco(
    sesion: Session,
    carpeta: Path,
    archivo: str,
    entradas: list[PreguntaCuradaEntradaDto],
    imagenes: Path,
) -> ResultadoPublicacionExamenDto:
    """Agrega las preguntas curadas del PDF al banco publicado y sube su versión."""
    extraidas = extraer_preguntas_de_pdf(carpeta, archivo)
    por_codigo = {p.codigo: p for p in extraidas if not p.duplicada_de}
    gestion, tipo = inferir_gestion_y_tipo(archivo, "")

    repo = BancoRepositorioSql(sesion)
    contenido, version_nueva = _cargar_base_banco(repo)
    examenes: list[dict[str, Any]] = list(contenido.get("examenes", []))
    temas: list[dict[str, Any]] = list(contenido.get("temas", []))
    preguntas: list[dict[str, Any]] = list(contenido.get("preguntas", []))

    examen_id = _asegurar_examen_en_banco(examenes, archivo, gestion, tipo)
    tema_por_clave = {
        (str(t.get("materia", "")), str(t.get("nombre", ""))): str(t["id"]) for t in temas
    }
    indice_pregunta = {
        (str(p.get("examenId", "")), str(p.get("codigo", ""))): i for i, p in enumerate(preguntas)
    }

    agregadas = 0
    for entrada in entradas:
        indice = indice_pregunta.get((examen_id, entrada.codigo))
        previa = None if indice is None else preguntas[indice].get("rutaImagen")
        nueva_fila = _validar_y_construir_fila(
            entrada,
            por_codigo,
            archivo=archivo,
            examen_id=examen_id,
            gestion=gestion,
            tipo=tipo,
            temas=temas,
            tema_por_clave=tema_por_clave,
            ruta_imagen=_imagen_a_publicar(entrada, imagenes, previa),
        )
        clave_preg = (examen_id, str(nueva_fila["codigo"]))
        if clave_preg in indice_pregunta:
            preguntas[indice_pregunta[clave_preg]] = nueva_fila
        else:
            indice_pregunta[clave_preg] = len(preguntas)
            preguntas.append(nueva_fila)
            agregadas += 1

    marcar_verificadas(sesion, preguntas)  # lo que cambió pierde sus aprobaciones; lo igual, no
    nuevo_contenido: dict[str, Any] = {
        "version": version_nueva,
        "examenes": examenes,
        "temas": temas,
        "preguntas": preguntas,
    }
    repo.guardar(version_nueva, len(preguntas), nuevo_contenido)
    return ResultadoPublicacionExamenDto(
        version=version_nueva,
        agregadas=agregadas,
        total_banco=len(preguntas),
    )
