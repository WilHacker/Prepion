"""Imágenes de las preguntas: validación y guardado en disco (sin recompilar la app)."""

import hashlib
import re
from pathlib import Path

from app.shared.domain.errores import RecursoNoEncontradoError, ReglaDeNegocioError

MAX_BYTES = 2 * 1024 * 1024
NOMBRE_IMAGEN = re.compile(r"^[A-Za-z0-9_-]{1,120}\.(png|jpg|webp)$")
_CLAVE = re.compile(r"^[A-Za-z0-9-]{1,40}$")
_MIME_POR_EXTENSION = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}


def mime_de(nombre: str) -> str:
    return _MIME_POR_EXTENSION[nombre.rsplit(".", 1)[1]]


def _extension_por_firma(contenido: bytes) -> str | None:
    if contenido.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if contenido.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if contenido[:4] == b"RIFF" and contenido[8:12] == b"WEBP":
        return "webp"
    return None


def guardar_imagen(carpeta: Path, examen: str, codigo: str, contenido: bytes, tipo: str) -> str:
    """Valida tipo, firma y tamaño. El hash en el nombre evita servir una versión vieja en caché."""
    if not _CLAVE.fullmatch(codigo) or not _CLAVE.fullmatch(examen):
        raise ReglaDeNegocioError("Nombre de examen o pregunta no permitido.")
    if not contenido or len(contenido) > MAX_BYTES:
        raise ReglaDeNegocioError("La imagen debe pesar entre 1 byte y 2 MB.")
    extension = _extension_por_firma(contenido)
    if extension is None or _MIME_POR_EXTENSION[extension] != tipo.split(";")[0].strip():
        raise ReglaDeNegocioError("Solo se aceptan imágenes PNG, JPEG o WebP.")
    nombre = f"{examen}_{codigo}_{hashlib.sha256(contenido).hexdigest()[:8]}.{extension}"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / nombre).write_bytes(contenido)
    return nombre


def resolver_imagen(carpeta: Path, nombre: str) -> Path:
    if not NOMBRE_IMAGEN.fullmatch(nombre):
        raise ReglaDeNegocioError(f"Nombre de imagen no permitido: {nombre}")
    ruta = carpeta / nombre
    if not ruta.is_file():
        raise RecursoNoEncontradoError(f"No existe la imagen {nombre}.")
    return ruta
