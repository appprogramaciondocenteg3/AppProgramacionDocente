"""Predicción de inscripciones (componente D): qué asignaturas toma cada alumno simulado.

Origen: Prediccion.gs (núcleo, Sesión 14a). Reproduce el original tal cual, rarezas
incluidas (specs/prediccion/SPEC.md). La 14b agrega el bucle de réplicas, la salida
(A:B, totales y matriz) y la entrega a la fotografía.

Subpaquete: ``parametros`` (valores por defecto y guardados), ``lectura`` (MALLAS y
ALUMNOS), ``incompatibles`` (ramos de servicio que chocan siempre) y ``simulacion``
(alumno, ingreso, max_real y una réplica). Todo se importa desde ``motor.prediccion``.
El generador es ``motor.azar.mulberry32`` (``mulberry32_`` es idéntica a ``pfRandom_``).
"""

from motor.prediccion.incompatibles import (
    Incompatibles,
    choca_con_tomados,
    pares_incompatibles,
    preparar_incompatibles,
)
from motor.prediccion.lectura import (
    carrera_de,
    indice_columnas,
    leer_alumnos,
    leer_mallas,
    lista_,
    numero_,
    texto_,
)
from motor.prediccion.parametros import (
    CARRERAS,
    EDITABLES,
    POR_DEFECTO,
    PRERREQ_OPTATIVO,
    cargar_parametros,
    editables,
    validar_parametros,
)
from motor.prediccion.salida import (
    ENCABEZADO_PREDICCION,
    ENCABEZADO_TOTALES,
    ejecutar_replicas,
    filas_asignaciones,
    generar_prediccion,
    matriz_prediccion,
    resumen_matriz,
    sumar_ingresos_max_real,
)
from motor.prediccion.simulacion import (
    Tomados,
    contar_max_real,
    cursando_en_malla,
    simular_alumno,
    simular_ingreso,
    simular_replica,
)
from motor.prediccion.textos import texto_ausentes, texto_incompatibles, texto_resumen

__all__ = [
    "CARRERAS", "EDITABLES", "ENCABEZADO_PREDICCION", "ENCABEZADO_TOTALES", "Incompatibles",
    "POR_DEFECTO", "PRERREQ_OPTATIVO", "Tomados",
    "cargar_parametros", "carrera_de", "choca_con_tomados", "contar_max_real", "cursando_en_malla",
    "editables", "ejecutar_replicas", "filas_asignaciones", "generar_prediccion", "indice_columnas",
    "leer_alumnos", "leer_mallas", "lista_", "matriz_prediccion", "numero_",
    "pares_incompatibles", "preparar_incompatibles", "resumen_matriz", "simular_alumno",
    "simular_ingreso", "simular_replica", "sumar_ingresos_max_real", "texto_",
    "texto_ausentes", "texto_incompatibles", "texto_resumen", "validar_parametros",
]
