from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.core.database import get_session
from app.features.preguntas.infrastructure.persistence.tablas import BancoVersionTabla
from app.main import create_app


@pytest.fixture
def motor() -> Iterator[Engine]:
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(motor, tables=[BancoVersionTabla.__table__])  # type: ignore[attr-defined]
    yield motor
    motor.dispose()


@pytest.fixture
def cliente(motor: Engine) -> Iterator[TestClient]:
    app = create_app()

    def sesion() -> Iterator[Session]:
        with Session(motor) as s:
            yield s

    app.dependency_overrides[get_session] = sesion
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_sin_banco_publicado_el_resumen_queda_en_cero(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/publico/resumen")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "preguntasPublicadas": 0,
        "bancoVersion": None,
        "ultimaActualizacion": None,
    }


def test_el_resumen_muestra_la_ultima_version_sin_pedir_sesion(
    cliente: TestClient, motor: Engine
) -> None:
    with Session(motor) as sesion:
        sesion.add(BancoVersionTabla(version=1, cantidad=24, contenido={}))
        sesion.add(BancoVersionTabla(version=2, cantidad=30, contenido={}))
        sesion.commit()

    cuerpo = cliente.get("/api/publico/resumen").json()

    assert (cuerpo["preguntasPublicadas"], cuerpo["bancoVersion"]) == (30, 2)
    assert cuerpo["ultimaActualizacion"]
