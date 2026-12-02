import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.errors import registrar_manejadores_de_errores
from app.core.limites import registrar_limite_de_peticiones
from app.core.programador import crear_lifespan
from app.features.administracion.infrastructure.http.router import router as administracion_router
from app.features.configuracion.infrastructure.http.router import (
    router as configuracion_router,
)
from app.features.conocimiento.infrastructure.http.router import router as conocimiento_router
from app.features.cuentas.infrastructure.http.router import router as cuentas_router
from app.features.examenes.infrastructure.http.router import router as examenes_router
from app.features.health.infrastructure.http.router import router as health_router
from app.features.preguntas.infrastructure.http.router import router as preguntas_router
from app.features.preguntas.infrastructure.http.temas_router import router as temas_router
from app.features.publico.infrastructure.http.router import router as publico_router
from app.features.ranking.infrastructure.http.router import router as ranking_router
from app.features.reportes.infrastructure.http.router import router as reportes_router
from app.features.revisiones.infrastructure.http.router import router as revisiones_router
from app.features.simulacros.infrastructure.http.router import router as simulacros_router
from app.features.sincronizacion.infrastructure.http.router import (
    router as sincronizacion_router,
)


def create_app(*, programador_activo: bool | None = None) -> FastAPI:
    en_pruebas = "PYTEST_CURRENT_TEST" in os.environ
    usar_programador = (
        settings.programador_activo and not en_pruebas
        if programador_activo is None
        else programador_activo
    )
    app = FastAPI(
        title="Prepion API",
        version="0.1.0",
        lifespan=crear_lifespan(activo=usar_programador),
    )
    registrar_manejadores_de_errores(app)
    registrar_limite_de_peticiones(app)
    # Sin cookies: la sesión viaja en la cabecera Authorization.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origenes_cors(),
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.include_router(health_router, prefix="/api")
    app.include_router(publico_router, prefix="/api")
    app.include_router(configuracion_router, prefix="/api")
    app.include_router(temas_router, prefix="/api")
    app.include_router(preguntas_router, prefix="/api")
    app.include_router(examenes_router, prefix="/api")
    app.include_router(reportes_router, prefix="/api")
    app.include_router(sincronizacion_router, prefix="/api")
    app.include_router(conocimiento_router, prefix="/api")
    app.include_router(cuentas_router, prefix="/api")
    app.include_router(ranking_router, prefix="/api")
    app.include_router(simulacros_router, prefix="/api")
    app.include_router(administracion_router, prefix="/api")
    app.include_router(revisiones_router, prefix="/api")
    return app


app = create_app()
