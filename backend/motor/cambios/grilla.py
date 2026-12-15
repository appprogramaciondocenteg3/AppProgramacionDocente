"""Cambios, grilla: filas de bloque, desplazamientos que se mueven, salas libres y origen.

HANDOFF §4.6 (R-MOV-07, R-MOV-10), §4.7. Funciones puras de PF_Mover (PF_Todo.gs) y la
parte de nombres de ``armarSalas`` (PF_App.html). Ver specs/cambios/SPEC.md.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, MutableSequence, Sequence
from typing import Any

from motor.catalogo import (NORMALIZACION_ANTIGUA, Normalizacion, columnas_de_sala, columnas_replica,
                            normalizacion_de_config, normalizar_dia, salas, texto)
from motor.catalogo.grilla import Grilla, bloque_valido, celda, fila_de, id_bloque
from motor.constantes import DIAS, etiqueta_bloque
from motor.formato import numero_js, texto_js
from motor.objeto_js import PROTOTIPO, igual_estricto, indice_js, ordenar_v8, verdadero

DESPLAZAMIENTOS_MOVIBLES = (0, 1, 2, 4)  # Curso, Actividad, Profesores, Est. (la Sala, 3, no se mueve)
_SIN_ORIGEN = "La hoja cambió desde el análisis: vuelve a seleccionar "


# --- ayudantes de JS ---


def entero_js(x: object) -> object:
    """Un número de ``Number()`` (float) como lo escribe JS: entero si lo es (``25.0`` → 25)."""
    if isinstance(x, float) and math.isfinite(x) and x.is_integer() and abs(x) <= 2**53:
        return int(x)
    return x


def _indice_fila(datos: Sequence[Any], i: object) -> int | None:
    """``datos[i]`` existe como índice de lista: ``i`` entero (int o float) en rango."""
    if isinstance(i, bool) or not isinstance(i, numbers.Real):
        return None
    if isinstance(i, float) and not (math.isfinite(i) and i.is_integer()):
        return None
    k = int(i)
    return k if 0 <= k < len(datos) else None


def fila_js(datos: Sequence[Any], i: object) -> Any:
    """``datos[i]``: la fila, o ``None`` (undefined) si ``i`` no es un índice de la lista."""
    k = _indice_fila(datos, i)
    return datos[k] if k is not None else None


def leer_celda(g: Sequence[Any], f: object, c: int) -> Any:
    """``g[f][c]``: ``TypeError`` si la fila no existe (como JS); fuera del largo, ``None``."""
    fila = fila_js(g, f)
    if fila is None:
        raise TypeError(f"Cannot read properties of undefined (reading '{c}')")
    return celda(fila, c)


def escribir_celda(g: MutableSequence[Any], f: object, c: int, valor: Any) -> None:
    """``g[f][c] = valor`` sobre una grilla cuyas filas ya son copias (listas).

    Una fila inexistente lanza ``TypeError`` (como JS); más allá del largo, la fila se
    alarga con ``None`` (los huecos de JS). Una columna negativa sería una propiedad, no un
    índice: ``NotImplementedError``.
    """
    k = _indice_fila(g, f)
    if k is None or g[k] is None:
        raise TypeError(f"Cannot set properties of undefined (setting '{c}')")
    if c < 0:
        raise NotImplementedError("columna negativa: en JS sería una propiedad, no una celda")
    fila = g[k]
    if c >= len(fila):
        fila.extend([None] * (c + 1 - len(fila)))
    fila[c] = valor


def escribir_en_copia(g: MutableSequence[Any], copiadas: set[int], f: object, c: int, valor: Any) -> None:
    """``g[f][c] = valor`` copiando antes la fila (una vez) para no mutar la grilla recibida.

    ``g`` es una copia superficial de la grilla (``list(grilla)``) y ``copiadas`` guarda las
    filas ya copiadas. La fila se busca como en ``escribir_celda`` (``3.0`` es la fila 3, como
    en JS): si no, un índice decimal escribiría en la fila original (revisión de la Sesión 11, H1).
    """
    k = _indice_fila(g, f)
    if k is not None and k not in copiadas and g[k] is not None:
        g[k] = list(g[k])
        copiadas.add(k)
    escribir_celda(g, f, c, valor)


def copiar_grilla(datos: Grilla) -> list[list[Any]]:
    """``grilla.map(f => f.slice())``: una fila ``None`` lanza ``TypeError``, como JS."""
    copia = []
    for f in datos:
        if f is None:
            raise TypeError("Cannot read properties of null (reading 'slice')")
        copia.append(list(f))
    return copia


# --- PF_Mover ---


def id_bloque_de_fila(fila: object) -> int | str:
    """Id del bloque de una fila de la grilla (día en la columna A, bloque en la C), o −1.

    Fila ``None``, corta o con día o bloque desconocido → −1. Un bloque que es clave del
    prototipo da el id de texto de P-01, como el catálogo.

    Origen: PF_Todo.gs › pfIdBloqueDeFila_
    """
    f = fila if verdadero(fila) else []
    dia = normalizar_dia(indice_js(f, 0))
    bloque_texto = texto(indice_js(f, 2))
    if dia not in DIAS or not bloque_valido(bloque_texto):
        return -1
    return id_bloque(dia, bloque_texto)


def fila_de_bloque(datos: Grilla, id_buscado: object) -> int:
    """Índice de la primera fila (desde la 1) cuyo bloque es ``id_buscado`` (``===``), o −1.

    Origen: PF_Todo.gs › pfFilaDeBloque_
    """
    for i in range(1, len(datos)):
        if igual_estricto(id_bloque_de_fila(datos[i]), id_buscado):
            return i
    return -1


def offsets_a_mover(formulas_origen: Sequence[Any], formulas_destino: Sequence[Any]) -> list[int]:
    """Desplazamientos (0, 1, 2, 4) sin fórmula en ninguno de los dos lados.

    «Fórmula» es cualquier valor verdadero de JS. En la versión web no hay fórmulas: da
    ``[0, 1, 2, 4]``.

    Origen: PF_Todo.gs › pfOffsetsAMover_
    """
    return [o for o in DESPLAZAMIENTOS_MOVIBLES
            if not verdadero(indice_js(formulas_origen, o)) and not verdadero(indice_js(formulas_destino, o))]


def offsets_a_limpiar(formulas_origen: Sequence[Any], formulas_destino: Sequence[Any]) -> list[int]:
    """Desplazamientos que se vacían en el origen: valor a mano allí y fórmula en el destino.

    Origen: PF_Todo.gs › pfOffsetsALimpiar_
    """
    return [o for o in DESPLAZAMIENTOS_MOVIBLES
            if not verdadero(indice_js(formulas_origen, o)) and verdadero(indice_js(formulas_destino, o))]


def _comparar_libres(a: Mapping[str, Any], b: Mapping[str, Any]) -> float:
    if a["misma"] != b["misma"]:
        return -1 if a["misma"] else 1
    if a["cabe"] != b["cabe"]:
        return -1 if a["cabe"] else 1
    ca = math.inf if a["capacidad"] is None else a["capacidad"]
    cb = math.inf if b["capacidad"] is None else b["capacidad"]
    r = ca - cb if a["cabe"] else cb - ca
    return 0 if math.isnan(r) else r  # ∞ − ∞: V8 cuenta NaN como 0


def salas_libres(datos: Grilla, fila_destino: int, columna_origen: object, estudiantes: object,
                 config: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Salas vacías del bloque de la fila ``fila_destino`` que no son réplica (R-MOV-07).

    Primero la misma sala (``columna_origen``, base 0); luego las que caben (capacidad ≥
    ``estudiantes``, o alguno de los dos desconocido), de la más justa a la más holgada; al
    final las que no caben, de la más grande a la más chica. ``columna`` sale en base 1.
    ``estudiantes`` es ``None`` o un número (``undefined`` no se representa).

    Origen: PF_Todo.gs › pfSalasLibres_
    """
    todas = salas(datos, columnas_de_sala(datos))
    replicas = columnas_replica(datos, config)["replica"]
    fila = fila_js(datos, fila_destino) or []
    libres = []
    for s in todas:
        if texto(celda(fila, s["columna"])):
            continue
        if s["columna"] in replicas:  # no es una sala de verdad
            continue
        libres.append({
            "columna": s["columna"] + 1,
            "nombre": s["nombre"],
            "capacidad": s["capacidad"],
            "genesis": bool(s["genesis"]),
            "misma": igual_estricto(s["columna"], columna_origen),
            "cabe": estudiantes is None or s["capacidad"] is None or s["capacidad"] >= estudiantes,
        })
    return ordenar_v8(libres, _comparar_libres, total=True)


def _numero_de(p: Mapping[str, Any], clave: str) -> float:
    """``Number(p.clave)``: si falta, ``NaN`` (``Number(undefined)``)."""
    return numero_js(p[clave]) if clave in p else math.nan


def validar_origen(datos: Grilla, p: Mapping[str, Any], *,
                   normalizacion: Normalizacion = NORMALIZACION_ANTIGUA) -> dict[str, Any]:
    """El paralelo sigue donde se lo vio: ``{fila, columna, desde}`` (base 0) o ``{error}``.

    ``p`` = ``{paralelo, fila, columna}`` con la fila y la columna de la hoja (base 1).
    ``normalizacion``: la de la configuración del escenario (Sesión RC1b), para leer la celda
    con el modo que dio el id de ``p``; una celda inválida en ``"v09"`` no es el paralelo.

    Origen: PF_Todo.gs › pfValidarOrigen_
    """
    i = _numero_de(p, "fila") - 1
    c = _numero_de(p, "columna") - 1
    if c not in columnas_de_sala(datos):
        return {"error": "Esa columna no es de una sala."}
    c = int(c)
    fila = fila_js(datos, i)
    actual = normalizacion.paralelo_comparable(celda(fila or [], c))
    if "paralelo" not in p or not igual_estricto(actual, p["paralelo"]):
        return {"error": _SIN_ORIGEN + texto_paralelo(p) + "."}
    desde = id_bloque_de_fila(fila)
    if isinstance(desde, numbers.Real) and desde < 0:
        return {"error": "No pude identificar el bloque de origen."}
    return {"fila": int(i), "columna": c, "desde": desde}


def texto_paralelo(p: Mapping[str, Any]) -> str:
    """``"" + p.paralelo`` (``undefined`` si falta)."""
    return texto_js(p["paralelo"]) if "paralelo" in p else "undefined"


def estudiantes_de_celda(fila: object, columna: int) -> int | float | None:
    """La celda Est. de la sala (``columna + 4``) como número positivo, o ``None``.

    Usa ``Number()``: ``" 25 "`` → 25, ``true`` → 1, ``""`` o ``"25,5"`` → ``None``.

    Origen: PF_Todo.gs › pfEstudiantesDeCelda_
    """
    f = fila if verdadero(fila) else []
    k = columna + 4
    n = numero_js(indice_js(f, k)) if k >= 0 else math.nan
    return entero_js(n) if math.isfinite(n) and n > 0 else None


def opciones_sala(datos: Grilla, config: Mapping[str, Any] | None, p: Mapping[str, Any]) -> dict[str, Any]:
    """Salas libres en el bloque de destino para el paralelo de ``p`` (``{paralelo, fila,
    columna, destino}``), o ``{error}``. Sin la lectura de la hoja (la hace la API).

    Origen: PF_Todo.gs › pfOpcionesSala
    """
    v = validar_origen(datos, p, normalizacion=normalizacion_de_config(config))
    if "error" in v:
        return v
    destino = entero_js(_numero_de(p, "destino"))
    fd = fila_de_bloque(datos, destino)
    if fd < 0:
        return {"error": "No encontré el bloque de destino en la hoja."}
    est = estudiantes_de_celda(datos[v["fila"]], v["columna"])
    return {
        "paralelo": p["paralelo"],
        "destino": etiqueta_bloque(destino),
        "estudiantes": est,
        "salas": salas_libres(datos, fd, v["columna"], est, config),
    }


# --- PF_App.html ---


def nombres_salas(datos: Grilla) -> dict[int, str]:
    """``{columna: nombre}`` de cada sala, como ``salasInfo`` de la app: las columnas con el
    mismo nombre (tipos de sala como PISCIS) se numeran («PISCIS 1», «PISCIS 2»).

    Origen: PF_App.html › armarSalas (solo los nombres; el tipo y ``pool`` son de la interfaz)
    """
    todas = salas(datos, columnas_de_sala(datos))
    veces: dict[str, int] = {}
    for s in todas:
        if s["nombre"] in PROTOTIPO:
            raise NotImplementedError(f"sala con nombre de una clave del prototipo: {s['nombre']!r}")
        veces[s["nombre"]] = veces.get(s["nombre"], 0) + 1
    vistas: dict[str, int] = {}
    nombres: dict[int, str] = {}
    for s in todas:
        nombre = s["nombre"]
        if veces[nombre] > 1:
            vistas[nombre] = vistas.get(nombre, 0) + 1
            nombre = nombre + " " + str(vistas[nombre])
        nombres[s["columna"]] = nombre
    return nombres


__all__ = ["DESPLAZAMIENTOS_MOVIBLES", "copiar_grilla", "entero_js", "escribir_celda", "escribir_en_copia",
           "estudiantes_de_celda",
           "fila_de_bloque", "fila_js", "id_bloque_de_fila", "leer_celda", "nombres_salas", "offsets_a_limpiar",
           "offsets_a_mover", "opciones_sala", "salas_libres", "texto_paralelo", "validar_origen"]
