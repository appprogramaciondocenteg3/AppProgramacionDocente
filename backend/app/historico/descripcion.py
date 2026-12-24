"""Qué es cada vista y cada columna de ``datos.db``, y la unidad de cada cifra.

SQLite no guarda la unidad de una columna: esta descripción va junto al esquema y la entrega la BD3. Sin
valores de los datos: los ejemplos son inventados. Una prueba exige que estén todas las columnas de todas
las vistas, y que toda cifra tenga su unidad.
"""

from __future__ import annotations

from typing import NamedTuple


class Columna(NamedTuple):
    que_es: str
    unidad: str | None = None  # None: no es una cifra


class Vista(NamedTuple):
    que_es: str
    columnas: dict[str, Columna]


SI_NO = "1 = sí, 0 = no"
IDENTIFICADOR = "identificador: no se suma"
POR_REPLICA = "alumnos por réplica: ya dividido por R, con decimales"

_PERIODO = Columna("Año y semestre que se programa, como «2027-1».")
_BLOQUE = Columna("Bloque de la semana, de 0 a 34: día por 7 más el bloque del día.", IDENTIFICADOR)
_COLUMNA = Columna("Sala: su columna Curso en la planilla, contando desde 1 (la D es 4).", IDENTIFICADOR)
_ASIGNATURA = Columna("Sigla de la asignatura, como «AAA1001».")
_PARALELO = Columna("Id del paralelo, como «AAA1001-01».")
_PROFESOR = Columna("Clave del profesor: su nombre en mayúsculas y sin tildes.")
_MALLA = Columna("Código de la malla, como «ICI_».")
_ACTIVIDAD = Columna("CATEDRA, AYUDANTIA, TALLER o LABORATORIO.")
_PERIODO_CURSADO = Columna("Año y semestre que el alumno cursa, como «2027-1».")
_ALUMNO = Columna("Número del alumno dentro de ese periodo. En otro periodo es otra persona: para seguir a alguien, usa rut.",
                  IDENTIFICADOR)

VISTAS: dict[str, Vista] = {
    "cargas": Vista("La carga vigente de cada periodo: qué escenario se archivó y con qué.", {
        "id": Columna("Número de la carga.", IDENTIFICADOR),
        "periodo": _PERIODO,
        "archivada": Columna("Cuándo se archivó (UTC)."),
        "escenario": Columna("Id del escenario archivado."),
        "version_escenario": Columna("Versión del escenario al archivarlo.", IDENTIFICADOR),
        "importado": Columna("Cuándo se importó la planilla (UTC)."),
        "huella_archivo": Columna("sha256 del archivo importado. NULL en los escenarios antiguos."),
        "hoja_asignaturas": Columna("Hoja de asignaturas que se usó. NULL si no vino."),
        "replicas": Columna("R de la predicción. NULL si no hay predicción.", "réplicas de la simulación"),
        "horas_por_bloque": Columna("Horas que vale un bloque. NULL si no se fijó.", "horas por bloque"),
    }),
    "parametros": Vista("Con qué configuración y parámetros se calculó cada carga.", {
        "periodo": _PERIODO,
        "grupo": Columna("configuracion o prediccion."),
        "clave": Columna("Nombre del parámetro, como «SEMILLA» o «INGRESOS.ICI»."),
        "valor": Columna("Su valor, como texto."),
    }),
    "bloques": Vista("Los bloques que tiene la grilla del periodo.", {
        "periodo": _PERIODO,
        "bloque": _BLOQUE,
        "etiqueta": Columna("Como se muestra: «Lu 1 - 2»."),
        "dia": Columna("Lu, Ma, Mi, Ju o Vi."),
        "protegido": Columna("Si es clave protegida: ahí no deben ir clases.", SI_NO),
    }),
    "salas": Vista("Las salas de la grilla. Una réplica es una copia de otra sala, no una sala de verdad.", {
        "periodo": _PERIODO,
        "columna": _COLUMNA,
        "nombre": Columna("Como viene en la planilla. Puede repetirse."),
        "nombre_visible": Columna("El que muestra la app: numerado si se repite."),
        "nombre_busqueda": Columna("En mayúsculas y con espacios simples, para buscar."),
        "capacidad": Columna("NULL si no se conoce.", "alumnos"),
        "genesis": Columna("Si es una sala Génesis.", SI_NO),
        "tipo_de_sala": Columna("Si es un tipo de sala y no una sala concreta.", SI_NO),
        "replica_de": Columna("Columna de la sala real, si es una réplica. NULL si no lo es.", IDENTIFICADOR),
    }),
    "mallas": Vista("Los códigos de malla y su carrera. Para agrupar por carrera, usa carrera y no malla.", {
        "periodo": _PERIODO,
        "malla": _MALLA,
        "carrera": Columna("Carrera a la que pertenece: ICI_ es de ICI."),
    }),
    "asignaturas": Vista("Las asignaturas que nombra la carga.", {
        "periodo": _PERIODO,
        "asignatura": _ASIGNATURA,
        "nombre": Columna("Nombre. NULL si no se conoce."),
        "semestre_malla": Columna("Semestre de la malla, como texto. NULL si no se conoce."),
        "tipo": Columna("Tipo según la planilla, como «NORMAL» o «PRESTACION»."),
        "en_lista": Columna("Si está en la lista de asignaturas del semestre.", SI_NO),
    }),
    "asignatura_mallas": Vista("Las carreras que la planilla declara para cada asignatura.", {
        "periodo": _PERIODO,
        "asignatura": _ASIGNATURA,
        "malla": _MALLA,
    }),
    "paralelos": Vista("Los paralelos del periodo.", {
        "periodo": _PERIODO,
        "paralelo": _PARALELO,
        "asignatura": _ASIGNATURA,
        "numero": Columna("Número como se muestra: «1», «100»."),
        "de_servicio": Columna("Si es de servicio.", SI_NO),
        "en_horario": Columna("Si tiene clases en la grilla.", SI_NO),
    }),
    "profesores": Vista("Los profesores del periodo. Dos personas con el mismo nombre quedan juntas.", {
        "periodo": _PERIODO,
        "profesor": _PROFESOR,
        "nombre": Columna("Nombre como se escribió la primera vez."),
        "tipo": Columna("PLANTA o AGREGADO. NULL si no se conoce."),
    }),
    "profesor_siglas": Vista("Las siglas de cada profesor. Puede tener más de una.", {
        "periodo": _PERIODO,
        "sigla": Columna("Sigla del profesor."),
        "profesor": _PROFESOR,
    }),
    "celdas": Vista("Todo lo que ocupa una sala en un bloque. Una sala sin fila aquí está libre.", {
        "periodo": _PERIODO,
        "bloque": _BLOQUE,
        "columna": _COLUMNA,
        "tipo": Columna("clase, reserva, fuera_de_listas, invalida u otra."),
    }),
    "clases": Vista("Las clases del horario, una por bloque y sala.", {
        "periodo": _PERIODO,
        "bloque": _BLOQUE,
        "columna": _COLUMNA,
        "paralelo": _PARALELO,
        "actividad": _ACTIVIDAD,
        "replica": Columna("Si es la copia de la clase de la sala real: no se cuenta de nuevo.", SI_NO),
        "pide_a3": Columna("Si se hace en la sala A3 y no en esta.", SI_NO),
    }),
    "clase_profesores": Vista("Quién dicta cada clase. Con esta vista se cuentan los bloques de un profesor; las "
                              "ayudantías y las réplicas no están.", {
        "periodo": _PERIODO,
        "bloque": _BLOQUE,
        "columna": _COLUMNA,
        "profesor": _PROFESOR,
    }),
    "actividad_profesores": Vista("Los profesores de cada actividad de un paralelo. No sirve para contar bloques.", {
        "periodo": _PERIODO,
        "paralelo": _PARALELO,
        "actividad": _ACTIVIDAD,
        "profesor": _PROFESOR,
        "origen": Columna("deducida (de la celda), hoja (ProfesoresPorActividad) o editada (en la app)."),
    }),
    "prediccion_asignaturas": Vista("La predicción de cada asignatura. Sin filas si no hubo predicción.", {
        "periodo": _PERIODO,
        "asignatura": _ASIGNATURA,
        "sin_homologar": Columna("Alumnos que la toman con su propia sigla.", POR_REPLICA),
        "homologando": Columna("Alumnos que la toman en reemplazo de otra. Se suma a sin_homologar.", POR_REPLICA),
        "reprueban": Columna("Alumnos que la reprueban.", POR_REPLICA),
        "maximo_real": Columna("Alumnos que podrían tomarla.", "alumnos reales: nunca se dividió por R"),
    }),
    "prediccion_mallas": Vista("La predicción de cada asignatura, por malla.", {
        "periodo": _PERIODO,
        "asignatura": _ASIGNATURA,
        "malla": _MALLA,
        "semestre_malla": Columna("Semestre de la asignatura en esa malla.", "número de semestre: no se suma"),
        "alumnos": Columna("Alumnos de esa malla que la toman.", POR_REPLICA),
    }),
    "prediccion_paralelos": Vista("La predicción de cada paralelo del horario. Sin fila si su asignatura no se predijo.", {
        "periodo": _PERIODO,
        "paralelo": _PARALELO,
        "alumnos": Columna("Alumnos del paralelo. 0 si la predicción no le asignó a nadie.", POR_REPLICA),
    }),
    # Sesión BD2. Esto sale del servidor (va a la IA): ningún RUT ni promedio, tampoco inventado.
    "alumnos_cargas": Vista("Los periodos que tienen alumnos cargados. Pueden no ser los mismos que los de cargas.", {
        "periodo": _PERIODO_CURSADO,
        "cargada": Columna("Cuándo se cargaron (UTC)."),
        "huella_archivo": Columna("sha256 del archivo cargado."),
    }),
    "alumnos": Vista("Los alumnos de cada periodo, una fila por alumno. Ninguna columna dice si un alumno egresó.", {
        "periodo": _PERIODO_CURSADO,
        "alumno": _ALUMNO,
        "rut": Columna("RUT, sin puntos, con guion y con K mayúscula. Une a la misma persona entre periodos. NULL si "
                       "venía vacío o mal escrito."),
        "malla": Columna("Código de su malla, como «ICI_». NULL si no se reconoció la carrera."),
        "carrera": Columna("Su carrera: ICI_ es de ICI. NULL si no se reconoció."),
        "anio_ingreso": Columna("Año en que ingresó. NULL si no se conoce.", "año: no se suma"),
        "promedio_ponderado": Columna("Promedio ponderado. Los mejores alumnos se comparan dentro de cada carrera y año de "
                                      "ingreso. NULL si no se conoce.", "nota"),
        "opt_faltantes": Columna("Optativos que le faltan, contando los que cursa ahora.", "optativos"),
    }),
    "alumno_cursa": Vista("Lo que cursa cada alumno en el periodo. Puede traer dos paralelos de la misma asignatura: "
                          "cuenta alumnos distintos.", {
        "periodo": _PERIODO_CURSADO,
        "alumno": _ALUMNO,
        "orden": Columna("Posición en la lista del alumno, desde 1.", IDENTIFICADOR),
        "asignatura": Columna("Sigla de la asignatura, como «AAA1001». Un optativo empieza con OII."),
        "paralelo": Columna("Id del paralelo, como «AAA1001-01». NULL si el archivo no lo decía."),
    }),
    "alumno_no_aprobadas": Vista("Las asignaturas de su malla que cada alumno no ha aprobado. Puede incluir las que cursa.", {
        "periodo": _PERIODO_CURSADO,
        "alumno": _ALUMNO,
        "asignatura": _ASIGNATURA,
    }),
}
