"""Importación de la copia real de la planilla, SOLO en local (V-02, decisión del equipo 2026-12-15).

Se activa con ``IMPORTACION_COPIA_REAL=<ruta al XLSX>``; sin esa variable se salta (también en el
CI). La copia real nunca entra al repositorio y esta prueba no guarda ni imprime sus datos: solo
comprueba que la carga termina sin errores que bloqueen y que el motor puede leer lo importado.
"""

from __future__ import annotations

import os
from collections import Counter
from pathlib import Path

import pytest

from app.importacion import importar_xlsx
from motor.prediccion.lectura import leer_alumnos, leer_mallas
from motor.prediccion.parametros import cargar_parametros

RUTA = os.environ.get("IMPORTACION_COPIA_REAL")

pytestmark = pytest.mark.skipif(not RUTA, reason="IMPORTACION_COPIA_REAL no está definida (copia real solo en local)")


def test_copia_real_se_importa() -> None:
    r = importar_xlsx(Path(RUTA or "").read_bytes())
    # Solo códigos y hojas: nunca el texto de las celdas, que son datos reales.
    errores = [(e.codigo, e.hoja, e.celda) for e in r.informe.errores]
    assert errores == [], errores
    print("\nAvisos por código:", dict(Counter(a.codigo for a in r.informe.avisos)))
    print("Resumen:", r.resumen)
    mallas = leer_mallas(r.datos.mallas, cargar_parametros({}))
    leer_alumnos(r.datos.alumnos, mallas["mallas"])
