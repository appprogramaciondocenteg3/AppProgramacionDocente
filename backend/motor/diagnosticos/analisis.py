"""El análisis de un paralelo en uno de sus bloques: lo que mostraba el panel.

Función pura de PF_Io (Sesión 13b2; specs/escenario-consultas/SPEC.md). Solo ensambla piezas
que ya tienen paridad; suyos son los textos de las advertencias. Está aquí y no en
``movimientos/`` porque usa ``diagnosticos`` (horas y reparto), que ya importa ``movimientos``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from motor.catalogo import ids_bloques, normalizacion_de, ocupacion_completa
from motor.constantes import etiqueta_bloque
from motor.diagnosticos.horas import compara_horas, horas_del_paralelo, texto_horas
from motor.diagnosticos.reparto import diagnostico_reparto, por_que_reparto
from motor.metricas import distribucion
from motor.movimientos import (bloques_del_paralelo, cambios_desde_foto, choques_por_bloque, conflictos_del_bloque,
                               sugerencias)
from motor.movimientos.estado import bloques_de
from motor.objeto_js import clave_js, igual_estricto, leer, verdadero
from motor.recursos import profesor_del_paralelo, profesores_de_clase, puede_en_bloque, sigla_de_profesor
from motor.resumen import armar_resumen

_LIMITE = 8


def _o_vacio(d: Mapping[str, Any], clave: str) -> Any:
    """``d.clave || {}``."""
    v = d.get(clave)
    return v if verdadero(v) else {}


def _sumar(lista: list[str], nombres: Any) -> None:
    for n in nombres:
        if n not in lista:
            lista.append(n)


def _de_hoy(recursos: Mapping[str, Any], paralelo: str, bloque: object, supuesto: str | None) -> list[str]:
    """Los profesores de las clases del paralelo en el bloque donde está hoy."""
    salida: list[str] = []
    taller = leer(_o_vacio(recursos, "conTaller"), clave_js(paralelo))
    for it in leer(recursos["entradasPorParalelo"], clave_js(paralelo)) or []:
        if not igual_estricto(it["bloque"], bloque):
            continue
        if supuesto is None:
            _sumar(salida, it.get("profesores") or [])
        else:
            _sumar(salida, profesores_de_clase(supuesto, it.get("actividad"), taller))
    return salida


def armar_analisis(ctx: Mapping[str, Any], paralelo: str, bloque_actual: int,
                   opciones: Mapping[str, Any] | None = None, *, destinos: bool = True) -> dict[str, Any]:
    """Choques, profesores, horas, reparto y destinos de ``paralelo`` en ``bloque_actual``.

    ``ctx``: el contexto de los movimientos con ``estado``, ``replicas``, ``busquedaLocal`` y
    ``bloquesFoto``, y opcional ``avisosForma`` (``catalogo.validar_columnas``), que abre las
    advertencias. ``opciones``: ``reubicar`` y ``profesorSupuesto`` (solo cuenta si el
    paralelo no tiene profesor y no es de servicio). Las cifras van en alumnos simulados,
    salvo ``resumenFoto`` y la frase del reparto, divididas por R. No modifica ``ctx``.

    ``destinos=False`` (Sesión 13e, specs/consultas-interfaz) no calcula las sugerencias, que son lo
    que más tarda: ``sugerencias`` es ``None``. Por defecto, el original.

    Origen: PF_Todo.gs › pfArmarAnalisis_ (``pfResumenDeContexto_`` sin la caché de Sheets)
    """
    op = opciones if verdadero(opciones) else {}
    assert op is not None
    estado, recursos = ctx["estado"], ctx.get("recursos")
    config, catalogo = _o_vacio(ctx, "config"), ctx["catalogo"]
    norm = normalizacion_de(catalogo)
    curso = norm.curso(paralelo)
    etiqueta = etiqueta_bloque(bloque_actual)
    total = estado["conCarga"]
    por_bloque = choques_por_bloque(ctx, paralelo)
    propios = por_bloque.get(bloque_actual) or {"choques": 0, "alumnos": 0}
    otros_bloques = [{"bloque": etiqueta_bloque(b), "idBloque": b, "alumnos": por_bloque[b]["alumnos"],
                      "choques": por_bloque[b]["choques"]}
                     for b in bloques_de(ctx["bloquesPorParalelo"], paralelo)
                     if not igual_estricto(b, bloque_actual) and b in por_bloque and por_bloque[b]["alumnos"]]

    prof = profesor_del_paralelo(recursos, paralelo)
    externo = norm.externo(paralelo)
    supuesto = op.get("profesorSupuesto")
    usa_supuesto = verdadero(supuesto) and prof["sinProfesor"] and not externo
    profesores = [supuesto] if usa_supuesto else prof["profesores"]

    advertencias = list(ctx.get("avisosForma") or [])
    if externo:
        advertencias.append("Curso de servicio: su bloque lo fija otra unidad. Se cuentan sus choques, "
                            "pero no se sugieren destinos.")
    elif prof["sinProfesor"] and not usa_supuesto:
        advertencias.append("Este paralelo no tiene profesor asignado en CursosYProfes: los destinos no "
                            "consideran su disponibilidad ni sus otros cursos. Elige quién lo dicta para revisarlo.")
    elif not verdadero(recursos) or not verdadero(recursos.get("tieneDisponibilidad")):
        advertencias.append("No encontré las columnas de disponibilidad: no se validó si el profesor puede venir.")
    if not externo and verdadero(ids_bloques(config.get("bloquesProtegidos")).get(bloque_actual)):
        advertencias.append(etiqueta + " es clave protegida de la Escuela: no deberían programarse clases aquí.")

    nota_profesor = ""
    if not externo and verdadero(recursos):
        for n in _de_hoy(recursos, paralelo, bloque_actual, supuesto if usa_supuesto else None):
            if puede_en_bloque(recursos, n, bloque_actual) is False:
                advertencias.append(n + " no está disponible en " + etiqueta + ", donde está hoy el curso.")
        sin_sigla = [n for n in profesores
                     if verdadero(recursos.get("tieneDisponibilidad")) and not sigla_de_profesor(recursos, n)]
        if sin_sigla:
            nota_profesor = (", ".join(sin_sigla) + (" no tienen" if len(sin_sigla) > 1 else " no tiene")
                             + " sigla en el diccionario: se considera disponible en todos los bloques.")

    debe = leer(_o_vacio(config, "horasMallas"), clave_js(curso))
    horas = None
    if verdadero(debe):
        horas = compara_horas(horas_del_paralelo(catalogo, paralelo), debe)
        horas["texto"] = texto_horas(horas)
    reparto = None if externo else por_que_reparto(ctx, curso)
    cambios = cambios_desde_foto(ctx.get("bloquesFoto"), ctx["bloquesPorParalelo"])
    nombre = leer(_o_vacio(config, "nombresAsignaturas"), clave_js(curso))
    semestre = leer(_o_vacio(config, "semestresAsignaturas"), clave_js(curso))
    con_taller = _o_vacio(recursos, "conTaller") if verdadero(recursos) else {}
    foto = ctx["fotografia"]

    return {
        "paralelo": paralelo,
        "bloqueActual": etiqueta,
        "inscritos": len(ctx["indice"].get(clave_js(paralelo)) or []),
        "choquesPropios": propios["choques"],
        "alumnosConChoque": propios["alumnos"],
        "profesores": profesores,
        "profesoresPorActividad": None if usa_supuesto else prof["porActividad"],
        "profesorSupuesto": supuesto if usa_supuesto else None,
        "notaProfesor": nota_profesor,
        "sinProfesor": prof["sinProfesor"] and not externo,
        "conTaller": verdadero(leer(con_taller, clave_js(paralelo))),
        "externo": externo,
        "advertencias": advertencias,
        "idBloque": bloque_actual,
        "nombreCurso": nombre if verdadero(nombre) else "",
        "semestreCurso": semestre if verdadero(semestre) else "",
        "bloquesParalelo": bloques_del_paralelo(ctx, paralelo, bloque_actual, por_bloque),
        "horasMalla": horas,
        "reparto": reparto,
        "diagnosticoReparto": "" if externo else diagnostico_reparto(reparto, paralelo, ctx.get("replicas"),
                                                                     ctx.get("busquedaLocal")),
        "cambiosDesdeFoto": None if cambios is None else len(cambios),
        "busquedaLocal": ctx.get("busquedaLocal"),
        "resumenFoto": armar_resumen(catalogo, ocupacion_completa(catalogo, foto), estado, ctx.get("replicas"),
                                     ctx.get("busquedaLocal"), _LIMITE, foto),
        "conflictos": conflictos_del_bloque(ctx, paralelo, bloque_actual, _LIMITE),
        "otrosBloques": otros_bloques,
        "totales": {
            "alumnos": total,
            "alumnosConChoque": total - (estado["histChoques"].get("0") or 0),
            "choques": estado["totChoques"],
            "ventanas": estado["totVentanaCruda"],
        },
        "distribucionVentanas": distribucion(estado["histVentanaCruda"], total)[:12],
        "distribucionChoques": distribucion(estado["histChoques"], total)[:6],
        "reubicar": verdadero(op.get("reubicar")),
        "sugerencias": None if not destinos else [] if externo else sugerencias(
            estado, ctx, paralelo, bloque_actual, _LIMITE, opciones),
    }


__all__ = ["armar_analisis"]
