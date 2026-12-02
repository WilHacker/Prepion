"""Mini-simulacro gratuito para la web: una pregunta real por materia, sin cuenta."""

import random
from typing import Any

CANTIDAD_DEMO = 5
_LETRAS = "ABCDE"


def _materia_de(pregunta: dict[str, Any], materias: dict[str, str]) -> str:
    return materias.get(str(pregunta.get("temaId")), "General")


def _sirve_en_la_web(pregunta: dict[str, Any]) -> bool:
    """Las figuras empaquetadas en el APK (`assets/...`) no existen en el servidor."""
    imagen = pregunta.get("rutaImagen")
    return (
        pregunta.get("respuesta") in tuple(_LETRAS)
        and len(pregunta.get("opciones") or []) >= 2
        and (not imagen or not str(imagen).startswith("assets/"))
    )


def armar_demo(
    contenido: dict[str, Any], azar: random.Random, cantidad: int = CANTIDAD_DEMO
) -> list[dict[str, Any]]:
    """Una por materia (en orden aleatorio) y, si faltan materias, completa con el resto."""
    materias = {str(t["id"]): str(t.get("materia", "General")) for t in contenido.get("temas", [])}
    candidatas = [p for p in contenido.get("preguntas", []) if _sirve_en_la_web(p)]
    azar.shuffle(candidatas)
    elegidas: list[dict[str, Any]] = []
    vistas: set[str] = set()
    for pregunta in candidatas:
        materia = _materia_de(pregunta, materias)
        if materia not in vistas and len(elegidas) < cantidad:
            vistas.add(materia)
            elegidas.append(pregunta)
    restantes = [p for p in candidatas if p not in elegidas]
    elegidas += restantes[: cantidad - len(elegidas)]
    azar.shuffle(elegidas)
    return [{**p, "materia": _materia_de(p, materias)} for p in elegidas]
