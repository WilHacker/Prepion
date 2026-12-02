import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.features.cuentas.infrastructure.http.router import cuenta_admin
from app.features.preguntas.infrastructure.http.router import obtener_carpeta_imagenes
from app.main import create_app

ARCHIVO = "2026-1-1op.pdf"
SUBIR = f"/api/admin/examenes/{ARCHIVO}/preguntas/A1/imagen"
PNG = b"\x89PNG\r\n\x1a\n" + b"datos-png"
JPG = b"\xff\xd8\xff\xe0" + b"datos-jpg"
WEBP = b"RIFF\x08\x00\x00\x00WEBP" + b"datos"


@pytest.fixture
def carpeta(tmp_path: Path) -> Path:
    destino = tmp_path / "imagenes"
    destino.mkdir()
    return destino


@pytest.fixture
def cliente(carpeta: Path) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[cuenta_admin] = lambda: None
    app.dependency_overrides[obtener_carpeta_imagenes] = lambda: carpeta
    yield TestClient(app)
    app.dependency_overrides.clear()


def _subir(cliente: TestClient, contenido: bytes, tipo: str = "image/png", ruta: str = SUBIR):
    return cliente.put(ruta, content=contenido, headers={"Content-Type": tipo})


@pytest.mark.parametrize(
    ("contenido", "tipo", "extension"),
    [(PNG, "image/png", "png"), (JPG, "image/jpeg", "jpg"), (WEBP, "image/webp", "webp")],
)
def test_sube_una_imagen_valida_y_devuelve_su_nombre(
    cliente: TestClient, carpeta: Path, contenido: bytes, tipo: str, extension: str
) -> None:
    respuesta = _subir(cliente, contenido, tipo)

    assert respuesta.status_code == 200
    nombre = respuesta.json()["rutaImagen"]
    assert re.fullmatch(rf"2026-1-1op_A1_[0-9a-f]{{8}}\.{extension}", nombre)
    assert (carpeta / nombre).read_bytes() == contenido


def test_reemplazar_la_imagen_crea_otro_nombre_para_que_la_cache_no_quede_vieja(
    cliente: TestClient,
) -> None:
    primero = _subir(cliente, PNG).json()["rutaImagen"]
    segundo = _subir(cliente, PNG + b"corregida").json()["rutaImagen"]

    assert primero != segundo


@pytest.mark.parametrize(
    ("contenido", "tipo"),
    [
        (PNG + b"x" * (2 * 1024 * 1024), "image/png"),  # pasa de 2 MB
        (PNG, "text/plain"),  # tipo no permitido
        (PNG, "image/gif"),
        (b"MZ\x90\x00ejecutable", "image/png"),  # la firma no es de imagen
        (JPG, "image/png"),  # el tipo declarado no coincide con la firma
        (b"", "image/png"),
    ],
)
def test_rechaza_archivos_que_no_son_una_imagen_permitida(
    cliente: TestClient, carpeta: Path, contenido: bytes, tipo: str
) -> None:
    assert _subir(cliente, contenido, tipo).status_code == 422
    assert list(carpeta.iterdir()) == []


@pytest.mark.parametrize(
    "ruta",
    [
        "/api/admin/examenes/..%2Fx.pdf/preguntas/A1/imagen",
        "/api/admin/examenes/nota.txt/preguntas/A1/imagen",
        f"/api/admin/examenes/{ARCHIVO}/preguntas/..%2FA1/imagen",
        f"/api/admin/examenes/{ARCHIVO}/preguntas/A%201/imagen",
    ],
)
def test_rechaza_nombres_de_examen_o_pregunta_peligrosos(
    cliente: TestClient, carpeta: Path, ruta: str
) -> None:
    assert _subir(cliente, PNG, ruta=ruta).status_code in (404, 422)
    assert list(carpeta.iterdir()) == []


def test_sirve_la_imagen_publica_con_cache_http(cliente: TestClient) -> None:
    nombre = _subir(cliente, PNG).json()["rutaImagen"]

    respuesta = cliente.get(f"/api/preguntas/imagenes/{nombre}")

    assert respuesta.status_code == 200
    assert respuesta.content == PNG
    assert respuesta.headers["content-type"] == "image/png"
    assert respuesta.headers["cache-control"] == "public, max-age=86400"
    assert respuesta.headers["x-content-type-options"] == "nosniff"
    etag = respuesta.headers["etag"]
    repetida = cliente.get(f"/api/preguntas/imagenes/{nombre}", headers={"If-None-Match": etag})
    assert repetida.status_code == 304


@pytest.mark.parametrize(
    ("nombre", "esperado"),
    [
        ("no-existe.png", 404),
        ("..%2Fsecreto.png", 404),  # ni siquiera coincide con la ruta
        ("..%5Csecreto.png", 422),
        ("script.exe", 422),
        ("a.svg", 422),
    ],
)
def test_la_imagen_publica_rechaza_nombres_peligrosos(
    cliente: TestClient, carpeta: Path, nombre: str, esperado: int
) -> None:
    (carpeta.parent / "secreto.png").write_bytes(b"secreto")

    assert cliente.get(f"/api/preguntas/imagenes/{nombre}").status_code == esperado
