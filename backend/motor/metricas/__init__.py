"""Métricas: ventanas, choques, desbalance, FO e histogramas. HANDOFF §4.3 y §5.3.

Origen: PF_Todo.gs › PF_Metricas (l. 616-850), más ``pfVentanaDeConteos_`` y
``pfBloquesDesdeConteos_`` (l. 562-575). Se reproduce el original tal cual, rarezas
incluidas (specs/metricas/SPEC.md):

- un traslape (dos clases en el mismo bloque) se cobra como 7 ventanas;
- tener clases en la mañana (bloque del día ≤ 3) y en la tarde (≥ 4) suma 1 (almuerzo).

El modo ``"v23"`` (Sesión RC3, V-23, ``metricas.modo``) corrige el traslape y valida la
ventana ideal; el antiguo sigue por defecto.

Las estructuras devueltas usan las claves camelCase de JS y su orden, para compararlas
con Node. Las cifras están en alumnos simulados (no divididas por las réplicas).
Los números siguen las reglas de JS: ``numero_js`` para ``Number()``, ``x * x`` para
``Math.pow(x, 2)`` y ``pow_js`` para ``Math.pow`` con otro exponente.

Subpaquete: ``numeros`` (aritmética de JS), ``ventanas``, ``alumnos`` (choques, estado,
distribución) y ``desbalance`` (desbalance y FO). Todo se importa desde ``motor.metricas``.
"""

from motor.metricas.alumnos import (
    Estado,
    bloques_de_alumno,
    choques,
    distribucion,
    estado_desde_fotografia,
    metricas_alumno,
)
from motor.metricas.desbalance import desbalance_asignatura, desbalance_promedio, razones
from motor.metricas.modo import (
    CLAVE_MODO_VENTANAS,
    MODOS_VENTANAS,
    VENTANAS_ANTIGUO,
    VENTANAS_V23,
    VentanaIdealInvalida,
    modo_ventanas_de_config,
    validar_ventana_ideal,
)
from motor.metricas.numeros import pow_js
from motor.metricas.ventanas import (
    bloques_desde_conteos,
    penalizar_ventana,
    umbral_ventana,
    ventana,
    ventana_cruda,
    ventana_de_conteos,
    ventana_dia,
)

__all__ = [
    "CLAVE_MODO_VENTANAS", "MODOS_VENTANAS", "VENTANAS_ANTIGUO", "VENTANAS_V23", "VentanaIdealInvalida",
    "modo_ventanas_de_config", "validar_ventana_ideal",
    "Estado", "bloques_de_alumno", "bloques_desde_conteos", "choques", "desbalance_asignatura",
    "desbalance_promedio", "distribucion", "estado_desde_fotografia", "metricas_alumno",
    "penalizar_ventana", "pow_js", "razones", "umbral_ventana", "ventana", "ventana_cruda",
    "ventana_de_conteos", "ventana_dia",
]
