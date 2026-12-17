"""Recursos: profesores, disponibilidad y conflictos de un movimiento (PF_Recursos).

HANDOFF §4.5 (R-PRO-01…04) y §4.6 (R-MOV-04). Sesión 9; specs/vigencia-recursos/SPEC.md.
Reproduce el comportamiento **antiguo**, que es la referencia de paridad:

- El texto de profesores «A, B» se lee con R-PRO-02 (cátedra y taller). V-10 (profesor por
  actividad) está en ``profesor_actividad.py`` (Sesión RC5): ``construir_recursos(tabla=…)``.
- Los conflictos son avisos (textos) en el orden del original. El tipo duro o blando de
  V-07 tampoco se implementa todavía.

Decisiones de traducción [PROP, SPEC vigencia-recursos]:
- ``construir_recursos`` no muta el catálogo. El original escribe ``it.profesores`` en las
  entradas del catálogo; aquí ``entradasPorParalelo`` lleva copias con ``profesores`` al
  final (el JSON es el mismo que el de JS).
- El respaldo ``PF_MEMO.config.horasMallas`` (cuando no llega ``horasMallas``) no existe en
  el motor: quien llama pasa ``cfg["horasMallas"]`` (backend/app, Sesión 13).
- Claves de ``disponibilidad``: ids de bloque ``int`` (convención de bloques). Las demás,
  texto. Los dicts salen con el orden de claves de JS (``ordenar_claves``).
- Una clave del prototipo de JS (``constructor``) como paralelo o clave de
  ``profesorEnBloque`` lanza ``NotImplementedError``: inalcanzable desde el catálogo
  (los paralelos llevan guion y las claves de ``profesorEnBloque``, «|»).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo.grilla import bloque_valido, celda, fila_de, id_bloque
from motor.catalogo.modo import NORMALIZACION_ANTIGUA, Normalizacion, normalizacion_de
from motor.catalogo.normalizacion import normalizar_dia, texto
from motor.constantes import DIAS
from motor.formato import colapsar_espacios_js, numero_js, orden_utf16_js, texto_js
from motor.objeto_js import PROTOTIPO, clave_js, igual_estricto, leer, ordenar_claves, recorrer_js, verdadero

Recursos = dict[str, Any]

# Origen: PF_Todo.gs › PF_ACTIVIDADES_CON_PROFESOR (R-PRO-01: las ayudantías no atan al profesor).
ACTIVIDADES_CON_PROFESOR: Mapping[str, bool] = {"CATEDRA": True, "TALLER": True, "LABORATORIO": True}

_DIACRITICOS = re.compile("[̀-ͯ]")


# --- ayudantes de JS ---

def _con_profesor(actividad: object) -> bool:
    """``PF_ACTIVIDADES_CON_PROFESOR[actividad]`` es verdadero (también una clave del prototipo)."""
    return verdadero(leer(ACTIVIDADES_CON_PROFESOR, clave_js(actividad)))


def _propia(d: Mapping[str, Any], k: object) -> Any:
    """``d[k]`` de un índice del motor: el valor propio o ``None`` (undefined)."""
    clave = clave_js(k)
    if clave in d:
        return d[clave]
    if clave in PROTOTIPO:
        raise NotImplementedError(f"clave del prototipo de JS {clave!r} (SPEC vigencia-recursos)")
    return None


def _de_bloque(d: Mapping[Any, Any], bloque: object) -> Any:
    """``d[bloque]`` con ids ``int``: ``4``, ``4.0`` y ``"4"`` son la misma clave en JS."""
    if isinstance(bloque, int) and not isinstance(bloque, bool) and bloque in d:
        return d[bloque]
    clave = clave_js(bloque)
    for k, v in d.items():
        if clave_js(k) == clave:
            return v
    return None


def _mayor_que_cero(v: object) -> bool:
    """``v > 0`` de JS para un valor de MALLAS (undefined y null dan falso)."""
    return v is not None and numero_js(v) > 0


# --- funciones portadas ---

def profesores_de_clase(texto_profesores: object, actividad: object, con_taller: object) -> list[str]:
    """Profesores de una clase según su actividad (R-PRO-01 y R-PRO-02, antes [OBS]).

    Las ayudantías no cuentan. Con taller, «A, B» es A en cátedra y laboratorio y B en
    taller (con un nombre, de todo); sin taller, todos los nombres son de la cátedra.
    Se descartan los vacíos y «()».

    Origen: PF_Todo.gs › pfProfesoresDeClase_
    """
    if not _con_profesor(actividad):
        return []
    t = texto(texto_profesores)
    if not t or t == "()":
        return []
    partes = [p for p in (texto(x) for x in t.split(",")) if p and p != "()"]
    if not partes:
        return []
    if not verdadero(con_taller):
        return partes
    if actividad == "TALLER":
        return [partes[1] if len(partes) > 1 else partes[0]]
    return [partes[0]]


def paralelos_con_taller(entradas: Sequence[Mapping[str, Any]] | None,
                         horas_mallas: Mapping[str, Any] | None, *,
                         normalizacion: Normalizacion = NORMALIZACION_ANTIGUA) -> dict[str, bool]:
    """Paralelos de asignaturas con taller: una clase TALLER no réplica en la grilla, o
    MALLAS con horas de taller (> 0) para su asignatura. ``normalizacion``: la del
    catálogo (Sesión RC1b), para sacar la asignatura de cada paralelo.

    Origen: PF_Todo.gs › pfParalelosConTaller_
    """
    lista = entradas or []
    asig: dict[str, bool] = {}
    con: dict[str, bool] = {}
    for e in lista:
        if e.get("actividad") == "TALLER" and not verdadero(e.get("replica")):
            asig[clave_js(normalizacion.curso(e.get("paralelo")))] = True
    horas = horas_mallas if verdadero(horas_mallas) else {}
    for e in lista:
        c = clave_js(normalizacion.curso(e.get("paralelo")))
        de_curso = leer(horas, c) if isinstance(horas, Mapping) else None
        if not verdadero(de_curso):
            de_curso = {}
        taller = leer(de_curso, "TALLER") if isinstance(de_curso, Mapping) else None
        if verdadero(leer(asig, c)) or _mayor_que_cero(taller):
            con[clave_js(e.get("paralelo"))] = True
    return ordenar_claves(con)


def nombre_comparable(nombre: object) -> str:
    """«María  GónzaléZ » → «MARIA GONZALEZ»: mayúsculas, espacios simples, sin tildes. Conserva la Ñ.

    Origen: PF_Todo.gs › pfNombreComparable_
    """
    t = colapsar_espacios_js(texto(nombre).upper()).replace("Ñ", "\u0000")
    t = _DIACRITICOS.sub("", unicodedata.normalize("NFD", t))
    return t.replace("\u0000", "Ñ")


def buscar_columna(encabezado: object, texto_buscado: str) -> int:
    """Primera columna cuyo encabezado es ``texto_buscado`` (sin distinguir mayúsculas); −1 si no hay.

    Origen: PF_Todo.gs › pfBuscarColumna_
    """
    for c, valor in enumerate(recorrer_js(encabezado)):
        if texto(valor).upper() == texto_buscado.upper():
            return c
    return -1


def separar_iniciales(valor: object) -> list[str]:
    """«a, b ,,c» → ``["A", "B", "C"]``: siglas de una celda de disponibilidad.

    Origen: PF_Todo.gs › pfSepararIniciales_
    """
    return [v.upper() for v in (texto(p) for p in texto(valor).split(",")) if v]


def construir_recursos(datos: Sequence[Any], catalogo: Mapping[str, Any],
                       horas_mallas: Mapping[str, Any] | None = None,
                       tabla: Mapping[str, Mapping[str, Any]] | None = None) -> Recursos:
    """Índices de recursos (R-PRO-03): disponibilidad por bloque, diccionario sigla ↔ nombre,
    profesor ocupado por bloque, entradas por paralelo y paralelos con taller.

    ``disponibilidad[id][sigla]`` sale de las columnas «Disponibilidad» y «Disponibilidad
    Agregados»; el diccionario, de «sigla» y «profesor» desde la fila 3. No muta ``datos``
    ni ``catalogo``. ``tabla`` (V-10, Sesión RC5): la de ``profesor_actividad``; manda sobre
    R-PRO-02 en las clases que nombra. Sin ella, el original.

    Origen: PF_Todo.gs › pfRecursos_
    """
    encabezado = fila_de(datos, 1)
    col_disp = buscar_columna(encabezado, "Disponibilidad")
    col_disp_agr = buscar_columna(encabezado, "Disponibilidad Agregados")
    col_sigla = buscar_columna(encabezado, "sigla")
    col_profesor = buscar_columna(encabezado, "profesor")

    sigla_por_nombre: dict[str, str] = {}
    nombre_por_sigla: dict[str, str] = {}
    if col_sigla >= 0 and col_profesor >= 0:
        for i in range(2, len(datos)):
            fila = fila_de(datos, i)
            sigla = texto(celda(fila, col_sigla)).upper()
            nombre = texto(celda(fila, col_profesor)).upper()
            if sigla and nombre:
                sigla_por_nombre[nombre_comparable(nombre)] = sigla
                nombre_por_sigla[sigla] = nombre

    disponibilidad: dict[int | str, dict[str, bool]] = {}
    for f in range(1, len(datos)):
        fila = fila_de(datos, f)
        dia = normalizar_dia(celda(fila, 0))
        bloque_texto = texto(celda(fila, 2))
        if dia not in DIAS or not bloque_valido(bloque_texto):
            continue
        del_bloque = disponibilidad.setdefault(id_bloque(dia, bloque_texto), {})
        listas: list[str] = []
        if col_disp >= 0:
            listas += separar_iniciales(celda(fila, col_disp))
        if col_disp_agr >= 0:
            listas += separar_iniciales(celda(fila, col_disp_agr))
        for sigla in listas:
            del_bloque[sigla] = True

    profesor_en_bloque: dict[str, list[str]] = {}
    entradas_por_paralelo: dict[str, list[dict[str, Any]]] = {}
    entradas = catalogo.get("entradas") or []
    con_taller = paralelos_con_taller(entradas, horas_mallas, normalizacion=normalizacion_de(catalogo))
    for it in entradas:
        paralelo = clave_js(it["paralelo"])
        lista = _propia(entradas_por_paralelo, paralelo)
        if lista is None:
            lista = entradas_por_paralelo[paralelo] = []
        if verdadero(it.get("replica")):
            lista.append(it)
            continue
        copia = dict(it)
        copia["profesores"] = profesores_de_clase(it.get("profesor"), it.get("actividad"), leer(con_taller, paralelo))
        if tabla:
            from motor.profesor_actividad import aplicar_tabla  # aquí: ese módulo importa este
            aplicar_tabla(copia, tabla)
        lista.append(copia)
        for profesor in copia["profesores"]:
            clave = texto_js(it["bloque"]) + "|" + profesor.upper()
            ocupados = profesor_en_bloque.setdefault(clave, [])
            if it["paralelo"] not in ocupados:
                ocupados.append(it["paralelo"])

    return {
        "disponibilidad": {b: ordenar_claves(s) for b, s in ordenar_claves(disponibilidad).items()},
        "siglaPorNombre": ordenar_claves(sigla_por_nombre),
        "nombrePorSigla": ordenar_claves(nombre_por_sigla),
        "profesorEnBloque": profesor_en_bloque,
        "entradasPorParalelo": ordenar_claves(entradas_por_paralelo),
        "conTaller": con_taller,
        "tieneDisponibilidad": col_disp >= 0 or col_disp_agr >= 0,
    }


def profesor_del_paralelo(recursos: Recursos | None, paralelo: str) -> dict[str, Any]:
    """Quién dicta el paralelo según sus clases de cátedra, taller o laboratorio.

    ``sinProfesor`` es verdadero si alguna de esas clases no tiene profesor: entonces
    ``conflictos`` no puede objetar nada y la interfaz debe decirlo.

    No recibe el modo de la normalización (revisión de la Sesión RC1b, H5): sin ``conTaller``,
    ``paralelos_con_taller`` ve solo las entradas de este paralelo, cuya asignatura es la misma
    en cualquier modo, así que el resultado no cambia.

    Origen: PF_Todo.gs › pfProfesorDelParalelo_
    """
    entradas = (_propia(recursos["entradasPorParalelo"], paralelo) if verdadero(recursos) else None) or []
    con_taller = recursos.get("conTaller") if verdadero(recursos) else None
    if not verdadero(con_taller):
        # Un solo paralelo: el modo no cambia nada (H5); se pasa explícito para la prueba de llamados.
        con_taller = paralelos_con_taller(entradas, None, normalizacion=NORMALIZACION_ANTIGUA)
    profesores: list[str] = []
    por_actividad: dict[str, list[str]] = {}
    sin_profesor = con_actividad = False
    for it in entradas:
        actividad = it.get("actividad")
        if not _con_profesor(actividad) or verdadero(it.get("replica")):
            continue
        con_actividad = True
        ps = it["profesores"] if verdadero(it.get("profesores")) else profesores_de_clase(
            it.get("profesor"), actividad, leer(con_taller, clave_js(paralelo)))
        if not ps:
            sin_profesor = True
            continue
        clave = clave_js(actividad)
        if clave not in por_actividad and clave in PROTOTIPO:
            raise TypeError("l.indexOf is not a function")  # porActividad[act] es una función heredada
        for p in ps:
            if p not in profesores:
                profesores.append(p)
            lista = por_actividad.setdefault(clave, [])
            if p not in lista:
                lista.append(p)
    return {"profesores": profesores, "sinProfesor": con_actividad and sin_profesor, "porActividad": por_actividad}


def otros_en(mapa: Mapping[str, list[str]], clave: str, paralelo: str) -> list[str]:
    """Paralelos de ``mapa[clave]`` distintos de ``paralelo``, sin repetir.

    Origen: PF_Todo.gs › pfOtrosEn_
    """
    otros: list[str] = []
    for p in _propia(mapa, clave) or []:
        if not igual_estricto(p, paralelo) and p not in otros:
            otros.append(p)
    return otros


def conflictos_con_codigo(recursos: Recursos, paralelo: str, bloque_desde: object, bloque_hasta: object,
                          profesor_supuesto: str | None = None) -> list[dict[str, Any]]:
    """Los conflictos de ``conflictos``, en el mismo orden, con su código.

    ``[{codigo, texto, profesor, paralelos?}]``: ``codigo`` es ``no_disponible`` («{P} no
    está disponible en ese bloque») u ``ocupado`` («{P} ya hace clases ahí (…)», con
    ``paralelos``). Así la validación de un cambio (Sesión 11) y las sugerencias detalladas
    (Sesión 10) no repiten este recorrido (aviso 3 de la revisión de la Sesión 10).

    Origen: PF_Todo.gs › pfConflictos_
    """
    salida: list[dict[str, Any]] = []
    vistos: set[str] = set()
    con_taller = recursos.get("conTaller")
    con_taller = con_taller if verdadero(con_taller) else {}
    for it in _propia(recursos["entradasPorParalelo"], paralelo) or []:
        if not igual_estricto(it.get("bloque"), bloque_desde):
            continue
        actividad = it.get("actividad")
        if verdadero(it.get("replica")) or not _con_profesor(actividad):
            continue
        taller = leer(con_taller, clave_js(paralelo))
        de_clase = it["profesores"] if verdadero(it.get("profesores")) else profesores_de_clase(
            it.get("profesor"), actividad, taller)
        if not de_clase and verdadero(profesor_supuesto):
            de_clase = profesores_de_clase(profesor_supuesto, actividad, taller)
        for profesor in de_clase:
            nombre = profesor.upper()
            sigla = sigla_de_profesor(recursos, nombre)
            disp = _de_bloque(recursos["disponibilidad"], bloque_hasta) or {}
            if verdadero(recursos.get("tieneDisponibilidad")) and sigla and not verdadero(leer(disp, sigla)):
                m1 = profesor + " no está disponible en ese bloque"
                if m1 not in vistos:
                    vistos.add(m1)
                    salida.append({"codigo": "no_disponible", "texto": m1, "profesor": profesor})
            ocupado = otros_en(recursos["profesorEnBloque"], texto_js(bloque_hasta) + "|" + nombre, paralelo)
            if ocupado:
                m2 = profesor + " ya hace clases ahí (" + ", ".join(ocupado) + ")"
                if m2 not in vistos:
                    vistos.add(m2)
                    salida.append({"codigo": "ocupado", "texto": m2, "profesor": profesor, "paralelos": ocupado})
    return salida


def conflictos(recursos: Recursos, paralelo: str, bloque_desde: int, bloque_hasta: int,
               profesor_supuesto: str | None = None) -> list[str]:
    """Qué se rompe si el paralelo se mueve de ``bloque_desde`` a ``bloque_hasta`` (R-MOV-04, antes [OBS]).

    Por cada profesor de sus clases (no réplicas, con profesor) en el bloque de origen, en
    este orden y sin repetir: «{P} no está disponible en ese bloque» (tiene sigla y no está
    en la disponibilidad del destino) y «{P} ya hace clases ahí ({paralelos})». Sin profesor
    en la hoja se usa ``profesor_supuesto``. Todos son avisos; la clave protegida la agrega
    quien llama (``pfSugerencias_``, Sesión 10). Con el código de cada uno:
    ``conflictos_con_codigo``.

    Origen: PF_Todo.gs › pfConflictos_
    """
    return [c["texto"] for c in conflictos_con_codigo(recursos, paralelo, bloque_desde, bloque_hasta,
                                                       profesor_supuesto)]


def sigla_de_profesor(recursos: Recursos, nombre: object) -> str:
    """Sigla de un profesor por su nombre (sin tildes ni mayúsculas), o el texto mismo si ya
    es una sigla de la tabla; ``""`` si no tiene.

    Origen: PF_Todo.gs › pfSiglaDeProfesor_
    """
    n = texto(nombre).upper()
    sigla = leer(recursos["siglaPorNombre"], nombre_comparable(n))
    if verdadero(sigla):
        return sigla
    return n if verdadero(leer(recursos["nombrePorSigla"], n)) else ""


def puede_en_bloque(recursos: Recursos, nombre: object, id_bloque_destino: int) -> bool | None:
    """¿Puede el profesor en ese bloque? (R-PRO-04, antes [OBS]).

    ``None`` si la grilla no tiene columnas de disponibilidad; ``True`` si el profesor no
    tiene sigla (se considera disponible siempre); si no, según la lista del bloque.

    Origen: PF_Todo.gs › pfPuedeEnBloque_
    """
    if not verdadero(recursos.get("tieneDisponibilidad")):
        return None
    sigla = sigla_de_profesor(recursos, nombre)
    if not sigla:
        return True
    return verdadero(leer(_de_bloque(recursos["disponibilidad"], id_bloque_destino) or {}, sigla))


def lista_profesores(recursos: Recursos) -> list[dict[str, str]]:
    """Profesores de la tabla sigla/profesor, ordenados por nombre (en unidades UTF-16;
    los nombres iguales quedan en el orden de ``for…in``, porque el ``sort`` es estable).

    Origen: PF_Todo.gs › pfListaProfesores_
    """
    lista = [{"sigla": s, "nombre": n} for s, n in ordenar_claves(recursos["nombrePorSigla"]).items()]
    return sorted(lista, key=lambda p: orden_utf16_js(p["nombre"]))
