"""Cuándo una pregunta cuenta como verificada: dos revisores distintos aprobaron este contenido."""

import hashlib
import json
from collections.abc import Mapping
from typing import Any

APROBACIONES_NECESARIAS = 2


def huella_de(pregunta: Mapping[str, Any]) -> str:
    """Identifica el contenido revisado: si se edita la pregunta, la huella cambia."""
    contenido = {
        campo: pregunta.get(campo)
        for campo in ("enunciado", "opciones", "respuesta", "explicacion", "rutaImagen")
    }
    texto = json.dumps(contenido, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode()).hexdigest()
