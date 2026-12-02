from sqlmodel import Field

from app.shared.infrastructure.persistence.tabla_base import TablaBase


class UsuarioTabla(TablaBase, table=True):
    __tablename__ = "usuarios"

    correo: str | None = Field(default=None, unique=True, max_length=254)
    contrasena_hash: str | None = None
    es_anonimo: bool = True
    codigo_recuperacion_hash: str | None = None
    # Roles: usuario (postulante) o admin (gestiona exámenes y usuarios).
    rol: str = Field(default="usuario", max_length=10)
    # Nombre público en el ranking; sin alias se muestra "Postulante #XXXX".
    alias: str | None = Field(default=None, max_length=24)
