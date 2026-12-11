"""Paridad de la fotografía (G-04, G-05) → motor.fotografia. HANDOFF §4.2 R-FOT y §5.2.

pfCursosPorAlumno_ (l. 357), pfConstruirFotografia_ (l. 381), pfAsignarAlumno_ (l. 402),
pfBacktrack_ (l. 485) y pfBusquedaLocal_ (l. 519). Los casos en vivo comparan el JSON con
orden (``json_js``) con el de Node; ninguno ordena con ``NaN`` (H8, SPEC catalogo-grilla).
"""

from __future__ import annotations

import json
import math

import pytest
from apoyo import FIXTURES, a_js, json_js, pf_fixture

from motor.azar import mulberry32
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.fotografia import (
    asignar_alumno,
    backtrack,
    codificar_fotografia,
    construir_fotografia,
    cursos_por_alumno,
)
from motor.metricas import estado_desde_fotografia

NAN = math.nan
ESCENARIO_B = FIXTURES / "escenario-b"


def _leer(nombre):
    return json.loads((ESCENARIO_B / nombre).read_text(encoding="utf-8"))


def _config_b(busqueda_local):
    """``config()`` de generar-esperados.js (l. 23-29)."""
    param = _leer("config.json")
    cfg = config_por_defecto()
    cfg["semilla"] = param["semilla"]
    cfg["ventanaIdeal"] = param["ventanaIdeal"]
    cfg["usarBusquedaLocal"] = busqueda_local
    return cfg


# --- G-04 y G-05: escenario B de punta a punta ---


@pytest.mark.parametrize("g,busqueda_local", [("G-04", True), ("G-05", False)])
def test_g04_g05_fotografia_y_texto(esperado, g, busqueda_local):
    """Las llamadas de generar-esperados.js l. 35-42 y 100-108, todas en Python."""
    cfg = _config_b(busqueda_local)
    cat = construir_catalogo(_leer("horario.json"), cfg)
    cursos = cursos_por_alumno(_leer("prediccion.json"), cat, cfg)
    foto = construir_fotografia(cursos, cat, cfg)["fotografia"]
    resultado = esperado(g)["resultado"]
    assert foto == resultado["fotografia"]
    assert codificar_fotografia(foto) == resultado["texto"]


# --- asertos de runTestsPF ---


def _fixture_pf():
    cfg = config_por_defecto()
    cat = construir_catalogo(pf_fixture(), cfg)
    matricula = [["rut", "asignaturas"], [1, "ICI1111, ICI2222"], [2, "ICI1111, ICI3333"],
                 [3, "ICI2222, ICI4444"], [4, "ICI1111, ICI2222, ICI3333, ICI4444"]]  # pfMatriculaFixture_
    return cfg, cat, cursos_por_alumno(matricula, cat, cfg)


def test_runtests_fotografia_del_fixture():
    cfg, cat, cursos = _fixture_pf()
    assert len(cursos[3]) == 4  # l. 5730
    foto = construir_fotografia(cursos, cat, cfg)
    estado = estado_desde_fotografia(foto["fotografia"], cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    assert estado["totChoques"] == 0  # l. 5734
    assert estado["conCarga"] == 4  # l. 5735
    a = construir_fotografia(cursos, cat, cfg)["fotografia"]  # l. 5738-5740
    b = construir_fotografia(cursos, cat, cfg)["fotografia"]
    assert json_js(a) == json_js(b)
    cfg_sin = config_por_defecto()
    cfg_sin["usarBusquedaLocal"] = False
    est_sin = estado_desde_fotografia(construir_fotografia(cursos, cat, cfg_sin)["fotografia"],
                                      cat["bloquesPorParalelo"], cfg["ventanaIdeal"])  # l. 6147-6148
    assert est_sin["totChoques"] <= estado["totChoques"] or est_sin["totChoques"] == 0  # l. 6149
    assert estado["totVentana"] <= est_sin["totVentana"]  # l. 6150


def test_runtests_fixture_igual_a_node(legacy_js):
    cfg, cat, cursos = _fixture_pf()
    js = legacy_js("""(function () {
      var cfg = m.pfConfigPorDefecto(), cat = m.pfConstruirCatalogo_(m.pfFixture_(), cfg);
      var cursos = m.pfCursosPorAlumno_(m.pfMatriculaFixture_(), cat, cfg);
      var sin = m.pfConfigPorDefecto(); sin.usarBusquedaLocal = false;
      return [cursos, m.pfConstruirFotografia_(cursos, cat, cfg), m.pfConstruirFotografia_(cursos, cat, sin)];
    })()""")
    cfg_sin = dict(cfg, usarBusquedaLocal=False)
    assert json_js(cursos) == json_js(js[0])
    assert json_js(construir_fotografia(cursos, cat, cfg)) == json_js(js[1])
    assert json_js(construir_fotografia(cursos, cat, cfg_sin)) == json_js(js[2])


def test_runtests_cursos_con_filtro_de_semestre():
    """l. 6099-6111: lo pedido fuera de la lista del semestre no se simula."""
    cfg = config_por_defecto()
    cfg["asignaturasSemestre"] = ["ICI1111", "ICI2222", "ICI3333", "ICI9999"]
    grilla = pf_fixture()
    grilla[7][8] = "RESERVADA POR ADMINISTRACION PUBLI"
    cat = construir_catalogo(grilla, cfg)
    pred = [["id", "a"], [1, "ICI1111, ICI9999"], [2, "ICI9999, ICI4444"], [3, "ICI2222"]]
    assert cursos_por_alumno(pred, cat, cfg) == [["ICI1111"], [], ["ICI2222"]]


# --- cursos por alumno en vivo ---

_SET = {"AAA1001": True, "FIN100-14": True, "FIN100": True, "1234567": True, "ICI1241": True}
_MATRICULAS = [
    [["h"], [1, "AAA1001, AAA1001 ,aaa1001,ICI124101"], [2, ""], [3], None, [4, None], [5, 1234567],
     [6, "FIN100-14, FIN100-15"], [7, "constructor, toString, __proto__, valueOf"], [8, " , ,AAA1001,"],
     "xAAA1001", [9, "XYZ9999, AAA1001-01, AAA100101"], [10, "ICI1241 "]],
    [],
    [["solo encabezado"]],
]


@pytest.mark.parametrize("corregir", [False, True, 0, "", "x"])
@pytest.mark.parametrize("i", range(len(_MATRICULAS)))
def test_cursos_por_alumno_igual_a_node(legacy_js, i, corregir):
    cat = {"setAsignaturas": _SET}
    cfg = {"corregirSiglasConGuion": corregir}
    js = legacy_js(f"m.pfCursosPorAlumno_({a_js(_MATRICULAS[i])}, {a_js(cat)}, {a_js(cfg)})")
    assert json_js(cursos_por_alumno(_MATRICULAS[i], cat, cfg)) == json_js(js)


def test_cursos_por_alumno_sin_configuracion():
    cat = {"setAsignaturas": {"FIN100": True}}
    assert cursos_por_alumno([["h"], [1, "FIN100-14"]], cat, None) == [["FIN100"]]


# --- fotografías de catálogos inventados, en vivo ---


def _escenario(semilla):
    """Catálogo y cursos inventados con mulberry32 (datos de prueba, no reales).

    Incluye cursos sin paralelos (lista vacía o ausentes), paralelos sin bloques, bloques
    fuera de 0…34, decimales, ``NaN``, texto, repetidos, alumnos ``None`` y sin cursos,
    cursos repetidos y desconocidos, y choques inevitables (un solo paralelo).
    """
    rnd = mulberry32(semilla)
    entero = lambda a, b: a + math.floor(rnd() * (b - a + 1))  # noqa: E731
    raros = [-1, 35, 40, NAN, 1.5, 33.7, 31.9, -0.0, "5", 32, 33, 34, 0]
    asignaturas = [f"Z{chr(65 + i)}{100 + i}" for i in range(entero(2, 9))]
    paralelos, cp, bpp = [], {}, {}
    for a in asignaturas:
        n = entero(0, 4)
        if n == 0 and rnd() < 0.5:
            continue  # asignatura sin paralelos ni clave
        cp[a] = []
        for j in range(n):
            p = f"{a}-0{j + 1}"
            paralelos.append(p)
            cp[a].append(p)
            bloques = []
            for _ in range(entero(0, 4)):
                bloques.append(raros[entero(0, len(raros) - 1)] if rnd() < 0.15 else entero(0, 34))
            bpp[p] = bloques
    cursos = []
    for _ in range(entero(0, 40)):
        r = rnd()
        if r < 0.05:
            cursos.append(None)
        elif r < 0.1:
            cursos.append([])
        else:
            lista = [asignaturas[entero(0, len(asignaturas) - 1)] for _ in range(entero(1, 5))]
            if rnd() < 0.1:
                lista.append("NOEXISTE1")
            cursos.append(lista)
    return {"paralelos": paralelos, "cursoParalelos": cp, "bloquesPorParalelo": bpp}, cursos


_SEMILLAS = [12345, 1, 2026, 4294967295]


@pytest.mark.parametrize("escenario", range(14))
def test_fotografia_de_catalogos_inventados_igual_a_node(legacy_js, escenario):
    cat, cursos = _escenario(escenario * 7919 + 3)
    configs = [{"semilla": s, "usarBusquedaLocal": bl, "ventanaIdeal": v}
               for s in _SEMILLAS for bl in (True, False) for v in (4, 2)]
    js = legacy_js(f"""(function () {{
      var cat = {a_js(cat)}, cursos = {a_js(cursos)};
      return {a_js(configs)}.map(function (cfg) {{ return m.pfConstruirFotografia_(cursos, cat, cfg); }});
    }})()""")
    for cfg, r in zip(configs, js, strict=True):
        assert json_js(construir_fotografia(cursos, cat, cfg)) == json_js(r), cfg


def test_empates_de_ocupacion_y_choque_inevitable_igual_a_node(legacy_js):
    """Tres paralelos empatados en ocupación y dos cursos de un solo paralelo en el mismo bloque."""
    cat = {"paralelos": ["A-01", "A-02", "A-03", "B-01", "C-01"],
           "cursoParalelos": {"A": ["A-01", "A-02", "A-03"], "B": ["B-01"], "C": ["C-01"]},
           "bloquesPorParalelo": {"A-01": [3], "A-02": [3], "A-03": [10], "B-01": [3], "C-01": [3, 3]}}
    cursos = [["A"], ["A", "B"], ["B", "C"], ["C", "A", "B"], ["A"], ["A", "A"]] * 3
    for cfg in ({"semilla": 7, "usarBusquedaLocal": True, "ventanaIdeal": 4},
                {"semilla": 7, "usarBusquedaLocal": False}, None):
        js = legacy_js(f"m.pfConstruirFotografia_({a_js(cursos)}, {a_js(cat)}, {a_js(cfg)})")
        assert json_js(construir_fotografia(cursos, cat, cfg)) == json_js(js)


# --- backtracking: máscaras, NaN y profundidad ---


@pytest.mark.parametrize("raro,real", [(NAN, 32), (1.5, 1), (33.7, 33), (31.9, 31), (-0.0, 0), (None, 0),
                                       ("5", 5), (True, 1), (-0.5, 0), (34.99, 34), (35, 34)])
def test_backtrack_ranura_igual_a_node(legacy_js, raro, real):
    """El original marca el bloque ``raro`` en el mismo bit que ``real`` (o no, si no choca)."""
    cp = {"A": ["A-01", "A-02"], "B": ["B-01"]}
    bpp = {"A-01": [raro], "A-02": [20], "B-01": [real]}
    js = legacy_js(f"""(function () {{ var mejor = {{ choques: Infinity, path: null }};
      m.pfBacktrack_(0, 0, 0, 0, {{}}, ["B", "A"], {a_js(cp)}, {a_js(bpp)}, {{}}, mejor); return mejor; }})()""")
    assert json_js(backtrack(["B", "A"], cp, bpp, {})) == json_js(js)


def test_backtrack_nan_cuenta_como_bloque_32():
    cp = {"A": ["A-01", "A-02"], "B": ["B-01"]}
    bpp = {"A-01": [NAN], "A-02": [5], "B-01": [32]}
    assert backtrack(["B", "A"], cp, bpp, {})["path"] == {"B": "B-01", "A": "A-02"}  # A-01 «choca»
    bpp["B-01"] = [31]
    assert backtrack(["B", "A"], cp, bpp, {})["path"] == {"B": "B-01", "A": "A-01"}


def test_backtrack_sin_cursos_y_choque_en_el_mismo_paralelo():
    assert backtrack([], {}, {}, {}) == {"choques": 0, "path": {}}
    assert backtrack(["A"], {"A": ["A-01"]}, {"A-01": [4, 4, 4]}, {})["choques"] == 2


def test_backtrack_profundo_sin_limite_de_recursion(legacy_js):
    """1 500 cursos: la recursión de Python (límite 1 000) no alcanzaría.

    Los primeros 35 ocupan bloques distintos y el resto no tiene bloques: la primera rama
    no tiene choques y poda todo lo demás (con choques inevitables la búsqueda sería
    exponencial, también en JS).
    """
    cursos = [f"C{i}" for i in range(1500)]
    cp = {c: [f"{c}-01", f"{c}-02"] for c in cursos}
    bpp = {}
    for i, c in enumerate(cursos):
        bpp[f"{c}-01"] = [i] if i < 35 else []
        bpp[f"{c}-02"] = [(i + 1) % 35]
    js = legacy_js(f"""(function () {{ var mejor = {{ choques: Infinity, path: null }};
      m.pfBacktrack_(0, 0, 0, 0, {{}}, {a_js(cursos)}, {a_js(cp)}, {a_js(bpp)}, {{}}, mejor); return mejor; }})()""")
    py = backtrack(cursos, cp, bpp, {})
    assert py["choques"] == js["choques"]
    assert json_js(py["path"]) == json_js(js["path"])


# --- claves del prototipo y ocupación externa ---

_PROTOTIPO = ["constructor", "__defineGetter__", "__defineSetter__", "hasOwnProperty", "__lookupGetter__",
              "__lookupSetter__", "isPrototypeOf", "propertyIsEnumerable", "toString", "valueOf",
              "__proto__", "toLocaleString"]


def test_cursos_del_prototipo_igual_a_node(legacy_js):
    """Las de ``length`` ≥ 1 lanzan TypeError en JS; las demás se ignoran."""
    js = legacy_js(f"""{a_js(_PROTOTIPO)}.map(function (k) {{
      try {{ return m.pfAsignarAlumno_([k, "A"], {{ A: ["A-01"] }}, {{ "A-01": [1] }}, {{}},
                                      {{ usarBusquedaLocal: true }}, m.pfRandom_(1)); }}
      catch (e) {{ return e.constructor.name; }} }})""")
    for k, r in zip(_PROTOTIPO, js, strict=True):
        try:
            py = asignar_alumno([k, "A"], {"A": ["A-01"]}, {"A-01": [1]}, {}, {"usarBusquedaLocal": True},
                                mulberry32(1))
        except TypeError:
            py = "TypeError"
        assert py == r, k


def test_ocupacion_externa_pasa_a_claves_de_texto(legacy_js):
    ocupacion = {5: 3, "A-01": 2}
    elegidos = asignar_alumno(["A"], {"A": ["A-01", "A-02"]}, {"A-01": [1], "A-02": [2]}, ocupacion,
                              {"usarBusquedaLocal": False}, mulberry32(1))
    js = legacy_js("""(function () { var o = { 5: 3, "A-01": 2 };
      var r = m.pfAsignarAlumno_(["A"], { A: ["A-01", "A-02"] }, { "A-01": [1], "A-02": [2] }, o,
                                 { usarBusquedaLocal: false }, m.pfRandom_(1)); return [r, o]; })()""")
    assert json_js([elegidos, ocupacion]) == json_js(js)
    assert all(isinstance(k, str) for k in ocupacion)
    with pytest.raises(ValueError):
        asignar_alumno(["A"], {"A": ["A-01"]}, {}, {5: 1, "5": 2}, {}, mulberry32(1))


def test_azar_compartido_entre_alumnos():
    """Un solo generador: con mejora local, el alumno 2 usa los números que dejó el 1."""
    cat = {"paralelos": [], "cursoParalelos": {"A": ["A-01", "A-02"], "B": ["B-01", "B-02"]},
           "bloquesPorParalelo": {"A-01": [0], "A-02": [5], "B-01": [6], "B-02": [1]}}
    cfg = {"semilla": 3, "usarBusquedaLocal": True, "ventanaIdeal": 4}
    juntos = construir_fotografia([["A", "B"], ["A", "B"]], cat, cfg)["fotografia"]
    rnd = mulberry32(3)
    ocupacion: dict = {}
    uno = asignar_alumno(["A", "B"], cat["cursoParalelos"], cat["bloquesPorParalelo"], ocupacion, cfg, rnd)
    dos = asignar_alumno(["A", "B"], cat["cursoParalelos"], cat["bloquesPorParalelo"], ocupacion, cfg, rnd)
    assert juntos == [uno, dos]


# --- revisión independiente de la Sesión 7 (SPEC fotografia › Revisión) ---


def test_revision_h1_path_en_el_orden_de_js(legacy_js):
    """H1: un curso con nombre de índice entero («5», «10») va primero en ``path``, como en JS."""
    cursos = ["10", "B", "5", "1234567"]
    cp = {"10": ["X-01"], "B": ["B-01"], "5": ["Y-01"], "1234567": ["Z-01"]}
    js = legacy_js(f"""(function () {{ var mejor = {{ choques: Infinity, path: null }};
      m.pfBacktrack_(0, 0, 0, 0, {{}}, {a_js(cursos)}, {a_js(cp)}, {{}}, {{}}, mejor); return mejor; }})()""")
    assert json_js(backtrack(cursos, cp, {}, {})) == json_js(js)


def test_revision_h2_ocupacion_con_claves_int_queda_en_el_orden_de_js(legacy_js):
    """H2: ``{"A-01": 2, 10: 0, 5: 1}`` vuelve como en JS (``"5"``, ``"10"``, ``"A-01"``)."""
    ocupacion = {"A-01": 2, 10: 0, 5: 1}
    elegidos = asignar_alumno(["A"], {"A": ["5", "10"]}, {"5": [1], "10": [2]}, ocupacion,
                              {"usarBusquedaLocal": False}, mulberry32(1))
    js = legacy_js("""(function () { var o = { "A-01": 2, 10: 0, 5: 1 };
      var r = m.pfAsignarAlumno_(["A"], { A: ["5", "10"] }, { "5": [1], "10": [2] }, o,
                                 { usarBusquedaLocal: false }, m.pfRandom_(1)); return [r, o]; })()""")
    assert json_js([elegidos, ocupacion]) == json_js(js)
    assert list(ocupacion) == ["5", "10", "A-01"]


@pytest.mark.parametrize("cp,bpp,ocupacion", [
    ({"A": ["A-01"]}, {"A-01": [1]}, {"A-01": "abc"}),
    ({"A": ["constructor"], "B": ["B-01", "B-02"]}, {"constructor": [1], "B-01": [1], "B-02": [2]}, {}),
])
def test_revision_h3_un_solo_paralelo_no_se_compara(legacy_js, cp, bpp, ocupacion):
    """H3: con un solo paralelo el ``sort`` de JS no llama al comparador: no hay ocupación que leer."""
    cursos = list(cp)
    js = legacy_js(f"""(function () {{ var mejor = {{ choques: Infinity, path: null }};
      m.pfBacktrack_(0, 0, 0, 0, {{}}, {a_js(cursos)}, {a_js(cp)}, {a_js(bpp)}, {a_js(ocupacion)}, mejor);
      return mejor; }})()""")
    assert json_js(backtrack(cursos, cp, bpp, ocupacion)) == json_js(js)


@pytest.mark.parametrize("bloques", [5, {"x": 3}, "12", True])
def test_revision_h4_bloques_que_no_son_lista(legacy_js, bloques):
    """H4: un valor sin ``length`` (número, objeto, bool) no tiene bloques; un texto, sus letras.

    B-01 cae en los bloques 1 y 32: con ``list({"x": 3})`` Python leía el bloque ``"x"``
    (``NaN``, el 32) y elegía B-02.
    """
    cat = {"paralelos": ["A-01", "B-01", "B-02"], "cursoParalelos": {"A": ["A-01"], "B": ["B-01", "B-02"]},
           "bloquesPorParalelo": {"A-01": bloques, "B-01": [1, 32], "B-02": [3]}}
    cursos = [["A", "B"], ["B", "A"]]
    for cfg in ({"semilla": 1, "usarBusquedaLocal": True, "ventanaIdeal": 4}, {"usarBusquedaLocal": False}):
        js = legacy_js(f"m.pfConstruirFotografia_({a_js(cursos)}, {a_js(cat)}, {a_js(cfg)})")
        assert json_js(construir_fotografia(cursos, cat, cfg)) == json_js(js)


def test_revision_h7_bloque_03_no_choca_en_la_mejora_local(legacy_js):
    """H7: ``"03"`` no es el índice 3 de ``counts`` en JS: B-02 no choca con A-01 y se acepta."""
    cat = {"paralelos": ["A-01", "B-01", "B-02"], "cursoParalelos": {"A": ["A-01"], "B": ["B-01", "B-02"]},
           "bloquesPorParalelo": {"A-01": [3], "B-01": [6], "B-02": ["03", 4]}}
    cursos = [["A", "B"]]
    cfg = {"semilla": 1, "usarBusquedaLocal": True, "ventanaIdeal": 4}
    js = legacy_js(f"m.pfConstruirFotografia_({a_js(cursos)}, {a_js(cat)}, {a_js(cfg)})")
    py = construir_fotografia(cursos, cat, cfg)
    assert json_js(py) == json_js(js)
    assert py["fotografia"] == [["A-01", "B-02"]]


@pytest.mark.parametrize("busqueda_local", [True, False, 0, ""])
def test_revision_h8_numeros_aleatorios_consumidos(legacy_js, busqueda_local):
    """H8: con mejora local se consumen ``len(cursos) − 1`` números; sin ella, ninguno."""
    cp = {"A": ["A-01", "A-02"], "B": ["B-01"], "C": ["C-01", "C-02"], "D": []}
    bpp = {"A-01": [0], "A-02": [5], "B-01": [6], "C-01": [1], "C-02": [9]}
    cfg = {"usarBusquedaLocal": busqueda_local, "ventanaIdeal": 4}
    crudos = [["A", "B", "C", "D"], ["D"], [], ["B"]]
    js = legacy_js(f"""(function () {{ var rnd = m.pfRandom_(5), o = {{}};
      var r = {a_js(crudos)}.map(function (c) {{
        return [m.pfAsignarAlumno_(c, {a_js(cp)}, {a_js(bpp)}, o, {a_js(cfg)}, rnd), rnd()]; }});
      return [r, o]; }})()""")
    rnd, ocupacion = mulberry32(5), {}
    py = [[asignar_alumno(c, cp, bpp, ocupacion, cfg, rnd), rnd()] for c in crudos]
    assert json_js([py, ocupacion]) == json_js(js)
