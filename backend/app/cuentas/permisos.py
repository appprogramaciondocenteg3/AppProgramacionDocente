"""Quién puede pedir cada ruta (specs/ingreso/SPEC.md, «Permisos por ruta»).

**Lo que no está aquí es solo para administradores**: una ruta nueva nace cerrada para el lector. Si el
lector debe poder usarla, se agrega aquí; ``GET /escenarios`` y un ``GET`` bajo ``/escenarios/`` ya están incluidos.
"""

from __future__ import annotations

import re
from typing import Literal

Nivel = Literal["publico", "sesion", "lector", "administrador"]

_PUBLICAS = {("GET", "/salud"), ("POST", "/sesion"), ("DELETE", "/sesion")}
_CON_SESION = {("GET", "/sesion"), ("PUT", "/sesion/contrasena")}  # también si debe cambiar la contraseña
_LEER_ESCENARIO = re.compile(r"/escenarios(/.+)?")  # la lista, desde la Sesión BD6
# Consultan con POST porque llevan un cuerpo; no cambian el escenario.
_CONSULTAR = re.compile(r"/escenarios/[^/]+/(choques|sugerencias|analisis|simular|agregar/simular|exportar)")


def nivel(metodo: str, ruta: str) -> Nivel:
    metodo = "GET" if metodo == "HEAD" else metodo
    if (metodo, ruta) in _PUBLICAS:
        return "publico"
    if (metodo, ruta) in _CON_SESION:
        return "sesion"
    if (metodo == "GET" and _LEER_ESCENARIO.fullmatch(ruta)) or (metodo == "POST" and _CONSULTAR.fullmatch(ruta)):
        return "lector"
    return "administrador"
