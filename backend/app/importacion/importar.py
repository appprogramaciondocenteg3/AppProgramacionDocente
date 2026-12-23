"""Importación de la planilla como XLSX: une la lectura de las hojas y arma el informe.

Entrada: los bytes del archivo y ``siglas_con_guion`` (E2: configuración del escenario; aquí,
un parámetro). Salida: el informe (siempre) y los datos limpios (``None`` si un error bloquea).
No construye el catálogo: eso lo hace la 13b con el modo de la RC1b. specs/importacion/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.importacion import aprobacion as g
from app.importacion.hojas import leer_alumnos, leer_aprobacion, leer_directorio, leer_mallas, leer_profesores_por_actividad
from app.importacion.horarios import HOJA as HOJA_HORARIOS
from app.importacion.horarios import leer_horarios, revisar_encabezados
from app.importacion.informe import Informe
from app.importacion.libro import ArchivoDemasiadoGrande, ArchivoIlegible, Matriz, abrir_libro
from app.importacion.listas import (
    PARALELOS_ANIO, completar_con_cursos, elegir_hoja_asignaturas, leer_asignaturas, leer_cursos, listas_vacias,
)
from motor.catalogo import SIGLAS_CON_GUION, leer_paralelo
from motor.config import config_por_defecto
from motor.diagnosticos import horas_de_mallas

OBLIGATORIAS = (HOJA_HORARIOS, "MALLAS", "ALUMNOS")
OPCIONALES = ("CursosYProfes", "DIRECTORIO", "ProfesoresPorActividad", "AprobacionAnterior")


@dataclass
class DatosImportados:
    horarios: Matriz
    mallas: Matriz
    alumnos: Matriz
    asignaturas: Matriz | None
    hoja_asignaturas: str
    cursos: Matriz | None
    directorio: list[dict[str, str]] | None
    profesores_por_actividad: list[dict[str, Any]] | None
    clases: list[dict[str, Any]]
    servicio: list[str]
    listas: dict[str, Any]
    salas: list[dict[str, Any]]
    bloques: list[int]
    reservas: int
    siglas_con_guion: tuple[str, ...]
    aprobacion: dict[str, Any] | None = None


@dataclass
class ResultadoImportacion:
    informe: Informe
    datos: DatosImportados | None = None
    resumen: dict[str, int] = field(default_factory=dict)
    huella: str | None = None  # sha256 del archivo; la pone la API, que tiene los bytes (Sesión BD1)


def _clave_hoja(nombre: str) -> str:
    return nombre.strip().casefold()


def importar_xlsx(contenido: bytes, siglas_con_guion: Sequence[str] = SIGLAS_CON_GUION,
                  salas_replica: Mapping[str, str] | None = None) -> ResultadoImportacion:
    """Lee el XLSX de la planilla y devuelve el informe y, si nada bloquea, los datos limpios.

    ``salas_replica`` es el par de salas réplica de la configuración (por defecto, el de
    ``config_por_defecto()``).
    """
    informe = Informe()
    siglas = tuple(siglas_con_guion)
    try:
        leer_paralelo("", siglas)  # valida la lista (BASE-SUFIJO) antes de abrir el archivo
    except ValueError as e:
        informe.error("siglas_con_guion_invalida", "", "", f"Lista de siglas con guion inválida: {e}.")
        return ResultadoImportacion(informe)
    replica = dict(salas_replica if salas_replica is not None else config_por_defecto()["salasReplica"])

    elegidas: dict[str, str] = {}

    def elegir(nombres: list[str]) -> set[str]:
        por_clave = {}
        for n in nombres:
            por_clave.setdefault(_clave_hoja(n), n)
        for buscada in OBLIGATORIAS + OPCIONALES:
            if _clave_hoja(buscada) in por_clave:
                elegidas[buscada] = por_clave[_clave_hoja(buscada)]
        asig = elegir_hoja_asignaturas(nombres)
        if asig:
            elegidas["Asignaturas"] = asig
        return set(elegidas.values())

    try:
        nombres, hojas = abrir_libro(contenido, elegir)
    except ArchivoDemasiadoGrande as e:
        informe.error("archivo_demasiado_grande", str(e), "", "La planilla tiene demasiadas celdas para importarla.")
        return ResultadoImportacion(informe)
    except ArchivoIlegible:
        informe.error("archivo_ilegible", "", "", "El archivo no es un XLSX que se pueda leer.")
        return ResultadoImportacion(informe)
    informe.hojas_no_leidas = [n for n in nombres if n not in set(elegidas.values())]

    for h in OBLIGATORIAS:
        if h not in elegidas:
            informe.error("hoja_faltante", h, "", f"Falta la hoja obligatoria «{h}».")
    if informe.errores:
        return ResultadoImportacion(informe)

    def datos_de(h: str) -> Matriz:
        return hojas[elegidas[h]]

    # Encabezados obligatorios de todas las hojas antes de leer filas: así se ven todos juntos.
    revisar_encabezados(datos_de(HOJA_HORARIOS), informe)
    mallas = leer_mallas(datos_de("MALLAS"), informe, elegidas["MALLAS"])
    alumnos = leer_alumnos(datos_de("ALUMNOS"), informe, elegidas["ALUMNOS"])
    asignaturas = None
    listas = listas_vacias()
    if "Asignaturas" in elegidas:
        leido = leer_asignaturas(datos_de("Asignaturas"), informe, elegidas["Asignaturas"])
        if leido:
            asignaturas, listas = leido
    else:
        informe.avisar("advertencia", "sin_hoja", "Asignaturas", "",
                       "No hay hoja «Asignaturas⟨año⟩-⟨n⟩»: no se filtran las asignaturas del semestre.")
    cursos = None
    if "CursosYProfes" in elegidas:
        leido_c = leer_cursos(datos_de("CursosYProfes"), informe, siglas, elegidas["CursosYProfes"])
        if leido_c:
            cursos, filas_cursos = leido_c
            completar_con_cursos(listas, filas_cursos, asignaturas is not None)
    else:
        informe.avisar("advertencia", "sin_hoja", "CursosYProfes", "",
                       "No hay hoja «CursosYProfes»: no se filtran los paralelos del semestre.")
    if informe.errores:
        return ResultadoImportacion(informe)

    assert mallas is not None and alumnos is not None
    listas["horas"] = horas_de_mallas(mallas)
    horarios = leer_horarios(datos_de(HOJA_HORARIOS), informe, siglas, replica, listas["horas"])
    _fuera_de_listas(horarios.clases, listas, informe)

    directorio = leer_directorio(datos_de("DIRECTORIO"), informe, elegidas["DIRECTORIO"]) \
        if "DIRECTORIO" in elegidas else None
    ppa = None
    if "ProfesoresPorActividad" in elegidas:
        ppa = leer_profesores_por_actividad(datos_de("ProfesoresPorActividad"), informe, siglas,
                                            elegidas["ProfesoresPorActividad"])
        _sin_clases(ppa or [], horarios.clases, elegidas["ProfesoresPorActividad"], informe)
    resultado_g = None
    if "AprobacionAnterior" in elegidas:
        leido_g = leer_aprobacion(datos_de("AprobacionAnterior"), informe, elegidas["AprobacionAnterior"])
        if leido_g is not None:
            resultado_g = _aplicar_g(leido_g, mallas, asignaturas, elegidas, informe)
    if informe.errores:
        return ResultadoImportacion(informe)

    datos = DatosImportados(
        horarios=horarios.grilla, mallas=mallas, alumnos=alumnos, asignaturas=asignaturas,
        hoja_asignaturas=elegidas.get("Asignaturas", ""), cursos=cursos, directorio=directorio,
        profesores_por_actividad=ppa, clases=horarios.clases, servicio=horarios.servicio, listas=listas,
        salas=horarios.salas, bloques=horarios.bloques, reservas=horarios.reservas, siglas_con_guion=siglas,
        aprobacion=resultado_g,
    )
    informe.aprobacion = resultado_g
    return ResultadoImportacion(informe, datos, _resumen(datos))


def _fuera_de_listas(clases: list[dict[str, Any]], listas: Mapping[str, Any], informe: Informe) -> None:
    """Advertencia (R-CAT-02): asignatura fuera de la hoja de asignaturas o paralelo fuera de
    CursosYProfes. Una por asignatura o paralelo, en su primera clase. Las listas vacías no filtran."""
    asignaturas, paralelos = set(listas["asignaturas"]), set(listas["paralelos"])
    avisadas: set[str] = set()
    for cl in clases:
        if cl["replica"]:
            continue
        if asignaturas and cl["asignatura"] not in asignaturas and cl["asignatura"] not in avisadas:
            avisadas.add(cl["asignatura"])
            informe.avisar("advertencia", "fuera_de_listas", HOJA_HORARIOS, cl["celda"],
                           f"La asignatura {cl['asignatura']} no está en la hoja de asignaturas del semestre: "
                           "sus clases quedan fuera de la simulación.", cl["texto"])
        elif paralelos and cl["paralelo"] not in paralelos and cl["paralelo"] not in avisadas:
            avisadas.add(cl["paralelo"])
            informe.avisar("advertencia", "fuera_de_listas", HOJA_HORARIOS, cl["celda"],
                           f"El paralelo {cl['paralelo']} no está en CursosYProfes: queda fuera de la simulación.",
                           cl["texto"])


def _sin_clases(ppa: list[dict[str, Any]], clases: list[dict[str, Any]], hoja: str, informe: Informe) -> None:
    con_clases = {cl["paralelo"] for cl in clases}
    avisados: set[str] = set()
    for fila in ppa:
        if fila["paralelo"] not in con_clases and fila["paralelo"] not in avisados:
            avisados.add(fila["paralelo"])
            informe.avisar("advertencia", "paralelo_sin_clases", hoja, fila["celda"],
                           f"El paralelo {fila['paralelo']} no tiene clases cargadas en HorariosYSalas.",
                           fila["paralelo"])


def _aplicar_g(leido: tuple[dict[str, list[float]], dict[str, int]], mallas: Matriz, asignaturas: Matriz | None,
               elegidas: Mapping[str, str], informe: Informe) -> dict[str, Any]:
    """Componente G sobre las copias importadas; los cambios quedan en el informe."""
    aprob, paralelos = leido
    r = g.calcular_prob_aprobacion(mallas, aprob)  # MALLAS ya tiene las 4 columnas que pide
    g.aplicar_columna(mallas, r["col"], r["columna"])
    salida: dict[str, Any] = {"probAprob": {"cambios": r["cambios"], "sinDato": r["sinDato"]}, "paralelos": None}
    hoja_g = elegidas["AprobacionAnterior"]
    if asignaturas is None:
        informe.avisar("advertencia", "sin_hoja", hoja_g, "",
                       "No hay hoja de asignaturas: los paralelos del semestre anterior no se escriben.")
        return salida
    try:
        p = g.calcular_paralelos(asignaturas, paralelos, titulo=PARALELOS_ANIO.pattern)
    except ValueError:
        informe.avisar("advertencia", "encabezado_faltante", elegidas["Asignaturas"], "",
                       "La hoja de asignaturas no tiene la columna «Paralelos ⟨año⟩»: "
                       "los paralelos del semestre anterior no se escriben.")
        return salida
    g.aplicar_columna(asignaturas, p["col"], p["columna"])
    salida["paralelos"] = {"titulo": p["titulo"], "conDato": p["conDato"], "cambios": p["cambios"],
                           "sinDato": p["sinDato"]}
    return salida


def _resumen(datos: DatosImportados) -> dict[str, int]:
    return {
        "bloques": len(datos.bloques),
        "salas": len(datos.salas),
        "clases": len(datos.clases),
        "paralelos": len({cl["paralelo"] for cl in datos.clases}),
        "asignaturas": len({cl["asignatura"] for cl in datos.clases}),
        "servicio": len(datos.servicio),
        "reservas": datos.reservas,
        "filasMallas": len(datos.mallas) - 1,
        "filasAlumnos": len(datos.alumnos) - 1,
    }
