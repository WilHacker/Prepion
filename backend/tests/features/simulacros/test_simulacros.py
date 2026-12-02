import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine, select
from sqlmodel.pool import StaticPool

from app.core.database import get_session
from app.features.auth.infrastructure.persistence.tablas import UsuarioTabla
from app.features.simulacros.domain.calificacion import calificar
from app.features.simulacros.infrastructure.persistence.tablas import SimulacroTabla
from app.main import create_app


@pytest.fixture
def motor() -> Iterator[Engine]:
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(
        motor,
        tables=[UsuarioTabla.__table__, SimulacroTabla.__table__],  # type: ignore[attr-defined]
    )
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


def _yo() -> dict[str, str]:
    return {"X-Usuario-Id": str(uuid.uuid4())}


def _simulacro(
    correctas: int = 12,
    total: int = 20,
    *,
    id_: uuid.UUID | None = None,
    **extra: object,
) -> dict[str, object]:
    return {
        "idSimulacro": str(id_ or uuid.uuid4()),
        "modo": "completo",
        "totalPreguntas": total,
        "correctas": correctas,
        "tiempoMs": 3_600_000,
        "limiteMs": 5_400_000,
        "entregaAutomatica": False,
        "finalizadoEn": "2026-12-01T15:00:00Z",
        "porMateria": [{"materia": "Física", "correctas": correctas, "total": total}],
        **extra,
    }


@pytest.mark.parametrize(
    ("correctas", "total", "puntaje", "aprobado"),
    [(51, 100, 51, True), (50, 100, 50, False), (12, 20, 60, True), (10, 20, 50, False)]
    + [(5, 10, 50, False), (0, 10, 0, False), (20, 20, 100, True), (1, 3, 33, False)],
)
def test_calcula_la_nota_sobre_100_y_el_aprobado(
    correctas: int, total: int, puntaje: int, aprobado: bool
):
    assert calificar(correctas, total) == (puntaje, aprobado)


def test_guarda_el_simulacro_y_calcula_la_nota_en_el_servidor(cliente: TestClient, motor: Engine):
    cuerpo = _simulacro(12, 20, puntaje=100, aprobado=False)  # lo que mande el celular se ignora

    r = cliente.post("/api/simulacros", json=cuerpo, headers=_yo())

    assert r.status_code == 201
    assert r.json()["puntaje"] == 60
    assert r.json()["aprobado"] is True
    assert r.json()["porMateria"] == [{"materia": "Física", "correctas": 12, "total": 20}]
    with Session(motor) as s:
        assert len(s.exec(select(SimulacroTabla)).all()) == 1


def test_reenviar_el_mismo_simulacro_no_lo_duplica(cliente: TestClient, motor: Engine):
    cabecera = _yo()
    cuerpo = _simulacro()

    primero = cliente.post("/api/simulacros", json=cuerpo, headers=cabecera)
    segundo = cliente.post("/api/simulacros", json=cuerpo, headers=cabecera)

    assert (primero.status_code, segundo.status_code) == (201, 200)
    assert primero.json() == segundo.json()
    with Session(motor) as s:
        assert len(s.exec(select(SimulacroTabla)).all()) == 1


def test_un_identificador_ajeno_se_rechaza_con_409(cliente: TestClient):
    cuerpo = _simulacro()
    cliente.post("/api/simulacros", json=cuerpo, headers=_yo())

    assert cliente.post("/api/simulacros", json=cuerpo, headers=_yo()).status_code == 409


@pytest.mark.parametrize(
    "cambios",
    [
        {"correctas": 21},  # más correctas que preguntas
        {"tiempoMs": 5_400_001},  # pasa del límite
        {"modo": "eterno"},
        {"totalPreguntas": 0},
        {"totalPreguntas": 101},
        {"correctas": -1},
        {"porMateria": []},  # no suma el total
        {"porMateria": [{"materia": "Física", "correctas": 5, "total": 20}]},  # no suma correctas
        {"porMateria": [{"materia": "Física", "correctas": 21, "total": 20}]},
        {"porMateria": [{"materia": "", "correctas": 12, "total": 20}]},
        {"idSimulacro": "no-es-uuid"},
        {"finalizadoEn": "ayer"},
    ],
)
def test_rechaza_simulacros_incoherentes(cliente: TestClient, cambios: dict[str, object]):
    r = cliente.post("/api/simulacros", json={**_simulacro(), **cambios}, headers=_yo())

    assert r.status_code == 422


def test_sin_identidad_no_se_guarda_ni_se_lista(cliente: TestClient):
    assert cliente.post("/api/simulacros", json=_simulacro()).status_code == 401
    assert cliente.get("/api/simulacros/mios").status_code == 401


def test_cada_quien_ve_solo_sus_simulacros_del_mas_nuevo_al_mas_viejo(cliente: TestClient):
    yo, otro = _yo(), _yo()
    cliente.post(
        "/api/simulacros", json=_simulacro(10, finalizadoEn="2026-11-28T10:00:00Z"), headers=yo
    )
    cliente.post(
        "/api/simulacros", json=_simulacro(18, finalizadoEn="2026-11-30T10:00:00Z"), headers=yo
    )
    cliente.post("/api/simulacros", json=_simulacro(5), headers=otro)

    propios = cliente.get("/api/simulacros/mios", headers=yo).json()

    assert [s["correctas"] for s in propios] == [18, 10]
    assert len(cliente.get("/api/simulacros/mios?limite=1", headers=yo).json()) == 1
    assert cliente.get("/api/simulacros/mios?limite=0", headers=yo).status_code == 422
