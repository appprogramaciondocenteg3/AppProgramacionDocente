"""Diagnósticos de la grilla (HANDOFF §4.9, R-DIA; specs/diagnosticos-exportar/).

Subpaquete desde la Sesión 12. Reproduce el original tal cual (paridad con
``PF_Todo.gs`` y ``PF_App.html``); lo nuevo va en modos aparte, con el antiguo por
defecto: ``"v21"`` (reservas como bloqueo de sala) y ``"v07"`` (dos clases a la vez es
duro). Las cifras de alumnos están en alumnos simulados; las frases dividen por R.
Módulos: ``analisis`` (el de un paralelo, Sesión 13b2), ``comun`` (ayudantes del navegador, ``info_salas`` y ``severidad``),
``combinaciones``, ``reparto``, ``horas``, ``malla``, ``fuera``, ``profesores`` y
``salas``; desde la Sesión 13e, ``pares`` (todos los choques por par) y ``consultas`` (lo que pidió
la interfaz). Todo se importa desde ``motor.diagnosticos``.
"""

from motor.diagnosticos.analisis import armar_analisis
from motor.diagnosticos.combinaciones import combinaciones
from motor.diagnosticos.consultas import (
    alumnos_con_clase,
    candidatos_agregar,
    clases_con_sobrecupo,
    directorio_por_nombre,
    hay_capacidades,
    siglas_por_tipo,
    sin_carrera_comun,
    tipo_profesor,
)
from motor.diagnosticos.comun import (
    COLORES_SEVERIDAD,
    PRIORIDAD_ACT,
    SALAS_PROPIAS,
    SIN_CARRERA,
    carreras_de,
    entradas_con_profesores,
    es_a3,
    es_a3_celda,
    es_prestacion,
    grupo_sala,
    info_salas,
    nombre_de,
    prioridad_act,
    sala_para_texto,
    semestre_de,
    severidad,
    sobra,
    texto_paralelo,
)
from motor.diagnosticos.fuera import (
    BLOQUEOS_DE_SALA,
    MODOS_FUERA,
    bloqueos_de_sala,
    fuera_de_planilla,
    grupos_de_bloqueos,
    tipo_fuera,
)
from motor.diagnosticos.horas import (
    TIPOS_HORAS,
    compara_horas,
    horas_de_mallas,
    horas_del_paralelo,
    horas_faltantes,
    paralelos_sin_clases,
    revisar_horas,
    texto_horas,
)
from motor.diagnosticos.malla import chocan_entre, choques_de_malla, choques_de_malla_todos, texto_choque_malla
from motor.diagnosticos.profesores import (
    MODOS_PROFESORES,
    conflictos_de_profesores,
    conflictos_profesor_asig,
    profesores_asig,
)
from motor.diagnosticos.pares import choques_por_par
from motor.diagnosticos.reparto import diagnostico_reparto, por_que_reparto
from motor.diagnosticos.salas import (
    clases_movibles_de_sala,
    sobrecupo_total,
    solicitudes_a3,
    sugerencias_distribucion,
    sugerencias_salas_propias,
)

__all__ = [
    "BLOQUEOS_DE_SALA", "COLORES_SEVERIDAD", "MODOS_FUERA", "MODOS_PROFESORES", "PRIORIDAD_ACT", "SALAS_PROPIAS",
    "SIN_CARRERA", "TIPOS_HORAS",
    "armar_analisis", "bloqueos_de_sala", "carreras_de", "chocan_entre", "choques_de_malla", "choques_de_malla_todos",
    "clases_movibles_de_sala", "combinaciones", "compara_horas", "conflictos_de_profesores",
    "conflictos_profesor_asig", "diagnostico_reparto", "entradas_con_profesores", "es_a3", "es_a3_celda",
    "es_prestacion", "fuera_de_planilla", "grupo_sala", "grupos_de_bloqueos", "horas_de_mallas",
    "horas_del_paralelo", "horas_faltantes",
    "info_salas", "nombre_de", "paralelos_sin_clases", "por_que_reparto", "prioridad_act", "profesores_asig",
    "revisar_horas", "sala_para_texto", "semestre_de", "severidad", "sobra", "sobrecupo_total", "solicitudes_a3",
    "sugerencias_distribucion", "sugerencias_salas_propias", "texto_choque_malla", "texto_horas", "texto_paralelo",
    "tipo_fuera",
    # Sesión 13e (specs/consultas-interfaz)
    "alumnos_con_clase", "candidatos_agregar", "choques_por_par", "clases_con_sobrecupo", "directorio_por_nombre",
    "hay_capacidades", "siglas_por_tipo", "sin_carrera_comun", "tipo_profesor",
]
