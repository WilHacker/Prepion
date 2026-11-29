from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field

from app.shared.infrastructure.persistence.tabla_base import TablaBase


class ExamenTabla(TablaBase, table=True):
    __tablename__ = "examenes"

    archivo: str = Field(unique=True, max_length=200)
    gestion: str = Field(max_length=20)  # por ejemplo "2-2026"
    tipo: str = Field(max_length=30)  # 1op, 2op, 3op, unica, preu, propedeutico
    url: str
    descargado_en: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))


class ExamenPortalTabla(TablaBase, table=True):
    """Catálogo del portal con el análisis ya hecho (el panel admin lee de aquí)."""

    __tablename__ = "examenes_portal"

    archivo: str = Field(unique=True, max_length=200)
    titulo: str = Field(max_length=300)
    url: str = ""  # vacía si el PDF solo existe en disco
    tamano_bytes: int | None = None
    estado: str = Field(default="nuevo", max_length=20)  # nuevo, descargado, con_error
    paginas: int = 0
    preguntas: int = 0
    con_cinco_opciones: int = 0
    veredicto: str = Field(default="", max_length=20)
    motivo: str = ""  # del análisis o del último error de descarga
    analizado_en: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
