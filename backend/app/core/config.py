from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración leída de variables de entorno o de `.env`."""

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str  # obligatoria: falla al arrancar si no está definida
    recoleccion_token: str | None = None  # sin token, la recolección HTTP queda apagada
    # Sin secreto JWT el login queda apagado (503). Mínimo 32 caracteres.
    jwt_secreto: str | None = None
    # Cuenta de administrador que crea `cuentas ... crear-admin` (opcionales).
    admin_correo: str | None = None
    admin_contrasena: str | None = None
    examenes_pdf_dir: Path = Path("../data/examenes_pdf")
    imagenes_preguntas_dir: Path = Path("../data/imagenes_preguntas")
    # Programador interno (reemplaza a n8n): scraping periódico y recalibración IRT.
    programador_activo: bool = True
    recoleccion_meses: str = "12,1,2,6,7,8"
    recoleccion_cada_dias: int = 7
    recoleccion_limite: int = 10
    recalibracion_cada_dias: int = 1
    programador_intervalo_segundos: int = 3600
    # Orígenes del navegador que pueden llamar a la API, separados por comas.
    cors_origenes: str = "http://localhost:5173"

    def origenes_cors(self) -> list[str]:
        origenes = (o.strip().rstrip("/") for o in self.cors_origenes.split(","))
        return [o for o in origenes if o]

    def meses_de_recoleccion(self) -> frozenset[int]:
        meses: set[int] = set()
        for trozo in self.recoleccion_meses.split(","):
            texto = trozo.strip()
            if texto.isdigit():
                numero = int(texto)
                if 1 <= numero <= 12:
                    meses.add(numero)
        return frozenset(meses)


# Los valores llegan del entorno; mypy no puede saberlo.
settings = Settings()  # type: ignore[call-arg]
