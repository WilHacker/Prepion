from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

from app.core.database import get_session
from app.features.administracion.domain.curabilidad import Curabilidad, evaluar
from app.features.administracion.infrastructure.http.router import obtener_analizador
from app.features.cuentas.infrastructure.http.router import cuenta_admin
from app.features.examenes.domain.errores import PortalNoDisponibleError
from app.features.examenes.domain.examen_publicado import ExamenPublicado
from app.features.examenes.infrastructure.http.router import obtener_carpeta, obtener_portal
from app.features.examenes.infrastructure.persistence.tablas import ExamenPortalTabla
from app.main import create_app

LOCAL = "2025-1-1op.pdf"
REMOTO = "2026-1-1op.pdf"


def _publicado(archivo: str) -> ExamenPublicado:
    return ExamenPublicado(
        titulo=f"Examen {archivo}",
        archivo=archivo,
        url=f"https://sagaa.fcyt.umss.edu.bo/admision/archivos/{archivo}",
        tamano="450 KB",
    )


class _Portal:
    def __init__(self) -> None:
        self.falla = False
        self.bajados: list[str] = []

    def descargar_catalogo(self) -> list[ExamenPublicado]:
        return [_publicado(LOCAL), _publicado(REMOTO)]

    def descargar_pdf(self, examen: ExamenPublicado) -> bytes:
        if self.falla:
            raise PortalNoDisponibleError(f"No se pudo bajar {examen.archivo}")
        self.bajados.append(examen.archivo)
        return b"%PDF-remoto"


class _Entorno:
    def __init__(self, cliente: TestClient, motor: Engine, carpeta: Path) -> None:
        self.cliente = cliente
        self.motor = motor
        self.carpeta = carpeta
        self.portal = _Portal()
        self.analizados: list[str] = []

    def analizar(self, ruta: Path) -> Curabilidad:
        self.analizados.append(ruta.name)
        return evaluar(2, 6000, 20, 20)

    def listar(self, consulta: str = "") -> dict[str, dict[str, object]]:
        respuesta = self.cliente.get(f"/api/admin/examenes{consulta}")
        assert respuesta.status_code == 200
        return {e["archivo"]: e for e in respuesta.json()}

    def actualizar_catalogo(self, limite: int = 0) -> None:
        respuesta = self.cliente.post(f"/api/admin/examenes/recolectar?limite={limite}")
        assert respuesta.status_code == 200

    def descargar(self, archivo: str):
        return self.cliente.post(f"/api/admin/examenes/{archivo}/descargar")

    def fila(self, archivo: str) -> ExamenPortalTabla:
        with Session(self.motor) as sesion:
            return sesion.exec(
                select(ExamenPortalTabla).where(ExamenPortalTabla.archivo == archivo)
            ).one()


@pytest.fixture
def entorno(tmp_path: Path) -> Iterator[_Entorno]:
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(motor, tables=[ExamenPortalTabla.__table__])  # type: ignore[attr-defined]
    (tmp_path / LOCAL).write_bytes(b"%PDF-local")
    app = create_app()
    datos = _Entorno(TestClient(app), motor, tmp_path)

    def sesion() -> Iterator[Session]:
        with Session(motor) as s:
            yield s

    app.dependency_overrides[get_session] = sesion
    app.dependency_overrides[cuenta_admin] = lambda: None
    app.dependency_overrides[obtener_carpeta] = lambda: tmp_path
    app.dependency_overrides[obtener_portal] = lambda: datos.portal
    app.dependency_overrides[obtener_analizador] = lambda: datos.analizar
    yield datos
    app.dependency_overrides.clear()
    motor.dispose()


def test_importa_los_pdf_del_disco_y_los_analiza_una_sola_vez(entorno: _Entorno) -> None:
    entorno.listar()
    segundo = entorno.listar()

    assert entorno.analizados == [LOCAL]
    assert segundo[LOCAL]["estado"] == "descargado"
    assert segundo[LOCAL]["preguntas"] == 20
    fila = entorno.fila(LOCAL)
    assert fila.tamano_bytes == len(b"%PDF-local")
    assert fila.analizado_en is not None


def test_actualizar_el_catalogo_registra_los_pendientes_sin_bajarlos(entorno: _Entorno) -> None:
    entorno.actualizar_catalogo()

    assert entorno.portal.bajados == []
    assert list(entorno.listar()) == [LOCAL]  # la app solo ve los descargados
    todos = entorno.listar("?incluirPendientes=true")
    assert todos[REMOTO]["estado"] == "nuevo"
    assert entorno.fila(REMOTO).tamano_bytes == 450 * 1024
    # el PDF que ya estaba en disco recibe los datos del portal sin volver a bajarse
    assert todos[LOCAL]["titulo"] == f"Examen {LOCAL}"


def test_descargar_uno_lo_guarda_y_lo_analiza(entorno: _Entorno) -> None:
    entorno.actualizar_catalogo()

    respuesta = entorno.descargar(REMOTO)

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "descargado"
    assert (entorno.carpeta / REMOTO).read_bytes() == b"%PDF-remoto"
    assert entorno.analizados.count(REMOTO) == 1


def test_descargar_dos_veces_no_vuelve_a_pedirlo_al_portal(entorno: _Entorno) -> None:
    entorno.actualizar_catalogo()
    entorno.descargar(REMOTO)

    assert entorno.descargar(REMOTO).status_code == 200
    assert entorno.portal.bajados == [REMOTO]


def test_un_fallo_de_descarga_queda_registrado_y_se_puede_reintentar(entorno: _Entorno) -> None:
    entorno.actualizar_catalogo()
    entorno.portal.falla = True

    assert entorno.descargar(REMOTO).status_code == 422
    assert entorno.fila(REMOTO).estado == "con_error"
    assert REMOTO in entorno.fila(REMOTO).motivo

    entorno.portal.falla = False
    assert entorno.descargar(REMOTO).json()["estado"] == "descargado"


def test_la_recoleccion_en_lote_registra_descargas_y_errores(entorno: _Entorno) -> None:
    entorno.portal.falla = True
    entorno.actualizar_catalogo(limite=5)
    assert entorno.fila(REMOTO).estado == "con_error"

    entorno.portal.falla = False
    entorno.actualizar_catalogo(limite=5)
    assert entorno.fila(REMOTO).estado == "descargado"


@pytest.mark.parametrize("archivo", ["desconocido.pdf", "..%2Fsecreto.pdf"])
def test_solo_se_descarga_lo_que_esta_en_el_catalogo(entorno: _Entorno, archivo: str) -> None:
    assert entorno.descargar(archivo).status_code == 404
    assert entorno.portal.bajados == []


def test_si_se_borra_el_pdf_vuelve_a_quedar_pendiente(entorno: _Entorno) -> None:
    entorno.actualizar_catalogo()
    (entorno.carpeta / LOCAL).unlink()

    assert entorno.listar() == {}
    assert entorno.listar("?incluirPendientes=true")[LOCAL]["estado"] == "nuevo"


def test_el_visor_entrega_el_pdf_original_para_verlo_en_el_navegador(entorno: _Entorno) -> None:
    respuesta = entorno.cliente.get(f"/api/admin/examenes/{LOCAL}/pdf")

    assert respuesta.status_code == 200
    assert respuesta.content == b"%PDF-local"
    assert respuesta.headers["content-type"] == "application/pdf"
    assert respuesta.headers["content-disposition"].startswith("inline")
    assert respuesta.headers["cache-control"] == "private, no-store"


@pytest.mark.parametrize(
    ("archivo", "esperado"),
    [
        ("..%2Fsecreto.pdf", 422),
        ("..%2F..%2F.env", 422),
        ("..%5Csecreto.pdf", 422),  # barra invertida de Windows
        ("nota.txt", 422),
        ("no-existe.pdf", 404),
    ],
)
def test_el_visor_rechaza_rutas_peligrosas(entorno: _Entorno, archivo: str, esperado: int) -> None:
    (entorno.carpeta.parent / "secreto.pdf").write_bytes(b"secreto")

    assert entorno.cliente.get(f"/api/admin/examenes/{archivo}/pdf").status_code == esperado
