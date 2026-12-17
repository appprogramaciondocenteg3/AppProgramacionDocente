"""Catálogo del horario: normalización, grilla, salas, construcción y ocupación.

Subpaquete desde la Sesión 5 (antes ``motor/catalogo.py``). Reexporta todo para que
``from motor.catalogo import normalizar_paralelo`` siga funcionando.
HANDOFF §4.1; specs/catalogo-normalizacion/ y specs/catalogo-grilla/.
"""

from motor.catalogo.construccion import Catalogo, Entrada, Excluida, Invalida, construir_catalogo
from motor.catalogo.filtro import datos_filtro_asignaturas, demanda_sin_paralelo, nota_excluida
from motor.catalogo.grilla import columnas_de_sala, ids_bloques, letra_columna, numero_columna, validar_columnas
from motor.catalogo.normalizacion import (
    MODOS_NORMALIZACION,
    SIGLAS_CON_GUION,
    LecturaParalelo,
    ParaleloInvalido,
    curso_desde_paralelo,
    es_externo,
    leer_paralelo,
    leer_replicas,
    normalizar_curso,
    normalizar_dia,
    normalizar_paralelo,
    texto,
)
from motor.catalogo.modo import (
    NORMALIZACION_ANTIGUA,
    Normalizacion,
    es_reserva,
    normalizacion_de,
    normalizacion_de_config,
)
from motor.catalogo.ocupacion import (
    cambiar_ocupacion,
    ceros,
    claves_texto,
    ocupacion_completa,
    ocupacion_desde_fotografia,
    sumar_bloques,
    sumar_ocupacion,
)
from motor.catalogo.salas import Sala, columnas_replica, es_marca_a3, salas

__all__ = [
    "MODOS_NORMALIZACION", "NORMALIZACION_ANTIGUA", "SIGLAS_CON_GUION",
    "Catalogo", "Entrada", "Excluida", "Invalida", "LecturaParalelo", "Normalizacion", "ParaleloInvalido", "Sala",
    "cambiar_ocupacion", "ceros", "claves_texto", "columnas_de_sala", "columnas_replica", "construir_catalogo",
    "curso_desde_paralelo", "datos_filtro_asignaturas", "demanda_sin_paralelo", "es_externo", "es_marca_a3", "es_reserva", "ids_bloques", "leer_paralelo", "leer_replicas",
    "letra_columna", "normalizacion_de", "normalizacion_de_config", "normalizar_curso", "normalizar_dia",
    "normalizar_paralelo", "nota_excluida", "numero_columna",
    "ocupacion_completa", "ocupacion_desde_fotografia", "salas", "sumar_bloques", "sumar_ocupacion", "texto",
    "validar_columnas",
]
