"""Movimientos: estimación incremental de mover un paralelo de bloque y sugerencias de destino.

Origen: PF_Todo.gs › PF_Delta (l. 1096-1420, 1640 y 1877) y ``pfResumenTrasMovimiento_``
(PF_Io, l. 2836). HANDOFF §4.6 y §5.4; specs/movimientos/SPEC.md. Se reproduce el
original tal cual (modo antiguo de V-07: todos los conflictos son avisos).

Los ids de bloque son ``int`` (un texto lanza ``TypeError``: conviértelo con ``int``
antes de llamar). Las cifras están en alumnos simulados (no divididas por las réplicas),
salvo ``resumen_tras_movimiento``, que usa ``armar_resumen``.

Subpaquete: ``estado`` (índice, histogramas, contexto), ``incremental`` (preparación y
cifras tras mover), ``aplicar`` (las dos formas y el resumen tras mover), ``sugerencias``,
``analisis`` (choques y bloques del paralelo, cambios desde la fotografía) y ``detalle``
(conflictos con su tipo, lo confirmado de V-07), ``ubicacion`` (Sesión 13b2) y ``consultas``
(lo que pidió la pantalla de mover, Sesión 13e2). Todo se importa desde ``motor.movimientos``.
"""

from motor.movimientos.analisis import (bloques_del_paralelo, cambios_desde_foto, choques_del_paralelo,
                                        choques_por_bloque, conflictos_del_bloque, conflictos_del_paralelo)
from motor.movimientos.detalle import conflictos_detallados, sugerencias_detalladas
from motor.movimientos.aplicar import aplicar_movimiento, resumen_tras_movimiento
from motor.movimientos.estado import (bloques_con_movimiento, clonar_estado, contexto, indice_inverso,
                                      mover_en_histograma)
from motor.movimientos.incremental import metricas_tras_mover, preparar_movimiento
from motor.movimientos.sugerencias import (comparar_sugerencias, mejor_destino, ordenar_sugerencias,
                                           sugerencia_mejora, sugerencias)
from motor.movimientos.ubicacion import ubicar_paralelo
from motor.movimientos.consultas import alumnos_con_choque, alumnos_en_comun, con_quedarian  # Sesión 13e2

__all__ = [
    "alumnos_con_choque", "alumnos_en_comun", "con_quedarian",
    "aplicar_movimiento", "bloques_con_movimiento", "bloques_del_paralelo", "cambios_desde_foto",
    "choques_del_paralelo", "choques_por_bloque", "clonar_estado", "comparar_sugerencias", "conflictos_del_bloque",
    "conflictos_detallados", "sugerencias_detalladas",
    "conflictos_del_paralelo", "contexto", "indice_inverso", "mejor_destino", "metricas_tras_mover",
    "mover_en_histograma", "ordenar_sugerencias", "preparar_movimiento", "resumen_tras_movimiento",
    "sugerencia_mejora", "sugerencias", "ubicar_paralelo",
]
