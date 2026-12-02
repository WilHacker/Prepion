"""Cuentas desde la línea de comandos.

python -m app.features.cuentas.infrastructure.cli crear-admin
    crea o actualiza al administrador con ADMIN_CORREO y ADMIN_CONTRASENA del entorno.
python -m app.features.cuentas.infrastructure.cli asignar-rol correo@ejemplo.com revisor
    da el rol `revisor` (o devuelve a `usuario`) a una cuenta ya registrada.
"""

import argparse
import sys
from collections.abc import Sequence

from sqlalchemy import Engine
from sqlmodel import Session

from app.core.config import settings
from app.core.database import engine
from app.features.cuentas.application.cuentas import crear_admin, normalizar_correo
from app.features.cuentas.domain.cuenta import ROLES_ASIGNABLES
from app.features.cuentas.infrastructure.persistence.repositorio_cuentas_sql import (
    RepositorioCuentasSql,
)

LARGO_MINIMO_CONTRASENA = 8


def _asignar_rol(correo: str, rol: str, motor: Engine | None) -> int:
    with Session(motor or engine) as sesion:
        cuenta = RepositorioCuentasSql(sesion).cambiar_rol(normalizar_correo(correo), rol)
    if cuenta is None:
        sys.stderr.write(f"No hay ninguna cuenta registrada con {correo}.\n")
        return 1
    sys.stdout.write(f"{cuenta.correo} ahora tiene el rol {cuenta.rol}.\n")
    return 0


def main(argv: Sequence[str] | None = None, motor: Engine | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cuentas de Prepion")
    comandos = parser.add_subparsers(dest="comando", required=True)
    comandos.add_parser("crear-admin", help="crea o actualiza la cuenta de administrador")
    asignar = comandos.add_parser("asignar-rol", help="da el rol revisor a una cuenta registrada")
    asignar.add_argument("correo")
    asignar.add_argument("rol", choices=ROLES_ASIGNABLES)
    args = parser.parse_args(argv)

    if args.comando == "asignar-rol":
        return _asignar_rol(args.correo, args.rol, motor)

    correo, contrasena = settings.admin_correo, settings.admin_contrasena
    if not correo or not contrasena or len(contrasena) < LARGO_MINIMO_CONTRASENA:
        sys.stderr.write(
            "Define ADMIN_CORREO y ADMIN_CONTRASENA (mínimo 8 caracteres) en el .env.\n"
        )
        return 1
    with Session(motor or engine) as sesion:
        cuenta = crear_admin(RepositorioCuentasSql(sesion), correo, contrasena)
    sys.stdout.write(f"Administrador listo: {cuenta.correo}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
