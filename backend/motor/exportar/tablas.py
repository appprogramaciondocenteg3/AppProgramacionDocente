"""Tabla de paralelos y horarios (R-EXP-01) y la semana como tabla (R-EXP-02).

HANDOFF §4.11; specs/diagnosticos-exportar/SPEC.md. Lo marcado en la interfaz llega en
``seleccion`` (``vista``, ``fuentesTabla``, ``camposTabla``, ``mov`` y ``asig`` del
navegador). Devuelve filas de texto; el archivo (XLSX, CSV) es de la API (Sesión 13).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from motor.catalogo import NORMALIZACION_ANTIGUA, Normalizacion, columnas_replica, normalizacion_de, texto
from motor.catalogo.grilla import celda
from motor.cambios.grilla import fila_js
from motor.constantes import BLOQUES_TEXTO, etiqueta_bloque
from motor.diagnosticos.comun import (SIN_CARRERA, cadena_js, carreras_de, entradas_con_profesores, es_a3, es_a3_celda,
                                      nombre_de, sala_para_texto, semestre_de, texto_paralelo)
from motor.diagnosticos.horas import paralelos_sin_clases
from motor.formato import ESPACIO_JS, cortar_js, numero_js, orden_utf16_js, recortar_js
from motor.movimientos.analisis import NOMBRE_ACTIVIDAD
from motor.movimientos.estado import sin_prototipo
from motor.objeto_js import PROTOTIPO, clave_js, igual_estricto, leer, ordenar_claves, ordenar_v8, verdadero
from motor.recursos import nombre_comparable, sigla_de_profesor

# Origen: PF_App.html (constantes de la tabla, l. 216-221 y 660-680).
INICIOS = ("08:50", "10:10", "11:30", "12:50", "15:00", "16:20", "17:40")
DURACION_BLOQUE = 70


def _hasta(h: str) -> str:
    m = int(h[:2]) * 60 + int(h[3:]) + DURACION_BLOQUE
    return f"{m // 60:02d}:{m % 60:02d}"


HORAS = tuple(h + " – " + _hasta(h) for h in INICIOS)  # «08:50 – 10:00»
DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes")
NOMBRES_CARRERA: Mapping[str, str] = {"ICD": "Ing. Civil en Ciencias de Datos", "ICI": "Ing. Civil Informática",
                                      "INF": "Ing. en Informática", "ICI_": "Ing. Civil Informática",
                                      "INF_": "Ing. de Ejecución Informática"}
DIAS_LARGOS: Mapping[str, str] = {"Lu": "Lunes", "Ma": "Martes", "Mi": "Miércoles", "Ju": "Jueves", "Vi": "Viernes"}
CAMPOS_TABLA = (("NOM", "Asignatura"), ("AUD", "Audiencias"), ("CAT1", "Cátedra 1"), ("CAT2", "Cátedra 2"),
                ("TAL", "Taller"), ("AYU", "Ayudantía"), ("LAB", "Laboratorio"), ("PROF", "Profesor"),
                ("MAIL", "Correo"))
# Los campos marcados por defecto (``camposTabla``).
CAMPOS_POR_DEFECTO: Mapping[str, bool] = {"UNA": False, "TIPOSALA": False, "MAIL": False, "NOM": True, "AUD": True,
                                          "CAT1": True, "CAT2": True, "TAL": True, "AYU": True, "LAB": False,
                                          "PROF": False, "SALA": False}
FUENTES_POR_DEFECTO: Mapping[str, bool] = {"AS": True, "PROF": True, "SALA": True}

# /^([A-Z]+)(.*)$/ de JS: «.» no cruza fines de línea.
_CODIGO = re.compile(r"([A-Z]+)([^\n\r  ]*)\Z")
_ESPACIOS = re.compile(ESPACIO_JS + "+")


def _nombre(mapa: Mapping[str, str], c: object) -> Any:
    """``MAPA[c] || c``."""
    k = clave_js(c)
    sin_prototipo(mapa, k, "carrera")
    return mapa.get(k) or c


def codigo_tabla(id_paralelo: str, *, normalizacion: Normalizacion = NORMALIZACION_ANTIGUA) -> str:
    """«IER010-32» → «IER 010-32»; «ICI1241-01» → «ICI 1241-1».

    ``normalizacion``: la del catálogo (Sesión RC1b), que pasa a ``texto_paralelo``.

    Origen: PF_App.html › codigoTabla
    """
    t = texto_paralelo(id_paralelo, normalizacion=normalizacion)
    m = _CODIGO.match(t)
    return m.group(1) + " " + m.group(2) if m else t


def _sin_repetir(nombres: Sequence[Any]) -> str:
    vistos: set[Any] = set()
    out = []
    for n in nombres:
        if n in vistos or (isinstance(n, str) and n in PROTOTIPO):  # vistos[n] de JS
            continue
        vistos.add(n)
        out.append(n)
    return ", ".join(out)


def carreras_tabla(config: Mapping[str, Any] | None, curso: str) -> str:
    """Las carreras de la asignatura con su nombre completo, sin repetir.

    Origen: PF_App.html › carrerasTabla
    """
    return _sin_repetir([_nombre(NOMBRES_CARRERA, c) for c in carreras_de(config, curso) if c != SIN_CARRERA])


def audiencias_tabla(config: Mapping[str, Any] | None, curso: str) -> str:
    """Las carreras de la columna Carrera más las de Audiencia, con su nombre completo.

    Origen: PF_App.html › audienciasTabla
    """
    aud = leer((config or {}).get("audienciasAsignaturas") or {}, clave_js(curso))
    cods = [c for c in carreras_de(config, curso) if c != SIN_CARRERA] + list(aud if verdadero(aud) else [])
    return _sin_repetir([_nombre(NOMBRES_CARRERA, c) for c in cods])


def _seleccion(seleccion: Mapping[str, Any] | None) -> dict[str, Any]:
    s = dict(seleccion or {})
    for k in ("asignaturas", "profesores", "salas"):
        s[k] = s.get(k) or {}
    s["fuentes"] = {**FUENTES_POR_DEFECTO, **(s.get("fuentes") or {})}
    s["campos"] = {**CAMPOS_POR_DEFECTO, **(s.get("campos") or {})}
    return s


def profesores_elegidos(seleccion: Mapping[str, Any]) -> list[Any]:
    """Los profesores marcados: el nombre guardado, o la clave si se guardó ``True``.

    Origen: PF_App.html › profesoresElegidos
    """
    return [k if v is True else v for k, v in ordenar_claves(seleccion.get("profesores") or {}).items()]


def profesores_de_la_clase(e: Mapping[str, Any], seleccion: Mapping[str, Any]) -> list[Any]:
    """Los profesores marcados que dictan la clase (sin ayudantías: no tienen profesores).

    Origen: PF_App.html › profesoresDeLaClase
    """
    marcados = profesores_elegidos(seleccion)
    if not marcados:
        return []
    buscados = [nombre_comparable(n) for n in marcados]
    return [x for x in e.get("profesores") or [] if nombre_comparable(x) in buscados]


def es_de_sala_marcada(grilla: Sequence[Any], e: Mapping[str, Any], seleccion: Mapping[str, Any]) -> bool:
    """La clase está en una sala marcada (o pide A3 y «A3» está marcada).

    Las claves de ``seleccion["salas"]`` son columnas, como texto (``"3"``, lo que llega en
    un JSON) o como ``int`` (la convención de los dicts de columnas): en JS ``vista.salas[3]``
    y ``vista.salas["3"]`` son la misma clave (revisión de la Sesión 12, H3).

    Origen: PF_App.html › esDeSalaMarcada
    """
    salas = {clave_js(k): v for k, v in (seleccion.get("salas") or {}).items()}
    return verdadero(salas.get(clave_js(e["columna"]))) or (verdadero(salas.get("A3")) and es_a3(grilla, e))


def sigla_de(recursos: Mapping[str, Any], nombre: str) -> str:
    """La sigla del diccionario, o las iniciales del nombre.

    Origen: PF_App.html › siglaDe
    """
    s = sigla_de_profesor(recursos, nombre)
    return s or "".join(cortar_js(x, 0, 1) for x in _ESPACIOS.split(nombre))


def _correos(directorio: Sequence[Mapping[str, Any]] | None) -> dict[str, Any]:
    """``directorio()``: nombre comparable → fila de DIRECTORIO (la última gana)."""
    return {nombre_comparable(x.get("nombre")): x for x in directorio or []}


def tabla_horarios(grilla: Sequence[Any], catalogo: Mapping[str, Any], recursos: Mapping[str, Any] | None,
                   config: Mapping[str, Any] | None, salas_info: Mapping[int, Mapping[str, Any]],
                   seleccion: Mapping[str, Any] | None = None,
                   directorio: Sequence[Mapping[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Un grupo por asignatura: ``{asignatura, encabezado, filas}``. Junta todas las clases
    de las asignaturas marcadas, las de los profesores marcados y las de las salas marcadas
    (cada fuente se puede quitar). Asignaturas por semestre y clave; paralelos por número
    (incluye los de CursosYProfes sin horario y los que no están en CursosYProfes); una fila
    por paralelo con el código («ICI 1241-1») y los campos marcados, todo texto.

    Origen: PF_App.html › tablaHorarios
    """
    s = _seleccion(seleccion)
    norm = normalizacion_de(catalogo)  # el modo con que se armó el catálogo (Sesión RC1b)
    campos_m = s["campos"]
    usar_as = verdadero(s["fuentes"].get("AS")) and len(s["asignaturas"]) > 0
    usar_prof = verdadero(s["fuentes"].get("PROF")) and len(profesores_elegidos(s)) > 0
    usar_sala = verdadero(s["fuentes"].get("SALA")) and len(s["salas"]) > 0
    set_as: dict[str, bool] = {x: True for x in s["asignaturas"]} if usar_as else {}
    por_clases: dict[str, bool] = {}
    entradas = entradas_con_profesores(catalogo, recursos)
    for e in entradas:
        if verdadero(e.get("replica")):
            continue
        if ((usar_prof and profesores_de_la_clase(e, s)) or (usar_sala and es_de_sala_marcada(grilla, e, s))):
            por_clases[e["paralelo"]] = True
            set_as[norm.curso(e["paralelo"])] = True

    def sem(a: str) -> float:
        n = numero_js(semestre_de(config, a))
        return n if verdadero(n) else 99

    def por_semestre(a: str, b: str) -> float:
        d = sem(a) - sem(b)  # Infinity - Infinity es NaN, que en JS es falso
        return d if d == d and d != 0 else (-1 if orden_utf16_js(a) < orden_utf16_js(b) else 1)

    asigs = ordenar_v8(list(ordenar_claves(set_as)), por_semestre, total=True)
    sin_h = paralelos_sin_clases(config, catalogo)
    replicas = columnas_replica(grilla, config)["replica"]
    clases: dict[str, list[dict[str, Any]]] = {}

    def anotar(p: str, id_bloque: Any, act: Any, col: int, prof: Any, de_marcados: Any, f_a3: Any,
               en_sala: Any) -> None:
        lista = clases.setdefault(p, [])
        if any(x["id"] == id_bloque and x["act"] == act for x in lista):
            return
        info = salas_info.get(col, {})
        lista.append({"id": id_bloque, "act": act,
                      "sala": (info.get("nombre") or "") + ("/A3" if es_a3_celda(grilla, f_a3, col) else ""),
                      "tipoSala": "Génesis" if verdadero(info.get("genesis")) else "Piscis", "profesor": prof,
                      "deMarcados": (de_marcados or []) if usar_prof else [], "enSala": usar_sala and bool(en_sala)})

    for e in entradas:
        if not verdadero(e.get("replica")):
            anotar(e["paralelo"], e["bloque"], e.get("actividad"), e["columna"], texto(e.get("profesor")),
                   profesores_de_la_clase(e, s), e["fila"], es_de_sala_marcada(grilla, e, s))
    for e in catalogo.get("excluidas") or []:
        if e["motivo"] != "paralelo" or e["columna"] in replicas:
            continue
        fila = fila_js(grilla, e["fila"]) or []
        anotar(e["paralelo"], e["bloque"], texto(celda(fila, e["columna"] + 1)).upper(), e["columna"],
               texto(celda(fila, e["columna"] + 2)), [], e["fila"], False)
    campos = [(k, n) for k, n in CAMPOS_TABLA if verdadero(campos_m.get(k))]
    correos = _correos(directorio)

    def horario(x: Mapping[str, Any]) -> str:
        et = etiqueta_bloque(x["id"])
        dia = DIAS_LARGOS.get(cortar_js(et, 0, 2)) or cortar_js(et, 0, 2)
        extra = []
        if verdadero(campos_m.get("SALA")) and x["sala"]:
            extra.append(x["sala"])
        if verdadero(campos_m.get("TIPOSALA")):
            extra.append(x["tipoSala"])
        return dia + " " + cortar_js(et, 3).replace(" ", "") + (" (" + " · ".join(extra) + ")" if extra else "")

    def num(p: str) -> float:
        n = numero_js(cortar_js(p, -2))
        return n if verdadero(n) else 0

    grupos = []
    for cur in asigs:
        ps = [p for p in ordenar_claves(clases) if norm.curso(p) == cur]
        for p in sin_h:
            if norm.curso(p) == cur and p not in ps:
                ps.append(p)
        completa = usar_as and verdadero(s["asignaturas"].get(cur))
        if not completa:
            ps = [p for p in ps if por_clases.get(p)]
        ps = ordenar_v8(ps, lambda x, y: (num(x) - num(y)) or (-1 if orden_utf16_js(x) < orden_utf16_js(y) else 1),
                        total=True)
        m = _CODIGO.match(cur)
        encabezado = ["Paralelos " + (m.group(1) + " " + m.group(2) if m else cur)] + [n for _, n in campos]
        filas = []
        for p in ps:
            cl = ordenar_v8(clases.get(p, []), lambda a, b: a["id"] - b["id"], total=True)
            if not completa:
                cl = [x for x in cl if x["deMarcados"] or x["enSala"]]

            def de(t: str, cl: list[dict[str, Any]] = cl) -> list[str]:
                return [horario(x) for x in cl if x["act"] == t]

            cat = de("CATEDRA")
            prof = next((x["profesor"] for x in cl if x["act"] != "AYUDANTIA" and x["profesor"]), "") or ""
            if not completa and usar_prof and all(x["deMarcados"] for x in cl):
                vistos: set[str] = set()
                nombres = []
                for n in (n for x in cl for n in x["deMarcados"]):
                    k = nombre_comparable(n)
                    if k not in vistos:
                        vistos.add(k)
                        nombres.append(n)
                prof = ", ".join(nombres)
            mails: list[Any] = []
            for x in prof.split(","):
                c = (correos.get(nombre_comparable(recortar_js(x))) or {}).get("correo") or ""
                if verdadero(c) and not any(igual_estricto(c, y) for y in mails):
                    mails.append(c)
            valor = {"NOM": nombre_de(config, cur), "AUD": audiencias_tabla(config, cur), "CAT1": cat[0] if cat else "",
                     "CAT2": " / ".join(cat[1:]), "TAL": " / ".join(de("TALLER")), "AYU": " / ".join(de("AYUDANTIA")),
                     "LAB": " / ".join(de("LABORATORIO")), "PROF": prof, "MAIL": ", ".join(cadena_js(x) for x in mails)}
            filas.append([codigo_tabla(p, normalizacion=norm)] + [valor[k] for k, _ in campos])
        grupos.append({"asignatura": cur, "encabezado": encabezado, "filas": filas})
    return grupos


def grupos_para_exportar(grupos: list[dict[str, Any]], seleccion: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Con «Una sola tabla» (``campos["UNA"]``): todos los paralelos bajo un encabezado.

    Origen: PF_App.html › gruposParaExportar
    """
    if not verdadero(_seleccion(seleccion)["campos"].get("UNA")) or not grupos:
        return grupos
    enc = ["Paralelo"] + grupos[0]["encabezado"][1:]
    return [{"asignatura": "", "encabezado": enc, "filas": [f for g in grupos for f in g["filas"]]}]


def clases_visibles(grilla: Sequence[Any], catalogo: Mapping[str, Any], recursos: Mapping[str, Any] | None,
                    seleccion: Mapping[str, Any] | None = None) -> dict[int, list[Any]]:
    """Las clases que se ven en la semana, por bloque: de las asignaturas, profesores o salas
    marcados, la clase que se mueve (``paralelo_movido``) o el paralelo al que se le
    agregan clases (``paralelo_asignado``). Con una combinación elegida (y nada que se
    mueva), solo sus paralelos y los de los profesores marcados.

    Origen: PF_App.html › clasesVisibles
    """
    s = _seleccion(seleccion)
    mov = s.get("paralelo_movido")
    asig = s.get("paralelo_asignado")
    comb = s.get("combinacion")
    por: dict[str, list[Any]] = {}
    norm = normalizacion_de(catalogo)
    for e in entradas_con_profesores(catalogo, recursos):
        cur = norm.curso(e["paralelo"])
        del_prof = bool(profesores_de_la_clase(e, s))
        mostrar = (verdadero(s["asignaturas"].get(cur)) or del_prof or es_de_sala_marcada(grilla, e, s)
                   or (mov is not None and e["paralelo"] == mov) or (asig is not None and e["paralelo"] == asig))
        if comb and mov is None and not verdadero((comb.get("paralelos") or {}).get(e["paralelo"])) and not del_prof:
            mostrar = False
        if mostrar:
            por.setdefault(clave_js(e["bloque"]), []).append(e)
    return {int(k): v for k, v in ordenar_claves(por).items()}


def semana_como_tabla(grilla: Sequence[Any], catalogo: Mapping[str, Any], recursos: Mapping[str, Any] | None,
                      salas_info: Mapping[int, Mapping[str, Any]],
                      seleccion: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """La semana visible como tabla: ``{encabezado: ["Bloque", "Lunes", …], filas}``, una
    fila por bloque y en cada celda sus clases (sin réplicas), una por línea:
    «ICI1241-01 cátedra · IBC 2-6 · AN» (con las siglas de los profesores marcados).

    Origen: PF_App.html › semanaComoTabla
    """
    s = _seleccion(seleccion)
    por = clases_visibles(grilla, catalogo, recursos, s)
    filas = []
    for b in range(7):
        fila = [BLOQUES_TEXTO[b] + " · " + HORAS[b]]
        for d in range(5):
            es = [e for e in por.get(d * 7 + b, []) if not verdadero(e.get("replica"))]
            distintos = len({orden_utf16_js(e["paralelo"]) for e in es}) == len(es)
            es = ordenar_v8(es, lambda x, y: -1 if orden_utf16_js(x["paralelo"]) < orden_utf16_js(y["paralelo"]) else 1,
                            total=distintos)
            lineas = []
            for e in es:
                sig = " · ".join(sigla_de(recursos or {}, n) for n in profesores_de_la_clase(e, s))
                act = e.get("actividad")
                sin_prototipo(NOMBRE_ACTIVIDAD, clave_js(act), "actividad")
                nombre_act = NOMBRE_ACTIVIDAD.get(act) or act or ""
                lineas.append(e["paralelo"] + " " + cadena_js(nombre_act).lower() + " · "
                              + cadena_js(sala_para_texto(grilla, salas_info, e)) + (" · " + sig if sig else ""))
            fila.append("\n".join(lineas))
        filas.append(fila)
    return {"encabezado": ["Bloque"] + list(DIAS), "filas": filas}


__all__ = ["CAMPOS_POR_DEFECTO", "CAMPOS_TABLA", "DIAS", "DIAS_LARGOS", "FUENTES_POR_DEFECTO", "HORAS", "INICIOS",
           "NOMBRES_CARRERA", "audiencias_tabla", "carreras_tabla", "clases_visibles", "codigo_tabla",
           "es_de_sala_marcada", "grupos_para_exportar", "profesores_de_la_clase", "profesores_elegidos",
           "semana_como_tabla", "sigla_de", "tabla_horarios"]
