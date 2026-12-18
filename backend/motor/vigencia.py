"""Vigencia de la fotografía: huellas de lo que la originó y si sigue al día (PF_Io).

HANDOFF §4.4 (R-VIG-01…03). Sesión 9; specs/vigencia-recursos/SPEC.md.

La fotografía guarda la huella de su origen: PREDICCION (columnas A:B), qué paralelos tiene
cada asignatura y la configuración de la simulación. Si alguna cambia, hay que regenerarla.
Los bloques **no** entran en la huella (R-VIG-02): mover una clase con la fotografía fija es
justamente lo que se mide.

Destinos [PROP, Sesión 9]: aquí va solo la lógica pura. Leer PREDICCION y su huella con la
caché de 10 minutos (``pfHuellaPrediccion_``) y leer la meta de la hoja ``_Fotografia``
(``pfLeerMetaFotografia_``) pasan a backend/app/ (Sesión 13); ``revisar_fotografia`` recibe
lo leído. ``pfClaveHuellaPrediccion_`` (clave de CacheService) y ``pfOlvidarMeta_`` (vacía
``PF_MEMO``) no se migran.

Aritmética de los hashes como en JS: enteros de 32 bits (``| 0``, ``>>> 0``), ``charCodeAt``
por unidades UTF-16 y ``toString(36)``.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo.modo import normalizacion_de_config
from motor.catalogo.normalizacion import texto
from motor.formato import base36_js, largo_js, orden_utf16_js, texto_js, unidades_utf16
from motor.metricas.modo import CLAVE_MODO_VENTANAS, VENTANAS_V23
from motor.objeto_js import clave_js, igual_estricto, indice_js, largo_valor_js, stringify_js, verdadero

# Lo que la configuración aporta a la huella, en el orden del original.
CLAVES_CONFIG_FOTO = ("semilla", "corregirSiglasConGuion", "usarBusquedaLocal", "ventanaIdeal", "hojaMatriculas")

_SIN_FOTOGRAFIA = "todavía no hay fotografía del semestre"
_SIN_ORIGEN = "la fotografía es de una versión anterior del panel y no registra su origen"


def _i32(x: int) -> int:
    """``ToInt32`` de JS sobre un entero exacto."""
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x >= 0x80000000 else x


def _celda(fila: object, j: int) -> str:
    """``String(fila[j])``: un índice que falta en un dict «array-like» es ``undefined``."""
    if isinstance(fila, Mapping) and str(j) not in {clave_js(k) for k in fila}:
        return "undefined"
    return texto_js(indice_js(fila, j))


def _menor(i: int, largo: float) -> bool:
    return not math.isnan(largo) and i < largo


def hash_filas(filas: Sequence[Any] | Mapping[str, Any]) -> str:
    """Hash de 64 bits (djb2 y sdbm en paralelo) de una tabla, celda a celda, más su largo.

    Cada celda se escribe con ``String()`` seguida de ``\\u0001`` y cada fila termina en
    ``\\n``: «ab» no es lo mismo que «a», «b». Resultado: ``h1.h2.largo`` en base 36.
    Las filas se recorren como JS (``length`` y ``x[i]``); una fila falsa cuenta como vacía.

    Origen: PF_Todo.gs › pfHashFilas_
    """
    h1, h2, largo = 5381, 0, 0
    total = largo_valor_js(filas)
    i = 0
    while _menor(i, total):
        fila = indice_js(filas, i)
        if not verdadero(fila):
            fila = []
        ancho = largo_valor_js(fila)
        j = 0
        while not math.isnan(ancho) and j <= ancho:
            t = _celda(fila, j) + "\u0001" if j < ancho else "\n"
            for c in unidades_utf16(t):
                h1 = _i32(_i32(h1 << 5) + h1 + c)
                h2 = _i32(c + _i32(h2 << 6) + _i32(h2 << 16) - h2)
            largo += largo_js(t)
            j += 1
        i += 1
    return base36_js(h1 & 0xFFFFFFFF) + "." + base36_js(h2 & 0xFFFFFFFF) + "." + base36_js(largo)


def huella_paralelos(catalogo: Mapping[str, Any]) -> str:
    """Qué paralelos tiene cada asignatura, sin importar sus bloques (R-VIG-01 y 02).

    Asignaturas y paralelos ordenados con ``sort()`` de JS (unidades UTF-16).

    Origen: PF_Todo.gs › pfHuellaParalelos_
    """
    curso_paralelos = catalogo["cursoParalelos"]
    filas = []
    for curso in sorted((clave_js(k) for k in curso_paralelos), key=orden_utf16_js):
        paralelos = next(v for k, v in curso_paralelos.items() if clave_js(k) == curso)
        filas.append([curso] + sorted(paralelos, key=orden_utf16_js))
    return hash_filas(filas)


def huella_config_foto(config: Mapping[str, Any]) -> str:
    """Lo de la configuración que cambia la simulación: semilla, corregirSiglasConGuion,
    usarBusquedaLocal, ventanaIdeal y hojaMatriculas. Una clave ausente se escribe
    «undefined», como en JS. R no entra (las réplicas no piden regenerar).

    Fuera del modo antiguo de la normalización (``modoNormalizacion``; Sesión RC1b), la fila
    suma el modo y la lista de siglas con guion: cambiarlos pide regenerar. En modo antiguo
    (clave ausente o ``"antiguo"``) la huella es la del original.
    Con ``modoVentanas`` en ``"v23"`` (Sesión RC3) la fila suma ``"v23"`` al final.

    Origen: PF_Todo.gs › pfHuellaConfigFoto_
    """
    fila = [texto_js(config[k]) if k in config else "undefined" for k in CLAVES_CONFIG_FOTO]
    norm = normalizacion_de_config(config)
    if not norm.es_antigua:
        fila += [norm.modo, ",".join(norm.siglas_con_guion)]  # String(lista) de JS
    if config.get(CLAVE_MODO_VENTANAS) == VENTANAS_V23:
        fila.append(VENTANAS_V23)  # RC3: la mejora local cuenta las ventanas en otro modo
    return hash_filas([fila])


def comparar_origen(guardado: Mapping[str, Any], actual: Mapping[str, Any]) -> str:
    """Qué cambió entre dos orígenes (``pred``, ``paralelos``, ``config``); ``""`` si son el mismo.

    Origen: PF_Todo.gs › pfCompararOrigen_
    """
    motivos = []
    for clave, motivo in (("pred", "cambió PREDICCION"), ("paralelos", "se agregaron o quitaron paralelos"),
                          ("config", "cambió la configuración de la simulación")):
        en_g, en_a = clave in guardado, clave in actual
        if en_g != en_a or (en_g and not igual_estricto(guardado[clave], actual[clave])):
            motivos.append(motivo)
    return "; ".join(motivos)


def revisar_fotografia(leida: Mapping[str, Any] | None, huella_prediccion: str,
                       catalogo: Mapping[str, Any], config: Mapping[str, Any]) -> dict[str, Any]:
    """¿Sirve la fotografía guardada para el horario y la PREDICCION de ahora? (R-VIG-01 y 03).

    ``leida`` es la meta de la fotografía (``{marca, meta, sello}`` o ``None``), como la
    entregaba ``pfLeerMetaFotografia_``; ``huella_prediccion`` es ``hash_filas`` de
    PREDICCION A:B, que calcula la importación. Devuelve ``alDia`` y ``motivo`` y, si la
    fotografía registra su origen, ``marca``, ``sello`` y ``meta``.

    Origen: PF_Todo.gs › pfRevisarFotografia_ (sin la lectura de la hoja ni la caché)
    """
    if not verdadero(leida) or not verdadero(leida.get("marca")):
        return {"alDia": False, "motivo": _SIN_FOTOGRAFIA}
    meta = leida.get("meta")
    if not verdadero(meta) or not (isinstance(meta, Mapping) and verdadero(meta.get("pred"))):
        return {"alDia": False, "motivo": _SIN_ORIGEN}
    actual = {"pred": huella_prediccion, "paralelos": huella_paralelos(catalogo), "config": huella_config_foto(config)}
    motivo = comparar_origen(meta, actual)
    resultado: dict[str, Any] = {"alDia": not motivo, "motivo": motivo, "marca": leida["marca"]}
    if "sello" in leida:
        resultado["sello"] = leida["sello"]
    resultado["meta"] = meta
    return resultado


def hash_texto(t: str) -> str:
    """djb2 de un texto, en base 36. Para claves de caché; no es criptográfico.

    Origen: PF_Todo.gs › pfHash_
    """
    h = 5381
    for c in unidades_utf16(t):
        h = _i32(_i32(h << 5) + h + c)
    return base36_js(h & 0xFFFFFFFF)


def huella_estado(catalogo: Mapping[str, Any], marca_fotografia: object, config: Mapping[str, Any]) -> str:
    """Clave del estado agregado: bloques de cada paralelo, fotografía cargada y ventana ideal.

    ``"PF_ESTADO|" + hash_texto(JSON.stringify(bloquesPorParalelo) + "|" + marca + "|" + V)``.
    En la web puede servir de clave de una caché del estado en memoria (D2, D3).

    Con ``config["modoVentanas"] == "v23"`` (RC3) se agrega ``"|v23"`` al final de V: el estado
    cambia con el modo. En el modo antiguo la huella es la del original.

    Origen: PF_Todo.gs › pfHuellaEstado_
    """
    ventana = texto_js(config["ventanaIdeal"]) if "ventanaIdeal" in config else "undefined"
    if config.get(CLAVE_MODO_VENTANAS) == VENTANAS_V23:  # sin validar: una huella no lanza
        ventana += "|" + VENTANAS_V23
    return "PF_ESTADO|" + hash_texto(
        stringify_js(catalogo["bloquesPorParalelo"]) + "|" + texto(marca_fotografia) + "|" + ventana)
