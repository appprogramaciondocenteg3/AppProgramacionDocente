"""Cambios: mover en la grilla, verificación completa, cambios pendientes con deshacer y paralelo nuevo.

Subpaquete desde la Sesión 11; las otras ediciones (R-EDI) desde la 11b, en ``ediciones.py`` (en un archivo pasaría de 400 líneas). Reexporta todo:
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
from motor.cambios.ediciones import (
    alternar_a3,
    aplicar_cambio_sala,
    cambiar_sala,
    cambiar_tipo,
    eliminar_clase,
    eliminar_fuera,
    eliminar_reservas,
    eliminar_varios,
    intercambiar_salas,
    invertir_profesores,
    salas_mismo_bloque,
    se_puede_invertir,
)
from motor.cambios.guardado import celdas_cambiadas, marcas_a3_cambiadas
from motor.cambios.mover import (
    MODOS,
    MovimientoBloqueado,
    mover_en_grilla,
    mover_juntas,
    validar_mover,
    validar_simulacion,
)
from motor.cambios.nuevo import paralelos_sin_horario, propuesta_nuevo, siguiente_numero, validar_agregar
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
from motor.cambios.profesores import ProfesorBloqueado, corregir_profesor
from motor.cambios.simulacion import (
    estimar_agregar,
    grilla_con_clase,
    repartir_de_nuevo,
    replicas_o_uno,
    simulacion_completa,
    simular_agregar,
    simular_completo,
    simular_destino,
)
from motor.cambios.verificacion import contar_cambian, estimar_por_bloque, verificar_destino  # Sesión 13e2

__all__ = [
    "DESPLAZAMIENTOS_MOVIBLES", "MODOS", "MovimientoBloqueado", "ProfesorBloqueado", "Trabajo",
    "agregar_clase", "agregar_disponibilidad", "alternar_a3", "aplicar_cambio", "aplicar_cambio_sala", "cambiar_sala",
    "cambiar_tipo", "celdas_cambiadas", "contar_cambian", "estimar_por_bloque", "verificar_destino", "contexto_de_trabajo", "corregir_profesor", "copiar_grilla", "deshacer", "eliminar_clase",
    "eliminar_fuera", "eliminar_reservas", "eliminar_varios", "intercambiar_salas", "invertir_profesores",
    "estimar_agregar", "estudiantes_de_celda", "fila_de_bloque", "grilla_con_clase", "id_bloque_de_fila",
    "marcas_a3_cambiadas", "mover_clase", "mover_en_grilla", "mover_juntas", "nombres_salas", "offsets_a_limpiar", "offsets_a_mover",
    "opciones_sala",
    "paralelos_sin_horario", "propuesta_nuevo", "repartir_de_nuevo", "replicas_o_uno", "resumen_de_trabajo", "salas_libres", "salas_mismo_bloque",
    "se_puede_invertir",
    "siguiente_numero", "simulacion_completa", "simular_agregar", "simular_completo", "simular_destino",
    "trabajo_inicial", "validar_agregar", "validar_mover", "validar_origen", "validar_simulacion",
]
