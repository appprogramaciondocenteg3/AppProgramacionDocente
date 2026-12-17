"""Catálogo, construcción: de la grilla bloque × sala al catálogo del semestre.

HANDOFF §4.1 R-CAT-01…04 y §7.4. Reproduce el original tal cual, también con claves
del prototipo de JS (SPEC catalogo-grilla, P-01).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NotRequired, TypedDict

from motor.catalogo.grilla import Grilla, bloque_valido, celda, columnas_de_sala, id_bloque
from motor.catalogo.modo import CLAVE_RESERVAS, Normalizacion, es_reserva, normalizacion_de_config
from motor.catalogo.normalizacion import ParaleloInvalido, leer_paralelo, normalizar_dia, texto
from motor.catalogo.salas import columnas_replica
from motor.config import config_por_defecto
from motor.constantes import DIAS
from motor.formato import numero_js
from motor.objeto_js import clave_js, en_objeto, ordenar_claves, ordenar_numeros, verdadero

Bloque = int | str  # str solo en la rareza P-01


class Entrada(TypedDict):
    paralelo: str
    bloque: Bloque
    actividad: str
    profesor: str
    sala: str
    fila: int  # índice en la matriz; la fila de la hoja es fila + 1
    columna: int  # índice de la celda del curso; la columna de la hoja es columna + 1
    replica: bool


class Excluida(TypedDict):
    paralelo: str
    texto: str
    curso: str
    bloque: Bloque
    fila: int
    columna: int
    motivo: str  # "asignatura" o "paralelo"


class Invalida(TypedDict):
    """Celda de sala con ``ParaleloInvalido`` en modo ``"v09"`` (``FIN100-1401``; Sesión RC1b)."""

    texto: str
    motivo: str  # el de ParaleloInvalido, para el aviso (V-03)
    bloque: Bloque
    fila: int
    columna: int


class Catalogo(TypedDict):
    """Lo que devuelve ``construir_catalogo``. Claves de los dicts: siempre texto (``clave_js``)."""

    asignaturas: list[str]  # siglas ("ICI1111"), en orden de lectura
    paralelos: list[str]  # "ICI1111-01", en orden de lectura
    # paralelo → ids de bloque 0–34 ascendentes, sin repetir. float = NaN, solo en P-01.
    bloquesPorParalelo: dict[str, list[int | float]]
    cursoParalelos: dict[str, list[str]]  # sigla → sus paralelos, en orden de lectura
    setAsignaturas: dict[str, bool]  # sigla → True; solo para preguntar «¿está?»
    entradas: list[Entrada]  # una por celda de curso leída, réplicas incluidas
    excluidas: list[Excluida]  # celdas que no pasaron los filtros de la configuración
    columnasDeSala: list[int]  # columna (0-based) de la celda Curso de cada sala
    # Solo fuera del modo antiguo (Sesión RC1b): {modo, siglasConGuion, servicio} y las inválidas.
    normalizacion: NotRequired[dict[str, Any]]
    invalidas: NotRequired[list[Invalida]]


def _conjunto(lista: Any) -> dict[str, bool] | None:
    """``{x: true}`` de una lista de la configuración; ``None`` si falta o está vacía."""
    if not isinstance(lista, (list, tuple, str)) or not lista:  # JS: lista && lista.length
        return None
    return {clave_js(x): True for x in lista}


def _numero_de_clave(b: Bloque) -> int | float:
    """``Number(b)`` sobre una clave de ``bloquesSet``: el id, o ``NaN`` en la rareza P-01."""
    return b if isinstance(b, int) else numero_js(b)


def _leer(norm: Normalizacion, valor: object) -> tuple[str | None, bool]:
    """Id del paralelo de una celda y si es de servicio (``MAT1002-X``; solo en ``"v09"``)."""
    if norm.es_antigua:
        return norm.paralelo(valor), False
    lectura = leer_paralelo(valor, norm.siglas_con_guion)
    return (None, False) if lectura is None else (lectura.id, lectura.servicio)


def construir_catalogo(datos: Grilla, config: Mapping[str, Any] | None = None) -> Catalogo:
    """Lee la matriz bloque × sala: asignaturas, paralelos, bloques, entradas y excluidas.

    R-CAT-01 (lectura), R-CAT-02 (filtros ``asignaturasSemestre`` y, con
    ``exigirParaleloEnCursos``, ``paralelosCursos``), R-CAT-03 (orden de lectura; bloques
    ascendentes) y R-CAT-04 (``replica``). Sin ``config`` usa ``config_por_defecto()``.

    Modo de la normalización: ``config["modoNormalizacion"]`` (Sesión RC1b; ausente o
    ``"antiguo"``, la referencia de paridad). Con ``"v09"`` el catálogo suma ``normalizacion``
    (modo, siglas con guion y paralelos de servicio, que leen las demás funciones con
    ``normalizacion_de``) e ``invalidas`` (celdas con ``ParaleloInvalido``, que no se cargan).

    Reservas de sala (V-21): con ``config["reservasComoBloqueo"]`` (Sesión 13c,
    specs/escenario-edicion; ausente, como el original) una celda «RESERV…» nunca es una clase:
    va a ``excluidas`` con motivo ``"asignatura"``, como cuando hay hoja de asignaturas.

    Lanza ``TypeError`` como el original si una asignatura es una clave del prototipo
    (``constructor-01``), y ``NotImplementedError`` con el paralelo ``__proto__``, que en
    JS contamina ``Object.prototype`` y cambia todos los paralelos (no se reproduce).

    Origen: PF_Todo.gs › pfConstruirCatalogo_
    """
    cfg = config if config is not None else config_por_defecto()
    norm = normalizacion_de_config(cfg)
    apartar_reservas = verdadero(cfg.get(CLAVE_RESERVAS))
    servicio: dict[str, bool] = {}
    invalidas: list[Invalida] = []
    asignaturas: list[str] = []
    paralelos: list[str] = []
    entradas: list[Entrada] = []
    excluidas: list[Excluida] = []
    vistos_a: dict[str, bool] = {}
    vistos_p: dict[str, bool] = {}
    bloques_set: dict[str, dict[Bloque, bool]] = {}
    curso_paralelos: dict[str, list[str]] = {}
    columnas = columnas_de_sala(datos)
    replicas = columnas_replica(datos, cfg)["replica"]
    permitidas = _conjunto(cfg.get("asignaturasSemestre"))
    paralelos_ok = _conjunto(cfg.get("paralelosCursos")) if verdadero(cfg.get("exigirParaleloEnCursos")) else None

    for i in range(1, len(datos)):
        fila = datos[i] or []
        dia = normalizar_dia(celda(fila, 0))
        bloque_texto = texto(celda(fila, 2))
        if dia not in DIAS or not bloque_valido(bloque_texto):
            continue
        bloque = id_bloque(dia, bloque_texto)

        for c in columnas:
            reserva = apartar_reservas and es_reserva(celda(fila, c))
            try:
                id_paralelo, de_servicio = _leer(norm, celda(fila, c))
            except ParaleloInvalido as e:
                if reserva:
                    continue
                invalidas.append({"texto": e.texto, "motivo": e.motivo, "bloque": bloque, "fila": i, "columna": c})
                continue
            if not id_paralelo:
                continue
            if de_servicio and not reserva:
                servicio[id_paralelo] = True
            curso = norm.curso(id_paralelo)
            if not curso:
                continue
            if reserva:
                excluidas.append({
                    "paralelo": id_paralelo, "texto": texto(celda(fila, c)), "curso": curso,
                    "bloque": bloque, "fila": i, "columna": c, "motivo": "asignatura",
                })
                continue
            for conjunto, motivo in ((permitidas, "asignatura"), (paralelos_ok, "paralelo")):
                clave = curso if motivo == "asignatura" else id_paralelo
                if conjunto is not None and not en_objeto(clave, conjunto):
                    excluidas.append({
                        "paralelo": id_paralelo, "texto": texto(celda(fila, c)), "curso": curso,
                        "bloque": bloque, "fila": i, "columna": c, "motivo": motivo,
                    })
                    break
            else:
                if not en_objeto(curso, vistos_a):
                    vistos_a[curso] = True
                    asignaturas.append(curso)
                if not en_objeto(id_paralelo, vistos_p):
                    vistos_p[id_paralelo] = True
                    paralelos.append(id_paralelo)
                    bloques_set[id_paralelo] = {}
                    if not en_objeto(curso, curso_paralelos):
                        curso_paralelos[curso] = []
                    elif curso not in curso_paralelos:
                        raise TypeError("cursoParalelos[curso].push is not a function")
                    curso_paralelos[curso].append(id_paralelo)
                if id_paralelo in bloques_set:
                    bloques_set[id_paralelo][bloque] = True
                elif id_paralelo == "__proto__":
                    raise NotImplementedError(
                        "paralelo '__proto__': en JS contamina Object.prototype (SPEC catalogo-grilla, P-01)"
                    )
                # Otro paralelo del prototipo (``constructor``): JS escribe en la función
                # heredada y el catálogo no cambia.
                es_replica = c in replicas and norm.paralelo_comparable(celda(fila, replicas[c])) == id_paralelo
                entradas.append({
                    "paralelo": id_paralelo,
                    "bloque": bloque,
                    "actividad": texto(celda(fila, c + 1)).upper(),
                    "profesor": texto(celda(fila, c + 2)),
                    "sala": texto(celda(fila, c + 3)),
                    "fila": i,
                    "columna": c,
                    "replica": es_replica,
                })

    bloques_por_paralelo: dict[str, list[int | float]] = {}
    for p, bloques in ordenar_claves(bloques_set).items():
        bloques_por_paralelo[p] = ordenar_numeros(_numero_de_clave(b) for b in ordenar_claves(bloques))
    catalogo: Catalogo = {
        "asignaturas": asignaturas,
        "paralelos": paralelos,
        "bloquesPorParalelo": bloques_por_paralelo,
        "cursoParalelos": ordenar_claves(curso_paralelos),
        "setAsignaturas": ordenar_claves(vistos_a),
        "entradas": entradas,
        "excluidas": excluidas,
        "columnasDeSala": columnas,
    }
    if not norm.es_antigua:
        catalogo["normalizacion"] = {"modo": norm.modo, "siglasConGuion": list(norm.siglas_con_guion),
                                     "servicio": list(servicio)}
        catalogo["invalidas"] = invalidas
    return catalogo
