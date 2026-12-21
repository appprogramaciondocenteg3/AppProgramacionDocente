"""Lo que la API agrega a los datos del motor para la interfaz: el número real del paralelo, los
nombres de las salas y los campos que pidió la 16b. specs/escenario-consultas/SPEC.md.

Nada de aquí modifica los dicts del escenario: todo sale en copias.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.escenarios.modelo import Escenario
from motor.cambios import estudiantes_de_celda, nombres_salas
from motor.catalogo import Normalizacion, columnas_replica, ids_bloques, normalizacion_de, salas, texto
from motor.catalogo.grilla import celda, fila_de
from motor.diagnosticos import (
    diagnostico_reparto, directorio_por_nombre, entradas_con_profesores, es_a3, siglas_por_tipo, texto_paralelo,
    tipo_profesor,
)
from motor.formato import orden_utf16_js
from motor.recursos import lista_profesores, nombre_comparable, puede_en_bloque, sigla_de_profesor


def numero_real(paralelo: str, normalizacion: Normalizacion) -> str:
    """«IER010-100» → «100», «AAA1001-01» → «1» (equipo, 2026-12-15). El motor da las dos últimas cifras."""
    return texto_paralelo(paralelo, normalizacion=normalizacion)[len(normalizacion.curso(paralelo)) + 1:]


def resumen_visible(resumen: Mapping[str, Any], normalizacion: Normalizacion) -> dict[str, Any]:
    """El resumen del motor con el número real y sin ``servicio``, que siempre es ``False``."""
    peores = [{**x, "paralelos": [{**p, "numero": numero_real(p["paralelo"], normalizacion)} for p in x["paralelos"]]}
              for x in resumen["peores"]]
    choques = [{k: v for k, v in c.items() if k != "servicio"} for c in resumen["choquesTop"]]
    return {**resumen, "peores": peores, "choquesTop": choques}


def reparto_visible(reparto: Mapping[str, Any] | None, ctx: Mapping[str, Any]
                    ) -> tuple[dict[str, Any] | None, dict[str, str]]:
    """El reparto con el número real y la frase de cada paralelo, que también lo cita."""
    if reparto is None:
        return None, {}
    norm = normalizacion_de(ctx["catalogo"])
    visible = {**reparto, "filas": [{**f, "numero": numero_real(f["paralelo"], norm)} for f in reparto["filas"]]}
    return visible, {f["paralelo"]: diagnostico_reparto(visible, f["paralelo"], ctx["replicas"], ctx["busquedaLocal"])
                     for f in visible["filas"]}


def nombres_visibles(escenario: Escenario) -> dict[int, str]:
    """``{columna: nombre}`` (desde 0), numerado si se repite. Con una sala llamada como una palabra
    de JS, que el motor no numera, los nombres tal cual: el escenario se tiene que poder leer.
    Salen de la grilla importada, aunque se haya editado."""
    try:
        return nombres_salas(escenario.datos["horarios"])
    except NotImplementedError:
        return {s["columna"] - 1: s["nombre"] for s in escenario.datos["salas"]}


def _entradas(escenario: Escenario, nombres: Mapping[int, str]) -> list[dict[str, Any]]:
    grilla = escenario.grilla
    reales = columnas_replica(grilla, escenario.config_motor)["replica"]
    salida = []
    for e in entradas_con_profesores(escenario.catalogo, escenario.recursos):
        pide_a3 = es_a3(grilla, e)
        salida.append({**e, "texto": texto(celda(fila_de(grilla, e["fila"]), e["columna"])), "pideA3": pide_a3,
                       "salaVisible": "A3★" if pide_a3 else nombres.get(e["columna"], e["sala"]),
                       "columnaReal": reales.get(e["columna"]) if e["replica"] else None,
                       "profesores": list(e.get("profesores") or []),
                       "est": estudiantes_de_celda(fila_de(grilla, e["fila"]), e["columna"])})
    return salida


def _asignaturas(escenario: Escenario) -> list[dict[str, Any]]:
    """Las que tienen clases y las de la lista del semestre."""
    cfg = escenario.config_motor
    siglas = {*escenario.catalogo["asignaturas"], *(cfg.get("asignaturasSemestre") or [])}

    def de(clave: str, sigla: str) -> str:
        return texto((cfg.get(clave) or {}).get(sigla))

    return [{"asignatura": s, "nombre": de("nombresAsignaturas", s), "semestre": de("semestresAsignaturas", s),
             "carreras": list((cfg.get("carrerasAsignaturas") or {}).get(s) or []), "tipo": de("tiposAsignaturas", s)}
            for s in sorted(siglas, key=orden_utf16_js)]


def _salas(escenario: Escenario, nombres: Mapping[int, str]) -> list[dict[str, Any]]:
    """Las salas importadas con ``nombreVisible`` y, desde la 13e, ``genesis`` (la marca de la fila 1
    de la grilla importada) y ``replicaDe`` (la columna, desde 1, de la sala real de una réplica)."""
    genesis = {s["columna"]: s["genesis"]
               for s in salas(escenario.datos["horarios"], escenario.catalogo["columnasDeSala"])}
    reales = columnas_replica(escenario.grilla, escenario.config_motor)["replica"]
    return [{**s, "nombreVisible": nombres.get(s["columna"] - 1, s["nombre"]),
             "genesis": bool(genesis.get(s["columna"] - 1)),
             "replicaDe": reales[s["columna"] - 1] + 1 if s["columna"] - 1 in reales else None}
            for s in escenario.datos["salas"]]


def _profesores(escenario: Escenario) -> list[dict[str, Any]]:
    """La tabla sigla/profesor con, desde la 13e, ``tipo`` (``tipoProfesor``: PLANTA, AGREGADO o
    «») y ``noPuede``: los bloques de la grilla donde no está disponible (``[]`` sin columnas de
    disponibilidad)."""
    rec = escenario.recursos
    directorio = directorio_por_nombre(escenario.datos.get("directorio"))
    siglas = siglas_por_tipo(escenario.grilla)
    bloques = sorted(b for b in rec["disponibilidad"] if isinstance(b, int))
    return [{**p, "tipo": tipo_profesor(p["nombre"], directorio, rec, siglas),
             "noPuede": [b for b in bloques if puede_en_bloque(rec, p["nombre"], b) is False]}
            for p in lista_profesores(rec)]


def _sin_sigla(escenario: Escenario, entradas: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Quienes dictan alguna clase (``entradas[].profesores``, sin réplicas) y no están en la tabla
    sigla/profesor, con su ``tipo`` (``tipoProfesor``: del DIRECTORIO por nombre). Uno por nombre
    comparable, con el nombre de su primera clase, ordenados como ``lista_profesores``. Sesión 13h."""
    rec = escenario.recursos
    directorio = directorio_por_nombre(escenario.datos.get("directorio"))
    siglas = siglas_por_tipo(escenario.grilla)
    vistos: dict[str, str] = {}
    for e in entradas:
        if e["replica"]:
            continue
        for n in e["profesores"]:
            clave = nombre_comparable(n)
            if clave and clave not in vistos and not sigla_de_profesor(rec, n):
                vistos[clave] = n
    filas = [{"nombre": n, "tipo": tipo_profesor(n, directorio, rec, siglas)} for n in vistos.values()]
    return sorted(filas, key=lambda p: orden_utf16_js(p["nombre"]))


def campos_interfaz(escenario: Escenario) -> dict[str, Any]:
    """``{entradas, salas, asignaturas, profesores, bloquesProtegidos}`` con los campos nuevos, y desde la
    13h ``profesoresSinSigla``."""
    nombres = nombres_visibles(escenario)
    entradas = _entradas(escenario, nombres)
    return {
        "entradas": entradas,
        "salas": _salas(escenario, nombres),
        "asignaturas": _asignaturas(escenario),
        "profesores": _profesores(escenario),
        "bloquesProtegidos": list(ids_bloques(escenario.config_motor.get("bloquesProtegidos"))),
        "profesoresSinSigla": _sin_sigla(escenario, entradas),
    }
