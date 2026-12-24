"""Crea la primera cuenta de administrador, o recupera el acceso, desde el servidor:

    BD_RUTA=~/bases-pd python -m app.cuentas        (en el servidor: deploy/cuenta-admin.sh)

Pide el correo y la contraseña; no los acepta como argumento, para que no queden en el historial.

Con ``principal``, designa al administrador principal (Sesión BD4): pide solo el correo de una cuenta que ya existe.
"""

from __future__ import annotations

import getpass
import os
import sys
import warnings

from app.cuentas import contrasenas
from app.cuentas.modelo import ErrorCuenta
from app.cuentas.servicio import Cuentas, normalizar_correo


def _pedir_contrasena() -> str:
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)  # sin terminal, se vería al escribirla
        primera = getpass.getpass("Contraseña (no se ve al escribirla): ")
        contrasenas.exigir_valida(primera)
        if getpass.getpass("Otra vez: ") != primera:
            raise ErrorCuenta(422, "contrasena_invalida", "Las dos contraseñas no son iguales.")
    return primera


def _designar(cuentas: Cuentas) -> int:
    cuenta = cuentas.designar_principal(input("Correo del administrador principal (la cuenta ya tiene que existir): "))
    print(f"Listo: {cuenta.correo} ve todas las consultas guardadas y da acceso a ellas. Si había otro, lo reemplaza.")
    return 0


def main() -> int:
    if sys.argv[1:] not in ([], ["principal"]):
        print("Este comando no lleva más argumento que «principal»: pide el correo y la contraseña.", file=sys.stderr)
        return 2
    if not os.environ.get("BD_RUTA"):
        print("Falta BD_RUTA, la carpeta de las bases (en el servidor, usa deploy/cuenta-admin.sh).", file=sys.stderr)
        return 2
    try:
        cuentas = Cuentas(os.environ["BD_RUTA"])
        if sys.argv[1:]:
            return _designar(cuentas)
        correo = normalizar_correo(input("Correo del administrador: "))
        existe = any(c.correo == correo for c in cuentas.listar())
        if existe:
            print("Esa cuenta ya existe. Quedará como administrador, activa, con la contraseña que escribas, "
                  "y se cerrarán sus sesiones.")
            if input("Escribe «si» para seguir: ").strip().lower() not in ("si", "sí"):
                print("No se cambió nada.")
                return 1
        contrasena = _pedir_contrasena()
        if existe:
            cuentas.recuperar_administrador(correo, contrasena)
        else:
            cuentas.crear(correo, "administrador", contrasena, debe_cambiar=False)
    except (ErrorCuenta, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    except getpass.GetPassWarning:
        print("Corre este comando en una terminal: aquí la contraseña se vería al escribirla.", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nNo se cambió nada.", file=sys.stderr)
        return 1
    print("Listo: ya se puede entrar con esa cuenta.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
