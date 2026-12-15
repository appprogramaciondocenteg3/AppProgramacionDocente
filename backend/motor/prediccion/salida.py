"""Salida de la predicción: las N réplicas, A:B, totales, matriz y la entrega a la fotografía.

El original escribe la hoja PREDICCION; aquí se devuelven los mismos valores como datos
(specs/prediccion-salida). Limpiar, mostrar u ocultar filas y columnas, los bordes, los
``toast`` y el lock no se migran.

Origen: Prediccion.gs › ejecutarPrediccion_ (l. 105-195), escribirAsignaciones_ (l. 534) y
escribirResumen_ (l. 545).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, MutableMapping, Sequence
from typing import Any

from motor.azar import mulberry32
from motor.formato import numero_js, redondear_js
from motor.objeto_js import PROTOTIPO, igual_estricto, ordenar_claves
from motor.prediccion.incompatibles import Incompatibles, preparar_incompatibles
from motor.prediccion.lectura import leer_alumnos, leer_mallas
from motor.prediccion.parametros import cargar_parametros
from motor.prediccion.simulacion import Tomados, contar_max_real, simular_replica
from motor.prediccion.textos import dividir_js, texto_ausentes, texto_incompatibles, texto_resumen

# Encabezado de la matriz que recibe la fotografía (la hoja antigua no lo escribía) [PROP].
ENCABEZADO_PREDICCION = ["alumno", "asignaturas"]

# Filas 1 y 2 de G:K en la hoja PREDICCION.
ENCABEZADO_TOTALES = [["Malla", "Total sin HOM", "HOM", "max_real", "Reprueban"],
                      ["prom.", "prom.", "prom.", "alumnos", "prom."]]


def _ingresos(parametros: Mapping[str, Any]) -> list[tuple[str, float]]:
    """``Math.max(0, Math.round(Number(INGRESOS[c]) || 0))`` por carrera, en el orden de JS."""
    salida = []
    for carrera, valor in ordenar_claves(parametros["INGRESOS"]).items():
        n = numero_js(valor)
        salida.append((carrera, max(0.0, redondear_js(0.0 if n != n else n))))
    return salida


def sumar_ingresos_max_real(max_real: MutableMapping[str, Any], mallas: Mapping[str, Any],
                            parametros: Mapping[str, Any]) -> None:
    """Suma los ingresos de primer año a ``max_real`` (en el sitio): sus ramos de 1.er semestre
    que no son optativos ni HOM.

    Origen: Prediccion.gs › ejecutarPrediccion_ (l. 122-130)
    """
    for carrera, n in _ingresos(parametros):
        if not n:
            continue
        if carrera not in mallas:
            if carrera in PROTOTIPO:  # mallas["constructor"] es una función: for…of falla en JS
                raise TypeError(f"mallas[{carrera!r}] is not iterable")
            continue
        for clave, ramo in mallas[carrera].items():
            if not igual_estricto(ramo["semestre"], 1) or clave.startswith("OPT_") or ramo["alternativas"]:
                continue
            max_real[clave] = (max_real.get(clave) or 0) + n


def ejecutar_replicas(alumnos: list[MutableMapping[str, Any]], lectura: Mapping[str, Any],
                      parametros: Mapping[str, Any], inc: Incompatibles
                      ) -> tuple[list[Tomados], list[str | None], dict[str, int]]:
    """Las ``N_SIMULACIONES`` réplicas con un solo generador ``mulberry32(SEMILLA)``.

    Devuelve las filas (réplica tras réplica: alumnos y luego ingresos), la malla de cada
    fila y las claves ausentes. ``alumnos`` debe venir de una lectura nueva: la simulación
    guarda ``nivel`` en cada alumno (revisión de la 14a). Un ``N_SIMULACIONES`` guardado
    como texto se compara como en JS (``s < "3"``).

    Origen: Prediccion.gs › ejecutarPrediccion_ (l. 133-154)
    """
    rnd = mulberry32(parametros["SEMILLA"])
    filas: list[Tomados] = []
    carreras: list[str | None] = []
    ausentes: dict[str, int] = {}
    n = numero_js(parametros["N_SIMULACIONES"])
    s = 0
    while s < n:
        f, c = simular_replica(alumnos, lectura, parametros, inc, rnd, ausentes)
        filas.extend(f)
        carreras.extend(c)
        s += 1
    return filas, carreras, ausentes


def filas_asignaciones(filas: Sequence[Tomados]) -> list[list[Any]]:
    """PREDICCION!A:B: ``[correlativo, "sigla, sigla…"]`` por alumno simulado.

    Origen: Prediccion.gs › escribirAsignaciones_
    """
    return [[i + 1, ", ".join(f.siglas)] for i, f in enumerate(filas)]


def matriz_prediccion(asignaciones: Iterable[Sequence[Any]]) -> list[list[Any]]:
    """Entrada de ``fotografia.cursos_por_alumno``: encabezado y las filas A:B.

    Reemplaza a ``pfLeerPrediccion_`` (que leía la hoja hasta ``getLastRow()``): solo
    entrega A:B, sin las filas vacías que la matriz agregaba en una hoja chica
    (specs/prediccion-salida, «Filas fantasma»).
    """
    return [list(ENCABEZADO_PREDICCION)] + [list(f) for f in asignaciones]


def resumen_matriz(filas: Sequence[Tomados], carreras_fila: Sequence[str | None],
                   etiquetas: Sequence[Mapping[str, Any]], max_real: Mapping[str, Any],
                   n_simulaciones: object) -> dict[str, Any]:
    """Totales G:K y matriz de co-ocurrencia, como datos.

    Cada fila de la matriz es (malla, asignatura) y cuenta solo a los alumnos de esa
    malla; las columnas cuentan a cualquiera. Los totales son ``[malla, total sin HOM,
    HOM, max_real, reprueban]``, todos por réplica salvo ``max_real``.

    Origen: Prediccion.gs › escribirResumen_ (sin limpiar, mostrar, ocultar ni bordes)
    """
    etiq_col = [e["clave"] for e in etiquetas]
    interesa = set(etiq_col)
    filas_de = {f"{e['carrera']}|{e['clave']}" for e in etiquetas}
    total_sigla: dict[str, int] = {}
    total_hom: dict[str, int] = {}
    reprueban: dict[str, int] = {}
    for f in filas:
        for k in f.reprobados or []:
            reprueban[k] = reprueban.get(k, 0) + 1
    total_malla: dict[str, int] = {}
    juntos: dict[str, int] = {}
    for s, fila in enumerate(filas):
        car = "null" if carreras_fila[s] is None else carreras_fila[s]
        r = [x for x in fila.siglas if x in interesa]
        for i, x in enumerate(r):
            via = total_hom if fila.via_hom and x in fila.via_hom else total_sigla
            via[x] = via.get(x, 0) + 1
            fk = f"{car}|{x}"
            if fk not in filas_de:
                continue
            total_malla[fk] = total_malla.get(fk, 0) + 1
            for j, y in enumerate(r):
                if i != j:
                    k = f"{fk}|{y}"
                    juntos[k] = juntos.get(k, 0) + 1

    n = numero_js(n_simulaciones)
    totales: list[list[Any]] = []
    matriz: list[list[Any]] = []
    for e in etiquetas:
        fk = f"{e['carrera']}|{e['clave']}"
        t = total_malla.get(fk, 0)
        totales.append([dividir_js(t, n), dividir_js(total_sigla.get(e["clave"], 0), n),
                        dividir_js(total_hom.get(e["clave"], 0), n), max_real.get(e["clave"]) or 0,
                        dividir_js(reprueban.get(e["clave"], 0), n)])
        matriz.append([0 if t == 0 else 1 if b == e["clave"] else juntos.get(f"{fk}|{b}", 0) / t
                       for b in etiq_col])
    return {"encabezado": [list(x) for x in ENCABEZADO_TOTALES], "totales": totales, "matriz": matriz,
            "nFilas": len(etiquetas), "nCols": len(etiq_col)}


def _replicas(n_simulaciones: object) -> float | int:
    n = numero_js(n_simulaciones)
    return int(n) if n.is_integer() else n


def generar_prediccion(mallas: Sequence[Sequence[Any]], alumnos: Sequence[Sequence[Any]],
                       grilla: Sequence[Sequence[Any]] | None, guardados: object, *,
                       segundos: object = 0, incompat_activo: bool = True,
                       solo_servicio: bool = True, extra: Iterable[Sequence[str]] = ()) -> dict[str, Any]:
    """Corrida completa: lo que ``ejecutarPrediccion_`` escribe en PREDICCION y su resumen.

    ``mallas``, ``alumnos`` y ``grilla`` son las filas de MALLAS, ALUMNOS y HorariosYSalas
    (fila 0 = encabezados); se leen en cada corrida, como el original relee las hojas.
    ``guardados`` es lo que da ``JSON.parse`` de los parámetros guardados (validados antes
    con ``validar_parametros``). ``segundos`` lo mide quien llama. Devuelve
    ``asignaciones`` (A:B), ``replicas`` (R, V-11), ``semilla``, ``etiquetas``,
    ``resumen`` (encabezado, totales, matriz), ``texto``, ``registro`` (la línea del
    ``Logger`` o ``None``) y ``maxReal`` (con los ingresos). Sin filas simuladas lanza
    ``ValueError``: el original falla al escribir A:B (rango de 0 filas en Sheets).

    Origen: Prediccion.gs › ejecutarPrediccion_ (sin el lock, los toast ni la escritura)
    """
    parametros = cargar_parametros(guardados)
    lectura = leer_mallas(mallas, parametros)
    leidos = leer_alumnos(alumnos, lectura["mallas"])
    inc = preparar_incompatibles(grilla, incompat_activo, solo_servicio, extra)
    max_real = contar_max_real(lectura["mallas"], lectura["homolMap"], leidos["alumnos"])
    sumar_ingresos_max_real(max_real, lectura["mallas"], parametros)

    filas, carreras, ausentes = ejecutar_replicas(leidos["alumnos"], lectura, parametros, inc)
    if not filas:
        # escribirAsignaciones_ pide a Sheets un rango de 0 filas y la corrida falla: no hay
        # predicción (revisión de la 14b, H1). El mensaje es del motor [PROP].
        raise ValueError("La predicción no tiene filas: no hay alumnos simulados "
                         "(ALUMNOS sin alumnos, sin ingresos de primer año con malla o sin réplicas).")
    asignaciones = filas_asignaciones(filas)
    resumen = resumen_matriz(filas, carreras, lectura["etiquetas"], max_real, parametros["N_SIMULACIONES"])
    texto = texto_resumen(
        segundos=segundos, parametros=parametros, mallas=lectura["mallas"], alumnos=leidos,
        n_filas=len(filas), n_filas_matriz=resumen["nFilas"], n_cols_matriz=resumen["nCols"],
        alts_fuera=lectura["altsFuera"],
        incompatibles=texto_incompatibles(inc, parametros["N_SIMULACIONES"], activo=incompat_activo,
                                          solo_servicio=solo_servicio))
    return {
        "asignaciones": asignaciones,
        "replicas": _replicas(parametros["N_SIMULACIONES"]),
        "semilla": parametros["SEMILLA"],
        "etiquetas": [dict(e) for e in lectura["etiquetas"]],
        "resumen": resumen,
        "texto": texto,
        "registro": texto_ausentes(ausentes, parametros["N_SIMULACIONES"]),
        "maxReal": max_real,
    }
