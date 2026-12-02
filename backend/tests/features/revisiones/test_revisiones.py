import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.core.config import settings
from app.core.database import get_session
from app.features.auth.infrastructure.persistence.tablas import UsuarioTabla
from app.features.cuentas.infrastructure.cli import main as cli
from app.features.examenes.infrastructure.persistence.tablas import ExamenTabla
from app.features.preguntas.infrastructure.persistence.banco_repositorio import BancoRepositorioSql
from app.features.preguntas.infrastructure.persistence.tablas import (
    BancoVersionTabla,
    PreguntaTabla,
    TemaTabla,
)
from app.features.reportes.infrastructure.persistence.tablas import ReporteTabla
from app.features.revisiones.application.verificacion import marcar_verificadas
from app.features.revisiones.infrastructure.persistence.tablas import RevisionPreguntaTabla
from app.main import create_app

CLAVE = "clave-segura-123"
P1 = str(uuid.UUID(int=101))
P2 = str(uuid.UUID(int=102))


def _pregunta(id_: str, codigo: str) -> dict[str, object]:
    return {
        "id": id_,
        "examenId": str(uuid.UUID(int=1)),
        "codigo": codigo,
        "temaId": str(uuid.UUID(int=2)),
        "enunciado": f"Enunciado {codigo}",
        "opciones": ["uno", "dos", "tres"],
        "respuesta": "A",
        "explicacion": "Porque sí",
        "rutaImagen": None,
        "fuente": "Fuente",
    }


@pytest.fixture
def motor() -> Iterator[Engine]:
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(
        motor,
        tables=[
            t.__table__  # type: ignore[attr-defined]
            for t in (
                UsuarioTabla,
                ExamenTabla,
                TemaTabla,
                PreguntaTabla,
                BancoVersionTabla,
                ReporteTabla,
                RevisionPreguntaTabla,
            )
        ],
    )
    contenido = {
        "version": 1,
        "examenes": [
            {"id": str(uuid.UUID(int=1)), "gestion": "2026-1", "tipo": "1op", "archivo": "x.pdf"}
        ],
        "temas": [{"id": str(uuid.UUID(int=2)), "materia": "Física", "nombre": "Cinemática"}],
        "preguntas": [_pregunta(P1, "A1"), _pregunta(P2, "A2")],
    }
    with Session(motor) as s:
        BancoRepositorioSql(s).guardar(1, 2, contenido)
    yield motor
    motor.dispose()


@pytest.fixture
def cliente(motor: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(settings, "jwt_secreto", "s" * 40)
    monkeypatch.setattr(settings, "admin_correo", "admin@prepion.bo")
    monkeypatch.setattr(settings, "admin_contrasena", CLAVE)
    cli(["crear-admin"], motor=motor)
    app = create_app()

    def sesion() -> Iterator[Session]:
        with Session(motor) as s:
            yield s

    app.dependency_overrides[get_session] = sesion
    yield TestClient(app)
    app.dependency_overrides.clear()


def _cabecera(cliente: TestClient, correo: str) -> dict[str, str]:
    r = cliente.post("/api/auth/login", json={"correo": correo, "contrasena": CLAVE})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _revisor(cliente: TestClient, motor: Engine, correo: str) -> dict[str, str]:
    cliente.post("/api/auth/registro", json={"correo": correo, "contrasena": CLAVE})
    assert cli(["asignar-rol", correo, "revisor"], motor=motor) == 0
    return _cabecera(cliente, correo)


def _reportar(cliente: TestClient, pregunta: str = P1, usuario: uuid.UUID | None = None) -> str:
    r = cliente.post(
        "/api/reportes",
        json={
            "preguntaId": pregunta,
            "motivo": "respuesta_incorrecta",
            "comentario": "Creo que es B",
        },
        headers={"X-Usuario-Id": str(usuario or uuid.uuid4())},
    )
    assert r.status_code == 201
    return str(r.json()["id"])


def _banco(motor: Engine, version: int) -> dict[str, dict[str, object]]:
    with Session(motor) as s:
        contenido = BancoRepositorioSql(s).obtener_contenido(version)
    assert contenido is not None
    return {p["id"]: p for p in contenido["preguntas"]}


RUTAS = [
    ("GET", "/api/admin/reportes"),
    ("PATCH", f"/api/admin/reportes/{uuid.uuid4()}"),
    ("GET", f"/api/admin/preguntas/{P1}"),
    ("PATCH", f"/api/admin/preguntas/{P1}"),
    ("POST", f"/api/admin/preguntas/{P1}/aprobar-revision"),
    ("GET", "/api/admin/revisiones/pendientes"),
]


@pytest.mark.parametrize(("metodo", "ruta"), RUTAS)
def test_solo_revisores_y_admins_entran(cliente: TestClient, metodo: str, ruta: str):
    assert cliente.request(metodo, ruta).status_code == 401
    cliente.post("/api/auth/registro", json={"correo": "ana@correo.com", "contrasena": CLAVE})
    normal = _cabecera(cliente, "ana@correo.com")

    assert cliente.request(metodo, ruta, headers=normal).status_code == 403


def test_un_revisor_ve_los_reportes_con_la_pregunta_afectada(cliente: TestClient, motor: Engine):
    revisor = _revisor(cliente, motor, "rev1@correo.com")
    _reportar(cliente, P1)

    r = cliente.get("/api/admin/reportes?estado=pendiente", headers=revisor)

    assert r.status_code == 200
    (reporte,) = r.json()
    assert reporte["codigo"] == "A1"
    assert reporte["enunciado"] == "Enunciado A1"
    assert reporte["motivo"] == "respuesta_incorrecta"
    assert reporte["estado"] == "pendiente"
    assert "usuarioId" not in reporte  # no se exponen identificadores de estudiantes


def test_filtra_reportes_por_estado_y_rechaza_estados_raros(cliente: TestClient, motor: Engine):
    revisor = _revisor(cliente, motor, "rev1@correo.com")
    id_reporte = _reportar(cliente)
    cliente.patch(
        f"/api/admin/reportes/{id_reporte}", json={"estado": "descartado"}, headers=revisor
    )

    assert cliente.get("/api/admin/reportes?estado=pendiente", headers=revisor).json() == []
    assert len(cliente.get("/api/admin/reportes?estado=descartado", headers=revisor).json()) == 1
    assert len(cliente.get("/api/admin/reportes", headers=revisor).json()) == 1
    assert cliente.get("/api/admin/reportes?estado=hecho", headers=revisor).status_code == 422


def test_resolver_un_reporte_guarda_la_nota_y_no_se_puede_cerrar_dos_veces(
    cliente: TestClient, motor: Engine
):
    revisor = _revisor(cliente, motor, "rev1@correo.com")
    id_reporte = _reportar(cliente)

    r = cliente.patch(
        f"/api/admin/reportes/{id_reporte}",
        json={"estado": "resuelto", "nota": "  Corregida la clave  "},
        headers=revisor,
    )

    assert r.status_code == 200
    assert r.json()["estado"] == "resuelto"
    assert r.json()["nota"] == "Corregida la clave"
    repetido = cliente.patch(
        f"/api/admin/reportes/{id_reporte}", json={"estado": "descartado"}, headers=revisor
    )
    assert repetido.status_code == 409


@pytest.mark.parametrize(
    ("ruta", "cuerpo", "esperado"),
    [
        (f"/api/admin/reportes/{uuid.uuid4()}", {"estado": "resuelto"}, 404),
        ("/api/admin/reportes/no-es-uuid", {"estado": "resuelto"}, 422),
        (f"/api/admin/reportes/{uuid.uuid4()}", {"estado": "pendiente"}, 422),
        (f"/api/admin/reportes/{uuid.uuid4()}", {"estado": "resuelto", "nota": "x" * 1001}, 422),
    ],
)
def test_cerrar_reportes_con_datos_invalidos(
    cliente: TestClient, motor: Engine, ruta: str, cuerpo: dict[str, str], esperado: int
):
    revisor = _revisor(cliente, motor, "rev1@correo.com")

    assert cliente.patch(ruta, json=cuerpo, headers=revisor).status_code == esperado


def test_el_estudiante_ve_el_estado_de_sus_reportes_y_solo_los_suyos(
    cliente: TestClient, motor: Engine
):
    revisor = _revisor(cliente, motor, "rev1@correo.com")
    yo = uuid.uuid4()
    mio = _reportar(cliente, P1, usuario=yo)
    _reportar(cliente, P2)  # de otra persona
    cliente.patch(
        f"/api/admin/reportes/{mio}",
        json={"estado": "resuelto", "nota": "Ya está"},
        headers=revisor,
    )

    propios = cliente.get("/api/reportes/mios", headers={"X-Usuario-Id": str(yo)}).json()

    assert len(propios) == 1
    assert propios[0]["estado"] == "resuelto"
    assert propios[0]["nota"] == "Ya está"
    assert propios[0]["preguntaId"] == P1
    assert cliente.get("/api/reportes/mios").json() == []


def test_corregir_una_pregunta_publica_una_version_nueva_del_banco(
    cliente: TestClient, motor: Engine
):
    revisor = _revisor(cliente, motor, "rev1@correo.com")

    r = cliente.patch(
        f"/api/admin/preguntas/{P1}",
        json={"respuesta": "b", "enunciado": " Enunciado corregido ", "opciones": ["x", "y", "z"]},
        headers=revisor,
    )

    assert r.status_code == 200
    assert r.json()["version"] == 2
    assert r.json()["pregunta"]["respuesta"] == "B"
    nuevo = _banco(motor, 2)
    assert nuevo[P1]["enunciado"] == "Enunciado corregido"
    assert nuevo[P1]["opciones"] == ["x", "y", "z"]
    assert nuevo[P2]["enunciado"] == "Enunciado A2"  # lo demás queda igual
    assert _banco(motor, 1)[P1]["respuesta"] == "A"  # la versión anterior no se toca
    assert cliente.get(f"/api/admin/preguntas/{P1}", headers=revisor).json()["respuesta"] == "B"


@pytest.mark.parametrize(
    ("cuerpo", "esperado"),
    [
        ({}, 422),
        ({"respuesta": "Z"}, 422),
        ({"respuesta": "E"}, 422),  # la pregunta solo tiene 3 opciones
        ({"opciones": ["uno", "", "tres"]}, 422),
        ({"opciones": ["solo una"]}, 422),
        ({"opciones": ["a"] * 6}, 422),
        ({"enunciado": ""}, 422),
        ({"explicacion": "x" * 501}, 422),
    ],
)
def test_rechaza_correcciones_invalidas(
    cliente: TestClient, motor: Engine, cuerpo: dict[str, object], esperado: int
):
    revisor = _revisor(cliente, motor, "rev1@correo.com")

    assert (
        cliente.patch(f"/api/admin/preguntas/{P1}", json=cuerpo, headers=revisor).status_code
        == esperado
    )
    assert BancoRepositorioSql(Session(motor)).obtener_actual().version == 1  # type: ignore[union-attr]


def test_una_pregunta_que_no_esta_en_el_banco_da_404(cliente: TestClient, motor: Engine):
    revisor = _revisor(cliente, motor, "rev1@correo.com")
    otra = uuid.uuid4()

    assert cliente.get(f"/api/admin/preguntas/{otra}", headers=revisor).status_code == 404
    assert (
        cliente.patch(
            f"/api/admin/preguntas/{otra}", json={"respuesta": "A"}, headers=revisor
        ).status_code
        == 404
    )
    assert (
        cliente.post(
            f"/api/admin/preguntas/{otra}/aprobar-revision", json={}, headers=revisor
        ).status_code
        == 404
    )


def test_dos_revisores_distintos_verifican_la_pregunta(cliente: TestClient, motor: Engine):
    uno = _revisor(cliente, motor, "rev1@correo.com")
    dos = _revisor(cliente, motor, "rev2@correo.com")
    ruta = f"/api/admin/preguntas/{P1}/aprobar-revision"

    primera = cliente.post(ruta, json={"comentario": "Correcta"}, headers=uno)
    segunda = cliente.post(ruta, json={}, headers=dos)

    assert primera.json() == {"aprobaciones": 1, "verificada": False, "version": None}
    assert segunda.json() == {"aprobaciones": 2, "verificada": True, "version": 2}
    assert _banco(motor, 2)[P1]["verificada"] is True
    assert _banco(motor, 2)[P2]["verificada"] is False
    assert cliente.get(f"/api/admin/preguntas/{P1}", headers=uno).json()["verificada"] is True


def test_el_mismo_revisor_no_puede_aprobar_dos_veces(cliente: TestClient, motor: Engine):
    uno = _revisor(cliente, motor, "rev1@correo.com")
    ruta = f"/api/admin/preguntas/{P1}/aprobar-revision"
    cliente.post(ruta, json={}, headers=uno)

    r = cliente.post(ruta, json={}, headers=uno)

    assert r.status_code == 409
    assert r.headers["content-type"] == "application/problem+json"
    assert _banco(motor, 1)[P1].get("verificada") in (None, False)


def test_un_admin_tambien_cuenta_como_revisor(cliente: TestClient, motor: Engine):
    admin = _cabecera(cliente, "admin@prepion.bo")
    revisor = _revisor(cliente, motor, "rev1@correo.com")
    ruta = f"/api/admin/preguntas/{P1}/aprobar-revision"

    cliente.post(ruta, json={}, headers=revisor)

    assert cliente.post(ruta, json={}, headers=admin).json()["verificada"] is True


def test_corregir_una_pregunta_verificada_anula_las_aprobaciones(
    cliente: TestClient, motor: Engine
):
    uno = _revisor(cliente, motor, "rev1@correo.com")
    dos = _revisor(cliente, motor, "rev2@correo.com")
    ruta = f"/api/admin/preguntas/{P1}/aprobar-revision"
    cliente.post(ruta, json={}, headers=uno)
    cliente.post(ruta, json={}, headers=dos)  # verificada en la versión 2

    r = cliente.patch(f"/api/admin/preguntas/{P1}", json={"respuesta": "C"}, headers=uno)

    assert r.json()["version"] == 3
    assert r.json()["pregunta"]["verificada"] is False
    assert _banco(motor, 3)[P1]["verificada"] is False
    # tras el cambio, el mismo revisor sí puede aprobar el contenido nuevo
    assert cliente.post(ruta, json={}, headers=uno).json()["aprobaciones"] == 1


def test_pendientes_muestra_primero_las_que_esperan_la_segunda_revision(
    cliente: TestClient, motor: Engine
):
    uno = _revisor(cliente, motor, "rev1@correo.com")
    dos = _revisor(cliente, motor, "rev2@correo.com")
    cliente.post(f"/api/admin/preguntas/{P2}/aprobar-revision", json={}, headers=uno)

    de_uno = cliente.get("/api/admin/revisiones/pendientes", headers=uno).json()
    de_dos = cliente.get("/api/admin/revisiones/pendientes", headers=dos).json()

    assert [f["pregunta"]["codigo"] for f in de_uno] == ["A2", "A1"]
    assert de_uno[0]["aprobaciones"] == 1
    assert de_uno[0]["aprobadaPorMi"] is True  # la web no le deja aprobar otra vez
    assert de_dos[0]["aprobadaPorMi"] is False
    assert de_uno[1]["aprobaciones"] == 0

    cliente.post(f"/api/admin/preguntas/{P2}/aprobar-revision", json={}, headers=dos)
    restantes = cliente.get("/api/admin/revisiones/pendientes", headers=uno).json()
    assert [f["pregunta"]["codigo"] for f in restantes] == ["A1"]


def test_publicar_de_nuevo_conserva_la_insignia_solo_si_el_contenido_no_cambio(
    cliente: TestClient, motor: Engine
):
    uno = _revisor(cliente, motor, "rev1@correo.com")
    dos = _revisor(cliente, motor, "rev2@correo.com")
    ruta = f"/api/admin/preguntas/{P1}/aprobar-revision"
    cliente.post(ruta, json={}, headers=uno)
    cliente.post(ruta, json={}, headers=dos)
    iguales = [_pregunta(P1, "A1"), _pregunta(P2, "A2")]
    cambiadas = [{**_pregunta(P1, "A1"), "respuesta": "B"}]

    with Session(motor) as s:
        marcar_verificadas(s, iguales)
        marcar_verificadas(s, cambiadas)

    assert [p["verificada"] for p in iguales] == [True, False]
    assert cambiadas[0]["verificada"] is False


def test_marcar_verificadas_ignora_ids_que_no_son_uuid(motor: Engine):
    preguntas = [{**_pregunta("no-es-uuid", "Z9")}]

    with Session(motor) as s:
        marcar_verificadas(s, preguntas)

    assert preguntas[0]["verificada"] is False


def test_sin_banco_publicado_los_reportes_se_listan_sin_texto(cliente: TestClient, motor: Engine):
    revisor = _revisor(cliente, motor, "rev1@correo.com")
    _reportar(cliente)
    with Session(motor) as s:
        s.exec(BancoVersionTabla.__table__.delete())  # type: ignore[attr-defined]
        s.commit()

    (reporte,) = cliente.get("/api/admin/reportes", headers=revisor).json()

    assert reporte["enunciado"] is None
    assert cliente.get("/api/admin/revisiones/pendientes", headers=revisor).status_code == 404


def test_asignar_rol_desde_la_linea_de_comandos(cliente: TestClient, motor: Engine, capsys):
    cliente.post("/api/auth/registro", json={"correo": "ana@correo.com", "contrasena": CLAVE})

    assert cli(["asignar-rol", " ANA@correo.com ", "revisor"], motor=motor) == 0
    assert "revisor" in capsys.readouterr().out
    assert (
        cliente.get("/api/auth/yo", headers=_cabecera(cliente, "ana@correo.com")).json()["rol"]
        == "revisor"
    )
    assert cli(["asignar-rol", "ana@correo.com", "usuario"], motor=motor) == 0
    assert cli(["asignar-rol", "nadie@correo.com", "revisor"], motor=motor) == 1
    assert "No hay ninguna cuenta" in capsys.readouterr().err
    assert cli(["asignar-rol", "admin@prepion.bo", "usuario"], motor=motor) == 0
    assert (
        cliente.get("/api/auth/yo", headers=_cabecera(cliente, "admin@prepion.bo")).json()["rol"]
        == "admin"
    )
    with pytest.raises(SystemExit):
        cli(["asignar-rol", "ana@correo.com", "admin"], motor=motor)
