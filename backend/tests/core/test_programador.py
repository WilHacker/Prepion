from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, select

from app.core.config import Settings
from app.core.programador import (
    TAREA_RECALIBRACION,
    TAREA_RECOLECCION,
    crear_lifespan,
    debe_ejecutar_recalibracion,
    debe_ejecutar_recoleccion,
    ejecutar_ciclo_programado,
)
from app.core.programador_tablas import TareaProgramadaTabla
from app.features.examenes.domain.examen_publicado import ExamenPublicado
from app.features.preguntas.infrastructure.persistence.tablas import BancoVersionTabla


class _PortalFalso:
    def __init__(self, *, fallar: bool = False) -> None:
        self._fallar = fallar

    def descargar_catalogo(self) -> list[ExamenPublicado]:
        if self._fallar:
            raise RuntimeError("portal caído")
        return [
            ExamenPublicado(
                titulo="2-2026 1op",
                archivo="2026-2-1op.pdf",
                url="https://sagaa.fcyt.umss.edu.bo/admision/archivos/2026-2-1op.pdf",
                tamano="100 KB",
            )
        ]

    def descargar_pdf(self, examen: ExamenPublicado) -> bytes:
        return b"%PDF-1.4 contenido falso"


def _crear_sesion_memoria() -> tuple[Session, object]:
    motor = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(motor)
    return Session(motor), motor


def test_meses_de_recoleccion_filtra_valores_validos() -> None:
    conf = Settings(database_url="sqlite://", recoleccion_meses="12, 1, 2, 0, 13, x, 7")
    assert conf.meses_de_recoleccion() == frozenset({1, 2, 7, 12})


def test_debe_ejecutar_recoleccion_respeta_meses_e_intervalo() -> None:
    meses = frozenset({1, 2, 6, 7, 8, 12})
    abril = datetime(2026, 4, 15, 10, 0, tzinfo=UTC)
    enero = datetime(2026, 1, 15, 10, 0, tzinfo=UTC)

    assert debe_ejecutar_recoleccion(abril, None, meses, 7)[0] is False
    assert debe_ejecutar_recoleccion(enero, None, meses, 7)[0] is True
    assert debe_ejecutar_recoleccion(enero, enero - timedelta(days=3), meses, 7)[0] is False
    assert debe_ejecutar_recoleccion(enero, enero - timedelta(days=7), meses, 7)[0] is True


def test_debe_ejecutar_recalibracion_respeta_intervalo() -> None:
    hoy = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    assert debe_ejecutar_recalibracion(hoy, None, 1)[0] is True
    assert debe_ejecutar_recalibracion(hoy, hoy - timedelta(hours=12), 1)[0] is False
    assert debe_ejecutar_recalibracion(hoy, hoy - timedelta(days=1), 1)[0] is True


def test_ejecutar_ciclo_programado_corre_y_omite_hasta_cumplir_intervalo(tmp_path: Path) -> None:
    sesion, motor = _crear_sesion_memoria()
    # Publicar banco mínimo para que la recalibración corra en modo simulado
    sesion.add(
        BancoVersionTabla(
            version=1,
            cantidad=2,
            contenido={
                "preguntas": [
                    {"id": "p1", "temaId": "t1"},
                    {"id": "p2", "temaId": "t1"},
                ]
            },
        )
    )
    sesion.commit()
    sesion.close()

    enero = datetime(2026, 1, 15, 10, 0, tzinfo=UTC)
    res1 = ejecutar_ciclo_programado(
        sesion_factory=lambda: Session(motor),
        portal_factory=lambda: _PortalFalso(),
        carpeta=tmp_path,
        reloj=lambda: enero,
        meses_recoleccion=frozenset({1}),
        recoleccion_cada_dias=7,
        recoleccion_limite=5,
        recalibracion_cada_dias=1,
    )
    assert res1[TAREA_RECOLECCION].startswith("ok:")
    assert res1[TAREA_RECALIBRACION].startswith("ok:")
    assert (tmp_path / "2026-2-1op.pdf").exists()

    # Una hora después ambas tareas deben omitirse porque no pasó el intervalo
    res2 = ejecutar_ciclo_programado(
        sesion_factory=lambda: Session(motor),
        portal_factory=lambda: _PortalFalso(),
        carpeta=tmp_path,
        reloj=lambda: enero + timedelta(hours=1),
        meses_recoleccion=frozenset({1}),
        recoleccion_cada_dias=7,
        recoleccion_limite=5,
        recalibracion_cada_dias=1,
    )
    assert res2[TAREA_RECOLECCION].startswith("omitido:")
    assert res2[TAREA_RECALIBRACION].startswith("omitido:")


def test_ejecutar_ciclo_programado_registra_error_sin_caer(tmp_path: Path) -> None:
    sesion, motor = _crear_sesion_memoria()
    sesion.close()
    enero = datetime(2026, 1, 15, 10, 0, tzinfo=UTC)

    res = ejecutar_ciclo_programado(
        sesion_factory=lambda: Session(motor),
        portal_factory=lambda: _PortalFalso(fallar=True),
        carpeta=tmp_path,
        reloj=lambda: enero,
        meses_recoleccion=frozenset({1}),
        recoleccion_cada_dias=7,
        recoleccion_limite=5,
        recalibracion_cada_dias=1,
    )
    assert res[TAREA_RECOLECCION].startswith("error:")
    assert res[TAREA_RECALIBRACION].startswith("omitido:")

    with Session(motor) as s:
        rec = s.exec(
            select(TareaProgramadaTabla).where(TareaProgramadaTabla.nombre == TAREA_RECOLECCION)
        ).one()
        assert rec.ultimo_estado == "error"
        assert rec.ultima_ejecucion_en is None


def test_lifespan_ejecuta_y_detiene_programador_limpiamente() -> None:
    llamadas = 0

    def ejecutor_falso() -> dict[str, str]:
        nonlocal llamadas
        llamadas += 1
        return {"ok": "si"}

    app = FastAPI(
        lifespan=crear_lifespan(activo=True, intervalo_segundos=60, ejecutor=ejecutor_falso)
    )
    with TestClient(app):
        pass
    assert llamadas >= 1
