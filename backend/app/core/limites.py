"""Límite de peticiones por IP (slowapi) contra abuso de login, registro y recolección."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

LIMITE_LOGIN = "10/minute"
LIMITE_REGISTRO = "5/minute"
LIMITE_SINCRONIZACION = "30/minute"
LIMITE_RECOLECCION = "5/minute"
LIMITE_DEMO = "30/minute"

# ponytail: contadores en memoria de un solo proceso; con varios workers pasar a Redis.
limiter = Limiter(key_func=get_remote_address)


def registrar_limite_de_peticiones(app: FastAPI) -> None:
    app.state.limiter = limiter

    @app.exception_handler(RateLimitExceeded)
    async def manejar_limite(request: Request, error: RateLimitExceeded) -> JSONResponse:
        espera = error.limit.limit.get_expiry() if error.limit else 60
        return JSONResponse(
            status_code=429,
            media_type="application/problem+json",
            headers={"Retry-After": str(espera)},
            content={
                "type": "about:blank",
                "title": "Demasiadas peticiones",
                "status": 429,
                "detail": "Superaste el límite de peticiones. Espera un momento y reintenta.",
                "instance": request.url.path,
                "codigo": "LimiteDePeticiones",
            },
        )
