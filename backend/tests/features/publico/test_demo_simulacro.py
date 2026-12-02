import random
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.core.database import get_session
from app.features.examenes.infrastructure.persistence.tablas import ExamenTabla
from app.features.preguntas.infrastructure.persistence.banco_repositorio import BancoRepositorioSql
from app.features.preguntas.infrastructure.persistence.tablas import (
    BancoVersionTabla,
    PreguntaTabla,
    TemaTabla,
)
from app.features.publico.application.demo_simulacro import armar_demo
from app.main import create_app

MATERIAS = ["Aritmética", "Física", "Química", "Biología", "Geometría"]
EXAMEN = str(uuid.UUID(int=1))


def _tema(i: int) -> str:
    return str(uuid.UUID(int=10 + i))


def _pregunta(n: int, materia: int, **extra: object) -> dict[str, object]:
    return {
        "id": str(uuid.UUID(int=1000 + n)),
        "examenId": EXAMEN,
        "codigo": f"Q{n}",
        "temaId": _tema(materia),
        "enunciado": f"Enunciado {n}",
        "opciones": ["a", "b", "c"],
        "respuesta": "B",
        "explicacion": "Porque sí",
        "rutaImagen": None,
        "fuente": "F",
        **extra,
    }


def _contenido(preguntas: list[dict[str, object]]) -> dict[str, object]:
    return {
        "version": 1,
        "examenes": [{"id": EXAMEN, "gestion": "2026-1", "tipo": "1op", "archivo": "x.pdf"}],
        "temas": [
            {"id": _tema(i), "materia": m, "nombre": f"T{i}"} for i, m in enumerate(MATERIAS)
        ],
        "preguntas": preguntas,
    }


def _materias(demo: list[dict[str, object]]) -> list[object]:
    return [p["materia"] for p in demo]


def test_elige_una_pregunta_por_materia():
    preguntas = [_pregunta(n, n % 5) for n in range(30)]

    demo = armar_demo(_contenido(preguntas), random.Random(1))

    assert len(demo) == 5
    assert sorted(_materias(demo)) == sorted(MATERIAS)


def test_si_faltan_materias_completa_con_otras_preguntas():
    preguntas = [_pregunta(n, n % 2) for n in range(10)]  # solo dos materias

    demo = armar_demo(_contenido(preguntas), random.Random(1))

    assert len(demo) == 5
    assert len({p["id"] for p in demo}) == 5  # sin repetidas


def test_deja_afuera_las_preguntas_cuya_figura_solo_existe_en_el_apk():
    preguntas = [
        _pregunta(0, 0, rutaImagen="assets/imagenes/a.png"),
        _pregunta(1, 0, rutaImagen="2026-1-1op_A1_ab12cd34.png"),
        _pregunta(2, 1),
    ]

    demo = armar_demo(_contenido(preguntas), random.Random(1))

    assert {p["codigo"] for p in demo} == {"Q1", "Q2"}


def test_ignora_preguntas_sin_clave_o_con_pocas_opciones():
    preguntas = [
        _pregunta(0, 0, respuesta=None),
        _pregunta(1, 0, respuesta="Z"),
        _pregunta(2, 0, opciones=["solo una"]),
        _pregunta(3, 1),
    ]

    assert [p["codigo"] for p in armar_demo(_contenido(preguntas), random.Random(1))] == ["Q3"]


def test_con_menos_de_cinco_entrega_las_que_hay_y_con_un_tema_desconocido_usa_general():
    huerfana = _pregunta(0, 0, temaId=str(uuid.UUID(int=999)))

    demo = armar_demo(_contenido([huerfana]), random.Random(1))

    assert len(demo) == 1
    assert demo[0]["materia"] == "General"
    assert armar_demo(_contenido([]), random.Random(1)) == []


def test_el_azar_cambia_la_seleccion_y_la_semilla_la_fija():
    preguntas = [_pregunta(n, n % 5) for n in range(50)]
    contenido = _contenido(preguntas)

    uno = [p["id"] for p in armar_demo(contenido, random.Random(1))]

    assert uno == [p["id"] for p in armar_demo(contenido, random.Random(1))]
    assert any(
        uno != [p["id"] for p in armar_demo(contenido, random.Random(semilla))]
        for semilla in range(2, 10)
    )


@pytest.fixture
def motor() -> Iterator[Engine]:
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(
        motor,
        tables=[t.__table__ for t in (ExamenTabla, TemaTabla, PreguntaTabla, BancoVersionTabla)],  # type: ignore[attr-defined]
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


def test_sin_banco_publicado_responde_404(cliente: TestClient):
    assert cliente.get("/api/publico/demo-simulacro").status_code == 404


def test_entrega_cinco_preguntas_con_clave_y_explicacion_sin_sesion(
    cliente: TestClient, motor: Engine
):
    with Session(motor) as s:
        BancoRepositorioSql(s).guardar(1, 30, _contenido([_pregunta(n, n % 5) for n in range(30)]))  # type: ignore[arg-type]

    r = cliente.get("/api/publico/demo-simulacro")

    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["puntosPorPregunta"] == 20
    assert len(cuerpo["preguntas"]) == 5
    primera = cuerpo["preguntas"][0]
    assert {"id", "codigo", "materia", "enunciado", "opciones", "respuesta", "explicacion"} <= set(
        primera
    )
    assert "usuarioId" not in primera
