"""Calificación del simulacro FCyT: nota sobre 100 y aprobado desde 51."""

NOTA_MAXIMA = 100
NOTA_MINIMA_APROBACION = 51


def calificar(correctas: int, total: int) -> tuple[int, bool]:
    """Devuelve (puntaje sobre 100, aprobado). Las blancas y las erradas cuentan igual: 0."""
    puntaje = round(NOTA_MAXIMA * correctas / total)
    return puntaje, puntaje >= NOTA_MINIMA_APROBACION
