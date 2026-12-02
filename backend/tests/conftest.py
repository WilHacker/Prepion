import pytest

from app.core.limites import limiter


@pytest.fixture(autouse=True)
def sin_limite_de_peticiones():
    """Las pruebas repiten peticiones desde una sola IP; solo test_limites lo activa."""
    limiter.enabled = False
    yield
    limiter.enabled = True
    limiter.reset()
