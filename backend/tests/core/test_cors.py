import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, settings
from app.main import create_app

WEB = "http://localhost:5173"


def _preflight(origen: str) -> dict[str, str]:
    respuesta = TestClient(create_app()).options(
        "/api/admin/resumen",
        headers={
            "Origin": origen,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization",
        },
    )
    return dict(respuesta.headers)


def test_por_defecto_solo_se_permite_la_web_local() -> None:
    assert Settings.model_fields["cors_origenes"].default == WEB


def test_permite_los_origenes_configurados(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "cors_origenes", f" {WEB} , https://prepion.bo/ ,")

    assert _preflight(WEB)["access-control-allow-origin"] == WEB
    assert _preflight("https://prepion.bo")["access-control-allow-origin"] == "https://prepion.bo"


def test_rechaza_los_demas_origenes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "cors_origenes", WEB)

    assert "access-control-allow-origin" not in _preflight("https://otro-sitio.com")
