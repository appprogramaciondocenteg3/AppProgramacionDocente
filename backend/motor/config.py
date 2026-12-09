"""Configuración por defecto del motor. HANDOFF §7.4."""

from __future__ import annotations

from typing import Any


def config_por_defecto() -> dict[str, Any]:
    """Valores por defecto, con las mismas claves (camelCase), valores y orden que el original.

    Devuelve un dict nuevo en cada llamada, con listas y dicts propios: quien la
    recibe puede modificarla (el código antiguo lo hace) sin afectar a la siguiente.
    ``corregirSiglasConGuion`` cambia la serie histórica de FO (R-NOR-02, B-01).

    Origen: PF_Todo.gs › pfConfigPorDefecto
    """
    return {
        "ventanaIdeal": 4,
        "cvIdeal": 0.1,
        "alfa": 1,
        "semilla": 12345,
        "usarBusquedaLocal": True,
        "corregirSiglasConGuion": False,
        "hojaHorarios": "HorariosYSalas",
        "hojaMatriculas": "PREDICCION",
        "hojaFotografia": "_Fotografia",
        # Bloques donde no deben programarse clases (claves protegidas de la Escuela).
        "bloquesProtegidos": ["Ju 7 - 8"],
        # Salas que no existen: réplica de otra; la réplica acompaña al curso al moverse (R-CAT-04).
        "salasReplica": {"IBC 2-B": "IBC 2-C"},
        # "auto": la hoja "Asignaturas" + semestre más reciente.
        "hojaAsignaturas": "auto",
        # Vistas del horario: al pinchar un bloque se pregunta qué asignatura analizar.
        "hojasVista": ["GeneraHorarios", "Sinópticos"],
        "columnaClaveAsignaturas": "A",
        "columnaNombreAsignaturas": "C",
        "columnaSemestreAsignaturas": "D",
        "columnaCarreraAsignaturas": "F",
        "columnaTipoAsignaturas": "B",
        "columnaAudienciaAsignaturas": "G",
        "hojaMallas": "MALLAS",
        "hojaDirectorio": "DIRECTORIO",
        "hojaCursos": "CursosYProfes",
        "columnaParaleloCursos": "D",
        "columnaProfesorCursos": "H",
        "columnaClaveCursos": "B",
        "columnaNumeroCursos": "C",
        # Al crear un paralelo copiando la fila de otro, estas columnas quedan en blanco (R-ASG-05).
        "columnasLimpiarCursos": ["H", "I", "R", "S", "T"],
        # Un paralelo que no está en CursosYProfes queda fuera de la simulación (R-CAT-02).
        "exigirParaleloEnCursos": True,
        # Columna y encabezado donde se escribe la estimación de alumnos por paralelo.
        "columnaEstimacion": "K",
        "encabezadoEstimacion": "Estimación",
        # Al evaluar un movimiento, los alumnos a quienes empeora vuelven a elegir (R-MOV-03).
        "reubicarAfectados": True,
    }
