"""Resumen de una fotografía: cifras por semestre, más desbalanceadas y choques más conflictivos.

HANDOFF §4.3 (R-MET-05). Origen: PF_Todo.gs › PF_Io (l. 2617-2741 y 2884). Se reproduce
el original tal cual, rarezas incluidas (specs/resumen/SPEC.md). A diferencia de las
métricas y la fotografía, las cifras del resumen **ya están divididas por R**.

Subpaquete: ``cifras`` (``armar_resumen``), ``choques`` (``choques_principales``) y
``texto`` (el resumen como texto, con coma decimal). Todo se importa desde ``motor.resumen``.
"""

from motor.resumen.choques import choques_principales
from motor.resumen.cifras import armar_resumen
from motor.resumen.texto import bloques_texto, distribucion_texto, filas_resumen, texto_modo, texto_resumen

__all__ = [
    "armar_resumen", "bloques_texto", "choques_principales", "distribucion_texto", "filas_resumen",
    "texto_modo", "texto_resumen",
]
