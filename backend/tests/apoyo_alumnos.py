"""Ayudantes de las pruebas de los alumnos por periodo (Sesión BD2): archivos inventados, en memoria.

Ningún RUT válido está escrito en el repositorio: aquí solo hay números 99.999.9NN, que no usan las personas, y el
dígito verificador se calcula al correr. Con ``python tests/apoyo_alumnos.py <carpeta>`` deja dos archivos para
probar a mano; la carpeta va fuera del repositorio.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from apoyo_importacion import xlsx
from app.importacion.alumnos import digito_verificador

INGRESO = "Año inventado"  # el encabezado real no se conoce (Histórico 8)
ENCABEZADOS = ["identificador", "carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes",
               "Prom. Ponderado", INGRESO]
ICI, ICI_, INF = ("INGENIERÍA CIVIL INFORMÁTICA", "101-2"), ("INGENIERÍA CIVIL INFORMÁTICA", "101-1"), ("INFORMÁTICA", "")


def rut(nn: int, forma: str = "puntos") -> str:
    """El 99.999.9``nn``, con su dígito: con puntos, ``normal`` (como se guarda) o ``suelto`` (sin nada y con un cero)."""
    numero = 99_999_900 + nn
    d = digito_verificador(numero)
    return {"puntos": f"{numero:,}".replace(",", ".") + f"-{d.lower()}", "normal": f"{numero}-{d}",
            "suelto": f"0{numero}{d}"}[forma]


def rut_malo(nn: int) -> str:
    """Con un dígito que no calza."""
    return rut(nn)[:-1] + ("1" if rut(nn)[-1] != "1" else "2")


def alumno(quien: Any, cursa: Any = "", pendientes: Any = "", opt: Any = 0, promedio: Any = 5.5, ingreso: Any = 2024,
           carrera: tuple[str, str] = ICI) -> list[Any]:
    return [rut(quien) if isinstance(quien, int) else quien, *carrera, cursa, pendientes, opt, promedio, ingreso]


def archivo(*filas: list[Any], encabezados: list[Any] | None = None, hoja: str = "ALUMNOS", **otras: Any) -> bytes:
    return xlsx({hoja: [encabezados or ENCABEZADOS, *filas], **otras})


def cargar(c: TestClient, contenido: bytes, periodo: str = "2026-2", **form: str | None) -> Any:
    datos = {"periodo": periodo, "columna_ingreso": INGRESO, **form}
    return c.post("/alumnos/importar", files={"archivo": ("alumnos.xlsx", contenido)},
                  data={k: v for k, v in datos.items() if v is not None})


def cargado(c: TestClient, contenido: bytes, periodo: str = "2026-2", **form: str | None) -> dict[str, Any]:
    r = cargar(c, contenido, periodo, **form)
    assert r.status_code == 201, r.text
    cuerpo: dict[str, Any] = r.json()
    return cuerpo


# Dos periodos para las consultas del SPEC. Lo que responden está calculado a mano en test_alumnos_consultas.py.
PERIODO_1 = (  # 2026-2
    alumno(1, "AAA1001-1, BBB2002-1", "AAA1001, BBB2002, CCC3003", 4, 5.0),  # repite AAA1001
    alumno(2, "CCC3003-1, OII4001-1", "CCC3003", 1, 6.1),  # por egresar; después no está: egresó
    alumno(3, "AAA1001-1, AAA1001-2", "AAA1001, DDD4004", 0, 4.2),  # desaparece y le falta DDD4004
    alumno(4, "AAA1001-1", "AAA1001", 2, 6.1),  # desaparece y le faltan 2 optativos
    alumno("", "AAA1001-2", "AAA1001, BBB2002", 0, 7.0, carrera=INF),  # sin RUT: cuenta en su paralelo y nada más
)
PERIODO_2 = (  # 2027-1
    alumno(rut(1, "suelto"), "AAA1001-1", "AAA1001, CCC3003", 4, 5.1),
    alumno(5, "AAA1001-1", "AAA1001", 0, 6.0, 2025),
    alumno(6, "BBB2002-1, IER010-100", "BBB2002, CCC3003", 0, 5.9, 2025, ICI_),
)


if __name__ == "__main__":
    for periodo, filas in (("2026-2", PERIODO_1), ("2027-1", PERIODO_2)):
        destino = Path(sys.argv[1]) / f"alumnos-{periodo}.xlsx"
        destino.write_bytes(archivo(*filas))
        print(destino)
