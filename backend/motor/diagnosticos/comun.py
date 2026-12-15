"""Ayudantes del navegador que usan los diagnósticos y las exportaciones.

Eran funciones de ``PF_App.html`` que leían las globales ``cfg``, ``grilla`` y
``salasInfo``; aquí las reciben como parámetros (specs/diagnosticos-exportar/SPEC.md,
«Estado global → parámetros»). También la severidad de las marcas (PF_Marcas).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import NORMALIZACION_ANTIGUA, Normalizacion, es_marca_a3, salas
from motor.catalogo.grilla import celda
from motor.cambios.grilla import fila_js
from motor.formato import cortar_js, largo_js, numero_js, recortar_js, texto_js
from motor.movimientos.estado import sin_prototipo
from motor.objeto_js import PROTOTIPO, clave_js, leer, verdadero

SIN_CARRERA = "sin carrera"
SALAS_PROPIAS = ("IBC", "SIB")
PRIORIDAD_ACT: Mapping[str, int] = {"CATEDRA": 0, "TALLER": 0, "LABORATORIO": 1, "AYUDANTIA": 2}
# Origen: PF_Todo.gs › PF_COLOR_ALTO, PF_COLOR_MEDIO, PF_COLOR_BAJO (los usa la interfaz).
COLORES_SEVERIDAD: Mapping[str, str] = {"alto": "#f4a9a9", "medio": "#f8d7a3", "bajo": "#fbf1c7"}

_PREST = re.compile("PREST")
_DIGITOS = re.compile(r"[0-9]+\Z", re.ASCII)


def _de_config(config: Mapping[str, Any] | None, clave: str) -> Mapping[str, Any]:
    """``cfg.clave || {}``."""
    v = (config or {}).get(clave)
    return v if verdadero(v) else {}


def cadena_js(x: object) -> str:
    """``String(x)``; ``undefined`` (``None``) → «undefined»; una lista, sus elementos con comas."""
    if x is None:
        return "undefined"
    if isinstance(x, (list, tuple)):
        return ",".join("" if v is None else cadena_js(v) for v in x)
    return texto_js(x)


def semestre_de(config: Mapping[str, Any] | None, asignatura: object) -> str:
    """Semestre de malla de la asignatura como texto, o «».

    Origen: PF_App.html › semestreDe
    """
    v = leer(_de_config(config, "semestresAsignaturas"), clave_js(asignatura))
    return cadena_js(v) if verdadero(v) else ""


def nombre_de(config: Mapping[str, Any] | None, asignatura: object) -> Any:
    """Nombre de la asignatura (el valor tal cual), o «».

    Origen: PF_App.html › nombreDe
    """
    v = leer(_de_config(config, "nombresAsignaturas"), clave_js(asignatura))
    return v if verdadero(v) else ""


def carreras_de(config: Mapping[str, Any] | None, asignatura: object) -> list[Any]:
    """Carreras de la asignatura, o ``["sin carrera"]``.

    Origen: PF_App.html › carrerasDe
    """
    k = clave_js(asignatura)
    d = _de_config(config, "carrerasAsignaturas")
    sin_prototipo(d, k, "asignatura")
    v = d.get(k)
    lista = v if verdadero(v) else []
    return list(lista) if len(lista) else [SIN_CARRERA]


def es_prestacion(config: Mapping[str, Any] | None, asignatura: object) -> bool:
    """Asignatura de prestación: su tipo contiene «PREST».

    Origen: PF_App.html › esPrestacion
    """
    v = leer(_de_config(config, "tiposAsignaturas"), clave_js(asignatura))
    return _PREST.search(cadena_js(v if verdadero(v) else "")) is not None


def texto_paralelo(id_paralelo: str, *, normalizacion: Normalizacion = NORMALIZACION_ANTIGUA) -> str:
    """El paralelo como va en la grilla: «ICI1241-07» → «ICI1241-7».

    ``normalizacion``: la del catálogo (``normalizacion_de``; Sesión RC1b). En ``"v09"``,
    «IER010-100» queda igual y «MAT1002-01» de servicio da «MAT1002-1» (pregunta I6).

    Origen: PF_App.html › textoParalelo
    """
    c = normalizacion.curso(id_paralelo)
    n = cortar_js(id_paralelo, largo_js(c) + 1)
    return c + "-" + (texto_js(numero_js(n)) if _DIGITOS.match(n) else n)


def info_salas(grilla: Sequence[Any], catalogo: Mapping[str, Any]) -> dict[int, dict[str, Any]]:
    """``salasInfo`` de la app: ``{columna: {columna, nombre, capacidad, marcas, genesis, tipo, pool}}``.

    ``tipo`` es la primera palabra del nombre (o el nombre entero si la fila 2 dice «Tipo
    Sala» tres columnas a la derecha: entonces ``pool`` es verdadero, como PISCIS); las
    columnas con el mismo nombre se numeran («PISCIS 1», «PISCIS 2») después de calcular
    el tipo. La app lo arma **una vez, con la grilla cargada** (aviso H5 de la revisión de
    la Sesión 11): quien llama le pasa esa grilla, no la de ahora.

    Origen: PF_App.html › armarSalas
    """
    enc = fila_js(grilla, 1) or []
    todas = [dict(s) for s in salas(grilla, catalogo["columnasDeSala"])]
    veces: dict[str, int] = {}
    for s in todas:
        if s["nombre"] in PROTOTIPO:
            raise NotImplementedError(f"sala con nombre de una clave del prototipo: {s['nombre']!r}")
        veces[s["nombre"]] = veces.get(s["nombre"], 0) + 1
    vistas: dict[str, int] = {}
    info: dict[int, dict[str, Any]] = {}
    for s in todas:
        marca = celda(enc, s["columna"] + 3)
        es_tipo = recortar_js(cadena_js(marca if verdadero(marca) else "")).lower() == "tipo sala"
        s["tipo"] = s["nombre"] if es_tipo else cadena_js(s["nombre"]).split(" ")[0]
        s["pool"] = es_tipo
        if veces[s["nombre"]] > 1:
            vistas[s["nombre"]] = vistas.get(s["nombre"], 0) + 1
            s["nombre"] = s["nombre"] + " " + str(vistas[s["nombre"]])
        info[s["columna"]] = s
    return info


def _info(salas_info: Mapping[int, Mapping[str, Any]], columna: object) -> Mapping[str, Any]:
    """``salasInfo[columna] || {}``."""
    return salas_info.get(columna, {}) if isinstance(columna, int) else {}


def es_a3_celda(grilla: Sequence[Any], f: object, c: int) -> bool:
    """¿La celda Sala de la clase en la fila ``f`` y columna ``c`` pide A3?

    Origen: PF_App.html › esA3Celda
    """
    return es_marca_a3(celda(fila_js(grilla, f) or [], c + 3))


def es_a3(grilla: Sequence[Any], e: Mapping[str, Any]) -> bool:
    """Clase (no réplica) que pide A3.

    Origen: PF_App.html › esA3
    """
    return not verdadero(e.get("replica")) and es_a3_celda(grilla, e["fila"], e["columna"])


def sala_para_texto(grilla: Sequence[Any], salas_info: Mapping[int, Mapping[str, Any]], e: Mapping[str, Any]) -> Any:
    """La sala de la clase para tablas y copias: el nombre de ``salas_info`` (o el de la
    entrada) y «/A3» si la pide.

    Origen: PF_App.html › salaParaTexto
    """
    nombre = _info(salas_info, e["columna"]).get("nombre")
    base = nombre if verdadero(nombre) else e.get("sala")
    return cadena_js(base) + "/A3" if es_a3(grilla, e) else base


def prioridad_act(actividad: object) -> int:
    """Prioridad de la actividad para las sugerencias de salas propias (cátedra y taller 0).

    Origen: PF_App.html › prioridadAct
    """
    k = clave_js(actividad)
    sin_prototipo(PRIORIDAD_ACT, k, "actividad")
    return PRIORIDAD_ACT.get(k, 2)


def grupo_sala(salas_info: Mapping[int, Mapping[str, Any]], columna: object) -> str:
    """«G» si la sala es Génesis; si no, «R».

    Origen: PF_App.html › grupoSala
    """
    return "G" if verdadero(_info(salas_info, columna).get("genesis")) else "R"


def sobra(salas_info: Mapping[int, Mapping[str, Any]], estudiantes: object, columna: object) -> Any:
    """Alumnos sobre la capacidad de la sala (0 si la capacidad no se conoce).

    Origen: PF_App.html › sobra
    """
    c = _info(salas_info, columna).get("capacidad")
    if not verdadero(c):
        return 0
    est = estudiantes if verdadero(estudiantes) else 0
    return max(0, est - c)


def entradas_con_profesores(catalogo: Mapping[str, Any], recursos: Mapping[str, Any] | None) -> list[Any]:
    """``catalogo.entradas`` como las ve la app después de ``pfRecursos_``.

    En JS, ``pfRecursos_`` escribe ``profesores`` en cada entrada que no es réplica del
    catálogo global; ``recursos.construir_recursos`` no muta el catálogo y guarda esas
    copias en ``entradasPorParalelo`` (en el orden del catálogo). Aquí se vuelven a poner
    en el orden de ``catalogo.entradas``. Sin ``recursos``, las entradas tal cual.
    """
    entradas = catalogo["entradas"]
    if not recursos:
        return list(entradas)
    por_paralelo = recursos["entradasPorParalelo"]
    usados: dict[str, int] = {}
    salida = []
    for e in entradas:
        k = clave_js(e["paralelo"])
        i = usados.get(k, 0)
        usados[k] = i + 1
        lista = por_paralelo.get(k) or []
        salida.append(lista[i] if i < len(lista) else e)
    return salida


def severidad(alumnos_con_choque: object, inscritos: object) -> str | None:
    """Nivel de la marca de un paralelo con choques: «alto» (≥ la mitad de sus inscritos),
    «medio» (≥ un quinto), «bajo» o ``None`` (sin inscritos o sin afectados).

    El original devuelve el color; aquí el nivel, y ``COLORES_SEVERIDAD[nivel]`` es ese
    color (decisión [PROP] de la Sesión 12: el color es de la interfaz).

    Origen: PF_Todo.gs › pfColorPorSeveridad_
    """
    if not verdadero(inscritos) or not verdadero(alumnos_con_choque):
        return None
    proporcion = numero_js(alumnos_con_choque) / numero_js(inscritos)
    if proporcion >= 0.5:
        return "alto"
    if proporcion >= 0.2:
        return "medio"
    return "bajo"


__all__ = [
    "COLORES_SEVERIDAD", "PRIORIDAD_ACT", "SALAS_PROPIAS", "SIN_CARRERA", "cadena_js", "carreras_de",
    "entradas_con_profesores",
    "es_a3", "es_a3_celda", "es_prestacion", "grupo_sala", "info_salas", "nombre_de", "prioridad_act",
    "sala_para_texto", "semestre_de", "severidad", "sobra", "texto_paralelo",
]
