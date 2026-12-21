"""Fotografía: qué paralelo toma cada alumno simulado (R-FOT-01…03, HANDOFF §5.2).

Origen: PF_Todo.gs › PF_Indice (l. 357-560). Se reproduce el original tal cual
(specs/fotografia/SPEC.md):

- un solo ``mulberry32(cfg.semilla)`` para todos los alumnos, y solo lo consume
  ``barajar`` dentro de la mejora local;
- cursos ordenados (estable) por cantidad de paralelos; paralelos ordenados (estable)
  por ocupación; backtracking con poda ``choques + nuevos >= mejor``;
- la mejora local nunca agrega choques y acepta solo si baja estrictamente la ventana.

Las máscaras de 32 bits del original (``lo``/``hi``) son aquí un solo ``int``; un bloque
``NaN`` cuenta como el 32 y uno decimal se trunca, como en JS (``_ranura``).
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Callable, Mapping, MutableMapping, MutableSequence, Sequence
from typing import Any

from motor.azar import barajar, mulberry32
from motor.catalogo import (ParaleloInvalido, ceros, claves_texto, normalizacion_de, sumar_bloques, sumar_ocupacion,
                            texto)
from motor.config import config_por_defecto
from motor.constantes import TOTAL_BLOQUES
from motor.fotografia.enteros import (Memo, VentanaRapida, busqueda_enteros, enteros, nuevo_memo, sumar,
                                     sumar_ocupacion_rapida)
from motor.fotografia.enteros import ranuras as ranuras_de
from motor.fotografia.lectura import _bloques, _es_propia_o_falta, _identicos, _indice_conteo
from motor.formato import largo_js, numero_js
from motor.metricas import VENTANAS_ANTIGUO, modo_ventanas_de_config, ventana_de_conteos
from motor.objeto_js import (clave_js, en_objeto, indice_js, leer, ordenar_claves, recorrer_js,
                              verdadero)

Fotografia = list[list[Any]]

# ``length`` de cada función de Object.prototype (``__proto__`` no tiene). En
# ``cursoParalelos[c] && cursoParalelos[c].length`` las de largo ≥ 1 pasan el filtro y
# luego ``.slice()`` lanza TypeError en JS (comprobado en Node).
_LARGO_PROTOTIPO: Mapping[str, int | None] = {
    "constructor": 1, "__defineGetter__": 2, "__defineSetter__": 2, "hasOwnProperty": 1,
    "__lookupGetter__": 1, "__lookupSetter__": 1, "isPrototypeOf": 1, "propertyIsEnumerable": 1,
    "toString": 0, "valueOf": 0, "__proto__": None, "toLocaleString": 0,
}


def _paralelos(curso_paralelos: Mapping[str, Any], k: str) -> list[Any]:
    """``cursoParalelos[curso].slice()``: TypeError si no es una lista, como en JS."""
    v = curso_paralelos.get(k)
    if not isinstance(v, (list, tuple)):
        raise TypeError(f"cursoParalelos[{k!r}].slice is not a function")
    return list(v)


def _tiene_paralelos(curso_paralelos: Mapping[str, Any], k: str) -> bool:
    """``cursoParalelos[c] && cursoParalelos[c].length``, con el prototipo de JS."""
    if k not in curso_paralelos and k in _LARGO_PROTOTIPO:
        return bool(_LARGO_PROTOTIPO[k])  # pasa el filtro y después lanza (ver _paralelos)
    v = curso_paralelos.get(k)
    if not verdadero(v):
        return False
    if isinstance(v, (list, tuple, str)):
        return largo_js(v) > 0 if isinstance(v, str) else len(v) > 0
    if isinstance(v, Mapping):  # su "length" crudo; si es verdadero, .slice() lanza después
        return verdadero(leer({clave_js(c): x for c, x in v.items()}, "length"))
    return False  # un número o un bool: sin length


def _carga(ocupacion: Mapping[str, Any], p: object) -> float:
    """``ocupacion[p] || 0`` como número, para el comparador ``a - b`` de JS."""
    k = clave_js(p)
    v = ocupacion.get(k)
    if type(v) is int:  # vía rápida: un int propio es su número (0 si es 0)
        return v
    _es_propia_o_falta(ocupacion, k, "ocupación del paralelo")
    if not verdadero(v):
        return 0
    n = v if isinstance(v, numbers.Real) and not isinstance(v, bool) else numero_js(v)
    if math.isnan(n):  # el orden dependería del sort de V8
        raise NotImplementedError(f"ocupación no numérica de {k!r}: {v!r}")
    return n


def cursos_por_alumno(datos_matricula: Sequence[Any], catalogo: Mapping[str, Any],
                      config: Mapping[str, Any] | None = None) -> list[list[str]]:
    """Asignaturas del catálogo que pide cada alumno, sin repetir y en el orden de la celda.

    ``datos_matricula`` es la matriz de PREDICCION ya armada: la fila 0 es el encabezado
    y las asignaturas van en la columna 1, separadas por coma (con V-02 la importación
    lee por encabezado y entrega esta misma matriz). Cada asignatura pasa por
    ``normalizar_curso`` con ``config["corregirSiglasConGuion"]`` y debe estar en
    ``catalogo["setAsignaturas"]``.

    El modo de la normalización es el del catálogo (Sesión RC1b). En ``"v09"``, una sigla con
    ``ParaleloInvalido`` (``FIN100-1401``) se salta, como una que no está en el catálogo;
    ``siglas_invalidas`` la informa (V-03) [PROP].

    Origen: PF_Todo.gs › pfCursosPorAlumno_
    """
    cfg = config if verdadero(config) else config_por_defecto()
    asignaturas = catalogo["setAsignaturas"]
    corregir = verdadero(cfg.get("corregirSiglasConGuion"))
    norm = normalizacion_de(catalogo)
    salida: list[list[str]] = []
    # datosMatricula se recorre con length y fila[1] es un acceso directo: un dict sin
    # length también tiene clave "1" (pendiente R2-H4, cerrado el 2026-12-11).
    for fila in recorrer_js(datos_matricula)[1:]:
        materias = texto(indice_js(fila if verdadero(fila) else [], 1)).split(",")
        vistos: dict[str, bool] = {}
        cursos: list[str] = []
        for materia in materias:
            try:
                curso = norm.curso_matricula(materia, asignaturas, corregir)
            except ParaleloInvalido:
                continue  # solo en "v09": la informa siglas_invalidas
            # vistos[curso] también hereda del prototipo: "constructor" nunca entra.
            if curso and verdadero(leer(asignaturas, curso)) and not en_objeto(curso, vistos):
                vistos[curso] = True
                cursos.append(curso)
        salida.append(cursos)
    return salida


def siglas_invalidas(datos_matricula: Sequence[Any], catalogo: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Siglas de la matrícula que ``cursos_por_alumno`` salta por ``ParaleloInvalido``
    (``FIN100-1401``, B-01), para el aviso (V-03): ``[{fila, texto, motivo}]``, con ``fila`` el
    índice en ``datos_matricula``. Vacía en modo antiguo. Sesión RC1b [PROP]: la fotografía, que
    es quien normaliza la matrícula, captura el error; la 13b lo muestra.
    """
    norm = normalizacion_de(catalogo)
    salida: list[dict[str, Any]] = []
    if norm.es_antigua:
        return salida
    filas = recorrer_js(datos_matricula)
    for i in range(1, len(filas)):
        fila = filas[i]
        for materia in texto(indice_js(fila if verdadero(fila) else [], 1)).split(","):
            try:
                norm.curso_matricula(materia, None, False)
            except ParaleloInvalido as e:
                salida.append({"fila": i, "texto": e.texto, "motivo": e.motivo})
    return salida


def backtrack(cursos: Sequence[object], curso_paralelos: Mapping[str, Any],
              bloques_por_paralelo: Mapping[str, Any], ocupacion: Mapping[str, Any], *,
              memo: Memo | None = None) -> dict[str, Any]:
    """Paralelo por curso con el menor número de choques (branch and bound).

    Devuelve lo que el original deja en ``mejor``: ``{"choques", "path"}``, con
    ``path`` = ``{curso: paralelo}`` en el orden de claves de JS. Recorre igual que la recursión del original, pero
    con una pila explícita (no depende del límite de recursión de Python):
    - los paralelos de cada curso, ordenados de forma estable por ``ocupacion[p] || 0``
      (la ocupación no cambia durante la búsqueda, así que se ordenan una vez);
    - los choques se cuentan bloque a bloque contra lo ya ocupado, incluidos los del
      mismo paralelo;
    - se poda con ``choques + nuevos >= mejor`` y el mejor empieza en infinito: la
      primera rama completa gana, y solo la reemplaza una con menos choques.

    ``memo`` (de ``nuevo_memo``): guarda las ranuras de cada paralelo entre alumnos.

    Origen: PF_Todo.gs › pfBacktrack_
    """
    claves = [clave_js(c) for c in cursos]
    opciones: list[list[tuple[Any, list[int]]]] = []
    for k in claves:
        lista = _paralelos(curso_paralelos, k)
        # Con un solo paralelo, el sort de JS no llama al comparador (revisión, H3).
        orden = sorted(lista, key=lambda p: _carga(ocupacion, p)) if len(lista) > 1 else lista
        opciones.append([(p, ranuras_de(bloques_por_paralelo, p, memo)) for p in orden])
    n = len(claves)
    mejor: dict[str, Any] = {"choques": math.inf, "path": None}
    elegidos: list[Any] = [None] * n
    pila: list[list[int]] = [[0, 0, 0, 0]]  # [posición, máscara, choques, siguiente opción]
    while pila:
        marco = pila[-1]
        pos, mascara, choques_actuales, i = marco
        if pos >= n:
            path: dict[str, Any] = {}
            for j in range(n):
                path[claves[j]] = elegidos[j]
            # Claves de índice entero primero, como el objeto de JS (revisión, H1).
            mejor["choques"], mejor["path"] = choques_actuales, ordenar_claves(path)
            pila.pop()
            continue
        if i >= len(opciones[pos]):
            pila.pop()
            continue
        marco[3] = i + 1
        idp, ranuras = opciones[pos][i]
        nuevos, nueva = 0, mascara
        for r in ranuras:
            bit = 1 << r
            if nueva & bit:
                nuevos += 1
            nueva |= bit
        if choques_actuales + nuevos >= mejor["choques"]:
            continue
        elegidos[pos] = idp
        pila.append([pos + 1, nueva, choques_actuales + nuevos, 0])
    return mejor


def busqueda_local(cursos: Sequence[object], asignacion: MutableMapping[str, Any],
                   conteos: MutableSequence[Any], ocupacion: MutableMapping[str, Any],
                   curso_paralelos: Mapping[str, Any], bloques_por_paralelo: Mapping[str, Any],
                   ventana_ideal: object, rnd: Callable[[], float], *,
                   modo_ventanas: str = VENTANAS_ANTIGUO, memo: Memo | None = None) -> None:
    """Mejora local de las ventanas del alumno, sin agregar choques (R-FOT-03).

    Baraja los cursos con ``rnd`` (consume ``len(cursos) − 1`` números) y, mientras
    haya mejora, prueba para cada curso los otros paralelos en el orden del catálogo:
    salta los que caen en un bloque ya ocupado y acepta el primero que baja
    **estrictamente** la ventana penalizada. Cambia ``asignacion``, ``conteos`` y
    ``ocupacion`` en el sitio. ``modo_ventanas``: el de ``motor.metricas.modo`` (RC3).

    Con conteos ``int`` (siempre, desde ``asignar_alumno``) va por la vía rápida
    (``fotografia.enteros`` y las casillas de ``memo``), que da lo mismo (Sesión Rendimiento).

    Origen: PF_Todo.gs › pfBusquedaLocal_
    """
    orden = barajar(list(cursos), rnd)
    if enteros(conteos):
        busqueda_enteros(orden, asignacion, conteos, ocupacion, curso_paralelos, bloques_por_paralelo,
                          VentanaRapida(ventana_ideal, modo_ventanas), memo)
        return
    mejora = True
    while mejora:
        mejora = False
        for curso in orden:
            k = clave_js(curso)
            id_actual = leer(asignacion, k)
            if not verdadero(id_actual):
                continue
            v_actual = ventana_de_conteos(conteos, ventana_ideal, modo_ventanas=modo_ventanas)
            bloques_actuales = _bloques(bloques_por_paralelo, id_actual)
            sumar_bloques(conteos, bloques_actuales, -1)
            candidatos = curso_paralelos.get(k) if verdadero(curso_paralelos.get(k)) else []
            aceptado = False
            for id_nuevo in candidatos:
                if _identicos(id_nuevo, id_actual):
                    continue
                bn = _bloques(bloques_por_paralelo, id_nuevo)
                if any((i := _indice_conteo(b)) is not None and conteos[i] > 0 for b in bn):
                    continue
                sumar_bloques(conteos, bn, 1)
                if ventana_de_conteos(conteos, ventana_ideal, modo_ventanas=modo_ventanas) < v_actual:
                    asignacion[k] = id_nuevo
                    sumar_ocupacion(ocupacion, id_actual, -1)
                    sumar_ocupacion(ocupacion, id_nuevo, 1)
                    mejora = aceptado = True
                    break
                sumar_bloques(conteos, bn, -1)
            if not aceptado:
                sumar_bloques(conteos, bloques_actuales, 1)


def asignar_alumno(crudos: object, curso_paralelos: Mapping[str, Any], bloques_por_paralelo: Mapping[str, Any],
                   ocupacion: MutableMapping[Any, Any], config: Mapping[str, Any],
                   rnd: Callable[[], float], *, memo: Memo | None = None) -> list[Any]:
    """Paralelos de un alumno: backtracking sobre choques y luego mejora local.

    Ignora los cursos sin paralelos, ordena el resto (estable) por cantidad de
    paralelos, elige con ``backtrack`` y, si ``config["usarBusquedaLocal"]``, mejora
    las ventanas (en el modo de ``config["modoVentanas"]``, RC3). Suma al alumno en ``ocupacion`` (en el sitio; sus claves pasan a
    texto, convención de la Sesión 5, y quedan en el orden de JS) y devuelve los paralelos en el orden de los
    cursos ordenados. Es la misma pieza que usa la reubicación tras mover una clase.

    Un curso que en JS es una función de ``Object.prototype`` con ``length`` ≥ 1
    (``constructor``…) lanza ``TypeError``, como el original.

    ``memo`` (``nuevo_memo()``, Sesión Rendimiento): lo que no cambia entre alumnos repartidos
    sobre el mismo ``bloques_por_paralelo``; pásalo solo con ese mismo dict, y con una ``ocupacion``
    a la que entre llamadas solo se le sumen claves de texto (``sumar_ocupacion``). No cambia el resultado.

    Origen: PF_Todo.gs › pfAsignarAlumno_
    """
    if memo is not None and memo.get("ocupacion") is ocupacion:
        convertidas = False  # ya eran texto en la llamada anterior, y aquí solo se agregan claves de texto
    else:
        convertidas = not all(isinstance(k, str) for k in ocupacion)
        claves_texto(ocupacion)
        if memo is not None:
            memo["ocupacion"] = ocupacion  # type: ignore[assignment]
    antes = len(ocupacion)
    cursos = [c for c in recorrer_js(crudos) if _tiene_paralelos(curso_paralelos, clave_js(c))]
    if not cursos:
        return []
    for c in cursos:  # en JS lanza al llegar a ese curso; la rama inicial los recorre todos
        _paralelos(curso_paralelos, clave_js(c))
    cursos.sort(key=lambda c: len(curso_paralelos[clave_js(c)]))

    mejor = backtrack(cursos, curso_paralelos, bloques_por_paralelo, ocupacion, memo=memo)
    path = mejor["path"] or {}
    asignacion: dict[str, Any] = {}
    conteos = ceros(TOTAL_BLOQUES)
    for c in cursos:
        idp = leer(path, clave_js(c))
        if not verdadero(idp):
            continue
        asignacion[clave_js(c)] = idp
        sumar_ocupacion_rapida(ocupacion, idp, 1)
        sumar(conteos, bloques_por_paralelo, idp, 1, memo)

    if verdadero(config.get("usarBusquedaLocal")):
        busqueda_local(cursos, asignacion, conteos, ocupacion, curso_paralelos,
                       bloques_por_paralelo, config.get("ventanaIdeal"), rnd,
                       modo_ventanas=modo_ventanas_de_config(config), memo=memo)

    # Un paralelo nuevo, o claves que no eran texto (revisión, H2): vuelven al orden de JS.
    if convertidas or len(ocupacion) != antes:
        ordenada = ordenar_claves(ocupacion)
        ocupacion.clear()
        ocupacion.update(ordenada)
    return [p for c in cursos if verdadero(p := leer(asignacion, clave_js(c)))]


def construir_fotografia(cursos_alumnos: Sequence[object], catalogo: Mapping[str, Any],
                         config: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Fotografía del semestre: ``{"fotografia": [[paralelo, …], …], "ocupacion": {…}}``.

    ``cursos_alumnos`` es lo que da ``cursos_por_alumno`` (un alumno ``None`` o vacío
    queda sin carga). La ocupación empieza con todos los paralelos del catálogo en 0 y
    está en alumnos simulados. Un solo ``mulberry32(config["semilla"])`` para todos los
    alumnos, en orden (R-FOT-01).

    Origen: PF_Todo.gs › pfConstruirFotografia_
    """
    cfg = config if verdadero(config) else config_por_defecto()
    ocupacion: dict[str, Any] = {}
    for p in catalogo["paralelos"]:
        k = clave_js(p)
        if k != "__proto__":  # JS ignora asignar un número a __proto__
            ocupacion[k] = 0
    rnd = mulberry32(cfg.get("semilla"))
    memo = nuevo_memo()  # los bloques del catálogo no cambian mientras se reparte
    fotografia: Fotografia = []
    for crudos in recorrer_js(cursos_alumnos):
        fotografia.append(asignar_alumno(crudos if verdadero(crudos) else [], catalogo["cursoParalelos"],
                                         catalogo["bloquesPorParalelo"], ocupacion, cfg, rnd, memo=memo))
    return {"fotografia": fotografia, "ocupacion": ordenar_claves(ocupacion)}
