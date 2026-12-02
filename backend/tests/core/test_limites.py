import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.core.config import settings
from app.core.database import get_session
from app.core.limites import limiter
from app.features.auth.infrastructure.persistence.tablas import UsuarioTabla
from app.features.examenes.domain.examen_publicado import ExamenPublicado
from app.features.examenes.infrastructure.http.router import obtener_carpeta, obtener_portal
from app.features.preguntas.infrastructure.persistence.tablas import (
    BancoVersionTabla,
    PreguntaTabla,
    TemaTabla,
)
from app.features.sincronizacion.infrastructure.persistence.tablas import RespuestaTabla
from app.main import create_app


class _Portal:
    def descargar_catalogo(self) -> list[ExamenPublicado]:
        return []

    def descargar_pdf(self, examen: ExamenPublicado) -> bytes:  # pragma: no cover
        raise AssertionError


@pytest.fixture
def cliente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(settings, "jwt_secreto", "s" * 40)
    monkeypatch.setattr(settings, "recoleccion_token", "token-de-prueba")
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(
        motor,
        tables=[
            t.__table__  # type: ignore[attr-defined]
            for t in (UsuarioTabla, RespuestaTabla, TemaTabla, PreguntaTabla, BancoVersionTabla)
        ],
    )
    app = create_app()

    def sesion() -> Iterator[Session]:
        with Session(motor) as s:
            yield s

    app.dependency_overrides[get_session] = sesion
    app.dependency_overrides[obtener_carpeta] = lambda: tmp_path
    app.dependency_overrides[obtener_portal] = lambda: _Portal()
    limiter.enabled = True
    limiter.reset()
    yield TestClient(app)
    app.dependency_overrides.clear()
    motor.dispose()


def _estados(cliente: TestClient, cuantas: int, enviar) -> list[int]:
    return [enviar(cliente, i).status_code for i in range(cuantas)]


def _login(cliente: TestClient, _: int):
    return cliente.post("/api/auth/login", json={"correo": "a@b.co", "contrasena": "incorrecta1"})


def _registro(cliente: TestClient, i: int):
    return cliente.post(
        "/api/auth/registro", json={"correo": f"p{i}@correo.com", "contrasena": "clave-segura-123"}
    )


def _lote(cliente: TestClient, _: int):
    cuerpo = {
        "respuestas": [
            {
                "idEvento": str(uuid.uuid4()),
                "preguntaId": str(uuid.uuid4()),
                "opcionElegida": "A",
                "esCorrecta": True,
                "tiempoMs": 3000,
                "respondidaEn": "2026-11-30T12:00:00Z",
            }
        ]
    }
    return cliente.post(
        "/api/sincronizacion/lote", json=cuerpo, headers={"X-Usuario-Id": str(uuid.uuid4())}
    )


def _recolectar(cliente: TestClient, _: int):
    return cliente.post(
        "/api/examenes/recolectar", headers={"X-Recoleccion-Token": "token-de-prueba"}
    )


@pytest.mark.parametrize(
    ("enviar", "permitidas", "normal"),
    [
        (_login, 10, 401),
        (_registro, 5, 201),
        (_lote, 30, 200),
        (_recolectar, 5, 200),
    ],
)
def test_pasado_el_limite_responde_429(cliente: TestClient, enviar, permitidas: int, normal: int):
    estados = _estados(cliente, permitidas + 1, enviar)

    assert estados[:permitidas] == [normal] * permitidas
    assert estados[permitidas] == 429


def test_el_429_es_problem_json_con_retry_after(cliente: TestClient):
    respuesta = _estados(cliente, 11, _login) and _login(cliente, 0)

    assert respuesta.status_code == 429
    assert respuesta.headers["content-type"] == "application/problem+json"
    assert int(respuesta.headers["retry-after"]) > 0
    cuerpo = respuesta.json()
    assert cuerpo["status"] == 429
    assert cuerpo["title"] == "Demasiadas peticiones"
    assert cuerpo["instance"] == "/api/auth/login"
    assert cuerpo["codigo"] == "LimiteDePeticiones"


def test_cada_ruta_tiene_su_propio_contador(cliente: TestClient):
    _estados(cliente, 11, _login)

    assert _registro(cliente, 0).status_code == 201
