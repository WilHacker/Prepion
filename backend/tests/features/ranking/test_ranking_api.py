import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.core.config import settings
from app.core.database import get_session
from app.features.auth.infrastructure.persistence.tablas import UsuarioTabla
from app.features.examenes.infrastructure.persistence.tablas import ExamenTabla
from app.features.preguntas.infrastructure.persistence.tablas import PreguntaTabla, TemaTabla
from app.features.sincronizacion.infrastructure.persistence.tablas import RespuestaTabla
from app.main import create_app

CORREO = "secreto@correo.com"


@pytest.fixture
def motor() -> Iterator[Engine]:
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(
        motor,
        tables=[
            t.__table__  # type: ignore[attr-defined]
            for t in (UsuarioTabla, RespuestaTabla, ExamenTabla, TemaTabla, PreguntaTabla)
        ],
    )
    yield motor
    motor.dispose()


@pytest.fixture
def cliente(motor: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(settings, "jwt_secreto", "s" * 40)
    app = create_app()

    def sesion() -> Iterator[Session]:
        with Session(motor) as s:
            yield s

    app.dependency_overrides[get_session] = sesion
    yield TestClient(app)
    app.dependency_overrides.clear()


def _preguntas(motor: Engine) -> dict[str, uuid.UUID]:
    """Dos preguntas de materias distintas."""
    with Session(motor) as s:
        examen = ExamenTabla(gestion="2026-1", tipo="1op", archivo="x.pdf", url="http://x/x.pdf")
        fisica = TemaTabla(materia="Física", nombre="Cinemática")
        quimica = TemaTabla(materia="Química", nombre="Átomos")
        s.add_all([examen, fisica, quimica])
        s.flush()
        p_fis = PreguntaTabla(examen_id=examen.id, codigo="F1", tema_id=fisica.id, enunciado="a")
        p_qui = PreguntaTabla(examen_id=examen.id, codigo="Q1", tema_id=quimica.id, enunciado="b")
        s.add_all([p_fis, p_qui])
        s.commit()
        return {"Física": p_fis.id, "Química": p_qui.id}


def _responder(
    motor: Engine,
    usuario: uuid.UUID,
    pregunta: uuid.UUID,
    *,
    ok: bool = True,
    ms: int = 3000,
    dias_atras: int = 0,
) -> None:
    with Session(motor) as s:
        if s.get(UsuarioTabla, usuario) is None:
            s.add(UsuarioTabla(id=usuario, es_anonimo=True))
            s.flush()
        s.add(
            RespuestaTabla(
                id_evento=uuid.uuid4(),
                usuario_id=usuario,
                pregunta_id=pregunta,
                es_correcta=ok,
                tiempo_ms=ms,
                respondida_en=datetime.now(UTC) - timedelta(days=dias_atras),
            )
        )
        s.commit()


def test_el_ranking_junta_anonimos_y_registrados_sin_exponer_correo_ni_uuid(
    cliente: TestClient, motor: Engine
):
    p = _preguntas(motor)
    anonimo = uuid.uuid4()
    registro = cliente.post(
        "/api/auth/registro", json={"correo": CORREO, "contrasena": "clave-segura-123"}
    ).json()
    registrado = uuid.UUID(registro["cuenta"]["id"])
    for _ in range(2):
        _responder(motor, anonimo, p["Física"])
    _responder(motor, registrado, p["Física"])

    respuesta = cliente.get("/api/ranking")

    assert respuesta.status_code == 200
    filas = respuesta.json()["top"]
    assert [f["posicion"] for f in filas] == [1, 2]
    assert all(f["alias"].startswith("Postulante #") for f in filas)
    for secreto in (CORREO, "@", str(anonimo), str(registrado)):
        assert secreto not in respuesta.text


def test_incluye_la_posicion_propia_aunque_este_fuera_del_top(cliente: TestClient, motor: Engine):
    p = _preguntas(motor)
    yo = uuid.uuid4()
    for _ in range(3):
        _responder(motor, uuid.uuid4(), p["Física"])  # tres personas con más puntaje
    _responder(motor, yo, p["Química"], ok=False)

    cuerpo = cliente.get("/api/ranking?limite=1", headers={"X-Usuario-Id": str(yo)}).json()

    assert len(cuerpo["top"]) == 1
    assert cuerpo["top"][0]["esYo"] is False
    assert cuerpo["miPosicion"]["posicion"] == 4
    assert cuerpo["miPosicion"]["esYo"] is True
    assert cuerpo["miPosicion"]["precisionPorcentaje"] == 0
    assert cuerpo["totalParticipantes"] == 4


def test_sin_identificarse_no_hay_posicion_propia(cliente: TestClient, motor: Engine):
    _responder(motor, uuid.uuid4(), _preguntas(motor)["Física"])

    assert cliente.get("/api/ranking").json()["miPosicion"] is None


def test_con_el_token_de_una_cuenta_tambien_se_encuentra_su_posicion(
    cliente: TestClient, motor: Engine
):
    p = _preguntas(motor)
    sesion = cliente.post(
        "/api/auth/registro", json={"correo": CORREO, "contrasena": "clave-segura-123"}
    ).json()
    _responder(motor, uuid.UUID(sesion["cuenta"]["id"]), p["Física"])

    cuerpo = cliente.get(
        "/api/ranking", headers={"Authorization": f"Bearer {sesion['token']}"}
    ).json()

    assert cuerpo["miPosicion"]["posicion"] == 1


def test_el_periodo_semanal_ignora_lo_de_hace_mas_de_siete_dias(cliente: TestClient, motor: Engine):
    p = _preguntas(motor)
    viejo, reciente = uuid.uuid4(), uuid.uuid4()
    _responder(motor, viejo, p["Física"], dias_atras=10)
    _responder(motor, reciente, p["Física"])

    semanal = cliente.get("/api/ranking?periodo=semanal").json()
    general = cliente.get("/api/ranking?periodo=general").json()

    assert semanal["totalParticipantes"] == 1
    assert general["totalParticipantes"] == 2


def test_filtra_por_materia(cliente: TestClient, motor: Engine):
    p = _preguntas(motor)
    _responder(motor, uuid.uuid4(), p["Física"])
    _responder(motor, uuid.uuid4(), p["Química"])
    _responder(motor, uuid.uuid4(), p["Química"])

    cuerpo = cliente.get("/api/ranking?materia=Química").json()

    assert cuerpo["materia"] == "Química"
    assert cuerpo["totalParticipantes"] == 2


def test_las_respuestas_veloces_no_inflan_el_ranking(cliente: TestClient, motor: Engine):
    p = _preguntas(motor)
    tramposo, honesto = uuid.uuid4(), uuid.uuid4()
    for _ in range(40):
        _responder(motor, tramposo, p["Física"], ms=150)
    _responder(motor, honesto, p["Física"])

    filas = cliente.get("/api/ranking").json()["top"]

    assert len(filas) == 1


@pytest.mark.parametrize("consulta", ["periodo=mensual", "limite=0", "limite=21"])
def test_rechaza_parametros_invalidos(cliente: TestClient, consulta: str):
    assert cliente.get(f"/api/ranking?{consulta}").status_code == 422


def test_un_anonimo_puede_poner_y_quitar_su_alias(cliente: TestClient, motor: Engine):
    p = _preguntas(motor)
    yo = uuid.uuid4()
    cabecera = {"X-Usuario-Id": str(yo)}
    _responder(motor, yo, p["Física"])

    puesto = cliente.patch(
        "/api/cuentas/alias", json={"alias": "  Willi  Fuerte "}, headers=cabecera
    )

    assert puesto.status_code == 200
    assert puesto.json() == {"alias": "Willi Fuerte", "etiquetaPublica": "Willi Fuerte"}
    assert cliente.get("/api/cuentas/alias", headers=cabecera).json()["alias"] == "Willi Fuerte"
    assert cliente.get("/api/ranking", headers=cabecera).json()["top"][0]["alias"] == "Willi Fuerte"

    quitado = cliente.patch("/api/cuentas/alias", json={"alias": ""}, headers=cabecera).json()
    assert quitado["alias"] is None
    assert quitado["etiquetaPublica"].startswith("Postulante #")


def test_el_primer_alias_de_un_anonimo_nuevo_lo_registra(cliente: TestClient, motor: Engine):
    nuevo = uuid.uuid4()

    r = cliente.patch(
        "/api/cuentas/alias", json={"alias": "Recién llegado"}, headers={"X-Usuario-Id": str(nuevo)}
    )

    assert r.status_code == 200
    with Session(motor) as s:
        assert s.get(UsuarioTabla, nuevo).alias == "Recién llegado"  # type: ignore[union-attr]


def test_una_cuenta_registrada_cambia_su_alias_con_su_token(cliente: TestClient):
    sesion = cliente.post(
        "/api/auth/registro", json={"correo": CORREO, "contrasena": "clave-segura-123"}
    ).json()
    cabecera = {"Authorization": f"Bearer {sesion['token']}"}

    r = cliente.patch("/api/cuentas/alias", json={"alias": "Con cuenta"}, headers=cabecera)

    assert r.json()["alias"] == "Con cuenta"
    assert CORREO not in r.text


@pytest.mark.parametrize("alias", ["ab", "x" * 25, "<b>hola</b>", "Postulante #1234"])
def test_rechaza_alias_invalidos(cliente: TestClient, alias: str):
    r = cliente.patch(
        "/api/cuentas/alias", json={"alias": alias}, headers={"X-Usuario-Id": str(uuid.uuid4())}
    )

    assert r.status_code in (422,)


def test_sin_identidad_no_se_puede_editar_el_alias(cliente: TestClient):
    assert cliente.patch("/api/cuentas/alias", json={"alias": "Hola"}).status_code == 401
    assert cliente.get("/api/cuentas/alias").status_code == 401


def test_un_token_invalido_se_rechaza(cliente: TestClient):
    r = cliente.get("/api/ranking", headers={"Authorization": "Bearer falso"})

    assert r.status_code == 401


def test_el_uuid_de_una_cuenta_registrada_no_sirve_para_cambiar_su_alias(cliente: TestClient):
    sesion = cliente.post(
        "/api/auth/registro", json={"correo": CORREO, "contrasena": "clave-segura-123"}
    ).json()
    uuid_de_la_cuenta = sesion["cuenta"]["id"]

    for metodo, datos in (("PATCH", {"alias": "Intruso"}), ("GET", None)):
        r = cliente.request(
            metodo, "/api/cuentas/alias", json=datos, headers={"X-Usuario-Id": uuid_de_la_cuenta}
        )
        assert r.status_code == 401

    propio = {"Authorization": f"Bearer {sesion['token']}"}
    assert cliente.get("/api/cuentas/alias", headers=propio).json()["alias"] is None
