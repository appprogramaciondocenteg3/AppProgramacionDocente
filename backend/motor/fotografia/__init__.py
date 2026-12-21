"""Fotografía del semestre: qué paralelo toma cada alumno simulado. HANDOFF §4.2 y §5.2.

Origen: PF_Todo.gs › PF_Indice (l. 357-560) y PF_Io (codificación PF1, estimación por
fila). Se reproduce el original tal cual, rarezas incluidas (specs/fotografia/SPEC.md).
Las cifras están en alumnos simulados (no divididas por las réplicas).

Subpaquete: ``asignacion`` (cursos por alumno, backtracking y mejora local),
``codificacion`` (PF1) y ``estimacion``; desde la Sesión Rendimiento, ``enteros`` (vía rápida para
conteos ``int``) y ``lectura``. Todo se importa desde ``motor.fotografia``.
"""

from motor.fotografia.asignacion import (
    Fotografia,
    asignar_alumno,
    backtrack,
    busqueda_local,
    construir_fotografia,
    cursos_por_alumno,
    siglas_invalidas,
)
from motor.fotografia.asignacion import nuevo_memo
from motor.fotografia.codificacion import codificar_fotografia, decodificar_fotografia
from motor.fotografia.enteros import clave_rapida, dia_enteros, sumar_ocupacion_rapida, traslape_de
from motor.fotografia.estimacion import estimaciones_por_fila

__all__ = [
    "Fotografia", "asignar_alumno", "backtrack", "busqueda_local", "clave_rapida", "codificar_fotografia",
    "construir_fotografia", "cursos_por_alumno", "decodificar_fotografia", "dia_enteros", "estimaciones_por_fila",
    "nuevo_memo", "siglas_invalidas", "sumar_ocupacion_rapida", "traslape_de",
]
