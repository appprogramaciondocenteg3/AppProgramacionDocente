"""Cambios: mover en la grilla, verificación completa, cambios pendientes con deshacer y paralelo nuevo.

Subpaquete desde la Sesión 11 (en un archivo pasaría de 400 líneas). Reexporta todo:
``from motor.cambios import mover_en_grilla``. HANDOFF §4.6-4.8, §4.10; specs/cambios/.
"""

from motor.cambios.grilla import (
    DESPLAZAMIENTOS_MOVIBLES,
    copiar_grilla,
    estudiantes_de_celda,
    fila_de_bloque,
    id_bloque_de_fila,
    nombres_salas,
    offsets_a_limpiar,
    offsets_a_mover,
    opciones_sala,
    salas_libres,
    validar_origen,
)
from motor.cambios.guardado import celdas_cambiadas, marcas_a3_cambiadas
from motor.cambios.mover import MODOS, mover_en_grilla, validar_mover
from motor.cambios.nuevo import paralelos_sin_horario, propuesta_nuevo, siguiente_numero
from motor.cambios.pendientes import (
    Trabajo,
    agregar_clase,
    agregar_disponibilidad,
    aplicar_cambio,
    contexto_de_trabajo,
    deshacer,
    mover_clase,
    resumen_de_trabajo,
    trabajo_inicial,
)
from motor.cambios.simulacion import (
    estimar_agregar,
    grilla_con_clase,
    repartir_de_nuevo,
    simulacion_completa,
    simular_agregar,
    simular_completo,
    simular_destino,
)

__all__ = [
    "DESPLAZAMIENTOS_MOVIBLES", "MODOS", "Trabajo",
    "agregar_clase", "agregar_disponibilidad", "aplicar_cambio", "celdas_cambiadas", "contexto_de_trabajo",
    "copiar_grilla", "deshacer",
    "estimar_agregar", "estudiantes_de_celda", "fila_de_bloque", "grilla_con_clase", "id_bloque_de_fila",
    "marcas_a3_cambiadas", "mover_clase", "mover_en_grilla", "nombres_salas", "offsets_a_limpiar", "offsets_a_mover",
    "opciones_sala",
    "paralelos_sin_horario", "propuesta_nuevo", "repartir_de_nuevo", "resumen_de_trabajo", "salas_libres",
    "siguiente_numero", "simulacion_completa", "simular_agregar", "simular_completo", "simular_destino",
    "trabajo_inicial", "validar_mover", "validar_origen",
]
