"""Paridad del desbalance y la FO (G-08) → motor.metricas. HANDOFF §4.3 R-MET-04 y 06.

pfDesbalanceAsignatura_ (l. 773), pfDesbalancePromedio_ (l. 798), pfRazones_ (l. 810) y
``Math.pow``. También los asertos de runTestsPF que necesitan una fotografía.

G-08 es de punta a punta: el catálogo, los cursos por alumno, la fotografía (Sesión 7),
la ocupación, el estado y las razones salen de Python, con las mismas llamadas que
``tools/paridad/generar-esperados.js``. Los asertos de runTestsPF que necesitan
movimientos siguen pidiéndolos a Node (``runtests_js``) hasta las Sesiones 10 y 11.
"""

from __future__ import annotations

import json
import math

import pytest
from apoyo import FIXTURES, json_js, pf_fixture

from motor.catalogo import construir_catalogo, ocupacion_completa
from motor.config import config_por_defecto
from motor.movimientos import (aplicar_movimiento, bloques_con_movimiento, contexto, metricas_tras_mover,
                               preparar_movimiento)
from motor.recursos import construir_recursos
from motor.fotografia import construir_fotografia, cursos_por_alumno
from motor.metricas import (
    desbalance_asignatura,
    desbalance_promedio,
    estado_desde_fotografia,
    metricas_alumno,
    pow_js,
    razones,
)

NAN = math.nan
INF = math.inf
ESCENARIO_B = FIXTURES / "escenario-b"


def _leer(nombre):
    return json.loads((ESCENARIO_B / nombre).read_text(encoding="utf-8"))


def _canon(x):
    """JSON de JS con los números leídos como flotantes, orden incluido.

    ``json_js`` escribe un float entero de más de 17 cifras con todas ellas (1.1785e20 →
    ``117851130197758001152``) y JS con las 17 más cortas (``117851130197758000000``):
    son el mismo double. Leer los dos como float los iguala sin perder el orden.
    """
    texto = x if isinstance(x, str) else json_js(x)
    return json.dumps(json.loads(texto, parse_int=float))


def _config_b(busqueda_local):
    """``config()`` de generar-esperados.js: pfConfigPorDefecto() con los parámetros del escenario."""
    param = _leer("config.json")
    cfg = config_por_defecto()
    cfg["semilla"] = param["semilla"]
    cfg["ventanaIdeal"] = param["ventanaIdeal"]
    cfg["usarBusquedaLocal"] = busqueda_local
    return cfg


@pytest.fixture(scope="module")
def fotos_b():
    """Fotografías del escenario B (con y sin mejora local), generadas en Python."""
    fotos = []
    for busqueda_local in (True, False):
        cfg = _config_b(busqueda_local)
        cat = construir_catalogo(_leer("horario.json"), cfg)
        fotos.append(construir_fotografia(cursos_por_alumno(_leer("prediccion.json"), cat, cfg), cat, cfg)["fotografia"])
    return fotos


@pytest.mark.parametrize("variante,i,g_foto,g_estado", [
    ("conMejoraLocal", 0, "G-04", "G-06"), ("sinMejoraLocal", 1, "G-05", "G-07"),
])
def test_g08_fo_y_estado(esperado, fotos_b, variante, i, g_foto, g_estado):
    foto = fotos_b[i]
    assert foto == esperado(g_foto)["resultado"]["fotografia"]  # misma fotografía que los esperados
    cfg = _config_b(i == 0)
    cat = construir_catalogo(_leer("horario.json"), cfg)
    ocupacion = ocupacion_completa(cat, foto)
    estado = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    assert json_js(estado) == json_js(esperado(g_estado)["resultado"]["estado"])  # G-06 / G-07
    obtenido = razones(cat, ocupacion, estado, cfg)
    g08 = esperado("G-08")["resultado"][variante]
    assert list(obtenido) == list(g08)
    for clave in g08:  # las 5 cifras, con ==, no aproximadas
        assert obtenido[clave] == g08[clave], clave


# --- asertos de runTestsPF que necesitan fotografía (pfFixture_ + pfMatriculaFixture_) ---


@pytest.fixture(scope="module")
def runtests_js(legacy_js):
    """Lo que runTestsPF arma en Node: movimientos (y su fotografía). Desde la Sesión 10 los
    movimientos también están en Python: las pruebas comparan Python con Python y con esto.

    Para cada caso devuelve la fotografía y los bloques que runTestsPF pasa a
    pfEstadoDesdeFotografia_, su resultado en Node y, si existe, el estado incremental.
    """
    return legacy_js("""(function () {
      var cfg = m.pfConfigPorDefecto(), cat = m.pfConstruirCatalogo_(m.pfFixture_(), cfg);
      var cursos = m.pfCursosPorAlumno_(m.pfMatriculaFixture_(), cat, cfg);
      var foto = m.pfConstruirFotografia_(cursos, cat, cfg).fotografia;
      var cfgSin = m.pfConfigPorDefecto(); cfgSin.usarBusquedaLocal = false;
      var fotoSin = m.pfConstruirFotografia_(cursos, cat, cfgSin).fotografia;
      var est = m.pfEstadoDesdeFotografia_(foto, cat.bloquesPorParalelo, cfg.ventanaIdeal);
      var rec = m.pfRecursos_(m.pfFixture_(), cat), ctx = m.pfContexto_(cat, foto, cfg, rec);
      var casos = [];
      function caso(l, f, bpp, inc) {
        casos.push({ linea: l, foto: f, bpp: bpp, js: m.pfEstadoDesdeFotografia_(f, bpp, cfg.ventanaIdeal),
                     incremental: inc || null });
      }
      caso(5733, foto, cat.bloquesPorParalelo);
      caso(6148, fotoSin, cat.bloquesPorParalelo);
      var mov = m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 1, 0);
      caso(5763, foto, mov.bloquesPorParalelo, mov.estado);
      var fixExt = m.pfFixture_(); fixExt[2][3] = "MAT1002-XX";
      var catExt = m.pfConstruirCatalogo_(fixExt, cfg);
      var ctxExt = m.pfContexto_(catExt, [["MAT1002-XX", "ICI2222-01"]], cfg, m.pfRecursos_(fixExt, catExt));
      ctxExt.bloquesPorParalelo = m.pfBloquesConMovimiento_(catExt.bloquesPorParalelo, "ICI2222-01", 1, 0);
      caso(5805, ctxExt.fotografia, ctxExt.bloquesPorParalelo);
      var fixDos = m.pfFixture_();
      fixDos[6][3] = "ICI1111-1"; fixDos[6][4] = "CATEDRA"; fixDos[6][5] = "ANA"; fixDos[6][6] = "S1"; fixDos[6][7] = 30;
      var catDos = m.pfConstruirCatalogo_(fixDos, cfg);
      var ctxDos = m.pfContexto_(catDos, [["ICI1111-01", "ICI2222-02"]], cfg, m.pfRecursos_(fixDos, catDos));
      caso(5832, ctxDos.fotografia, ctxDos.bloquesPorParalelo);
      var conR = m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 1, 0, { reubicar: true });
      var fotoR = foto.map(function (l) { return l.slice(); });
      conR.reubicaciones.forEach(function (c) { fotoR[c.alumno] = c.paralelos; });
      caso(5942, fotoR, conR.bloquesPorParalelo, conR.estado);
      var movA = m.pfAplicarMovimiento_(est, ctx, "ICI2222-01", 1, 0, { reubicar: false });
      caso(5997, foto, movA.bloquesPorParalelo, movA.estado);
      // l. 6033-6041: métricas del alumno en los 35 destinos, frente a pfMetricasTrasMover_.
      var prep = m.pfPrepararMovimiento_(ctx, "ICI2222-01", 1), destinos = [];
      for (var hz = 0; hz < 35; hz++) {
        var nuevos = m.pfBloquesConMovimiento_(ctx.bloquesPorParalelo, "ICI2222-01", 1, hz);
        (ctx.indice["ICI2222-01"] || []).forEach(function (al, k) {
          var r = m.pfMetricasTrasMover_(prep.alumnos[k], prep, hz);
          destinos.push({ paralelos: ctx.fotografia[al], bpp: nuevos, hz: hz, k: k,
                          rapido: { ventana: r.ventana, ventanaCruda: r.ventanaCruda, choques: r.choques } });
        });
      }
      return { casos: casos, destinos: destinos };
    })()""")


def test_runtests_fotografia_de_node_igual_a_python(runtests_js):
    """La fotografía que usa ``runtests_js`` (l. 5732 y 6147) es la que da Python."""
    por_linea = {c["linea"]: c for c in runtests_js["casos"]}
    cfg = config_por_defecto()
    cat = construir_catalogo(pf_fixture(), cfg)
    matricula = [["rut", "asignaturas"], [1, "ICI1111, ICI2222"], [2, "ICI1111, ICI3333"],
                 [3, "ICI2222, ICI4444"], [4, "ICI1111, ICI2222, ICI3333, ICI4444"]]
    cursos = cursos_por_alumno(matricula, cat, cfg)
    assert construir_fotografia(cursos, cat, cfg)["fotografia"] == por_linea[5733]["foto"]
    cfg_sin = dict(cfg, usarBusquedaLocal=False)
    assert construir_fotografia(cursos, cat, cfg_sin)["fotografia"] == por_linea[6148]["foto"]


def test_runtests_estado_de_la_fotografia(runtests_js):
    por_linea = {c["linea"]: c for c in runtests_js["casos"]}
    for c in runtests_js["casos"]:  # Python == Node con las mismas entradas
        assert json_js(estado_desde_fotografia(c["foto"], c["bpp"], 4)) == json_js(c["js"]), c["linea"]
    est = estado_desde_fotografia(por_linea[5733]["foto"], por_linea[5733]["bpp"], 4)
    assert est["totChoques"] == 0 and est["conCarga"] == 4  # l. 5734-5735
    est_sin = estado_desde_fotografia(por_linea[6148]["foto"], por_linea[6148]["bpp"], 4)
    assert est_sin["totChoques"] <= est["totChoques"] or est_sin["totChoques"] == 0  # l. 6149
    assert est["totVentana"] <= est_sin["totVentana"]  # l. 6150


# Movimiento de cada caso incremental de runtests_js (Sesión 10: ya hay aplicar_movimiento en Python).
_MOVIMIENTOS = {5763: None, 5942: {"reubicar": True}, 5997: {"reubicar": False}}


def _ctx_runtests():
    cfg = config_por_defecto()
    cat = construir_catalogo(pf_fixture(), cfg)
    matricula = [["rut", "asignaturas"], [1, "ICI1111, ICI2222"], [2, "ICI1111, ICI3333"],
                 [3, "ICI2222, ICI4444"], [4, "ICI1111, ICI2222, ICI3333, ICI4444"]]
    foto = construir_fotografia(cursos_por_alumno(matricula, cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], 4)
    return est, contexto(cat, foto, cfg, construir_recursos(pf_fixture(), cat))


def test_runtests_incremental_igual_a_recalculo(runtests_js):
    """l. 5764-5767, 5943-5946 y 5998-6002: el estado incremental == el recálculo completo.

    Desde la Sesión 10, el incremental es el de Python (``aplicar_movimiento``) y se compara
    con el recálculo de Python y, además, con el incremental de Node (como en la Sesión 6).
    """
    est, ctx = _ctx_runtests()
    vistos = 0
    for c in runtests_js["casos"]:
        if c["incremental"] is None:
            continue
        mov = aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, _MOVIMIENTOS[c["linea"]])
        assert mov["bloquesPorParalelo"] == c["bpp"], c["linea"]
        foto = list(ctx["fotografia"])
        for r in mov["reubicaciones"]:
            foto[r["alumno"]] = r["paralelos"]
        assert foto == c["foto"], c["linea"]
        completo = estado_desde_fotografia(foto, mov["bloquesPorParalelo"], 4)
        for inc in (mov["estado"], c["incremental"]):  # Python y Node
            assert inc["totChoques"] == completo["totChoques"], c["linea"]
            assert inc["totVentana"] == completo["totVentana"], c["linea"]
            assert json_js(inc["histVentanaCruda"]) == json_js(completo["histVentanaCruda"]), c["linea"]
            assert json_js(inc["histChoques"]) == json_js(completo["histChoques"]), c["linea"]
        assert json_js(mov["estado"]) == json_js(c["incremental"]), c["linea"]
        vistos += 1
    assert vistos == 3
    linea_5832 = next(c for c in runtests_js["casos"] if c["linea"] == 5832)
    assert estado_desde_fotografia(linea_5832["foto"], linea_5832["bpp"], 4)["totChoques"] == 1  # l. 5833


def test_runtests_metricas_tras_mover(runtests_js):
    """l. 6033-6041: en los 35 destinos, métricas del alumno (Python) == ``metricas_tras_mover``
    (Python, desde la Sesión 10) == ``pfMetricasTrasMover_`` (Node)."""
    _, ctx = _ctx_runtests()
    prep = preparar_movimiento(ctx, "ICI2222-01", 1)
    assert len(runtests_js["destinos"]) > 0
    for d in runtests_js["destinos"]:
        r = metricas_tras_mover(prep["alumnos"][d["k"]], prep, d["hz"])
        rapido = {"ventana": r["ventana"], "ventanaCruda": r["ventanaCruda"], "choques": r["choques"]}
        assert bloques_con_movimiento(ctx["bloquesPorParalelo"], "ICI2222-01", 1, d["hz"]) == d["bpp"]
        assert json_js(metricas_alumno(d["paralelos"], d["bpp"], 4)) == json_js(d["rapido"]) == json_js(rapido)


def test_runtests_desbalance_promedio():  # l. 6143-6144
    cat = construir_catalogo(pf_fixture(), config_por_defecto())
    assert desbalance_promedio(cat, {"ICI2222-01": 10, "ICI2222-02": 0, "ICI1111-01": 99}) == 5


# --- casos límite comparados en vivo ---

OCUPACIONES = [  # (JS, Python)
    ("{}", {}),
    ('{"A-01": 10, "A-02": 0, "B-01": 5, "C-01": 3, "C-02": 4, "C-03": 8}',
     {"A-01": 10, "A-02": 0, "B-01": 5, "C-01": 3, "C-02": 4, "C-03": 8}),
    ('{"A-01": 1, "A-02": 2, "C-01": NaN, "C-02": null, "C-03": true}',
     {"A-01": 1, "A-02": 2, "C-01": NAN, "C-02": None, "C-03": True}),
    ('{"A-01": 7, "A-02": 7, "C-01": 0, "C-02": 0, "C-03": 0}', {"A-01": 7, "A-02": 7, "C-01": 0, "C-02": 0, "C-03": 0}),
    ('{"A-01": 0.1, "A-02": 0.2, "C-01": 1e20, "C-02": 3, "C-03": -4}',
     {"A-01": 0.1, "A-02": 0.2, "C-01": 1e20, "C-02": 3, "C-03": -4}),
]
CATALOGO = {"asignaturas": ["A", "B", "C", "D"],
            "cursoParalelos": {"A": ["A-01", "A-02"], "B": ["B-01"], "C": ["C-01", "C-02", "C-03"]}}
CONFIGS = [  # (JS, Python): null usa la configuración por defecto; {} deja todo en undefined
    ("null", None), ("{}", {}),
    ('{"ventanaIdeal": "", "cvIdeal": 0.1, "alfa": 1}', {"ventanaIdeal": "", "cvIdeal": 0.1, "alfa": 1}),
    ('{"ventanaIdeal": 0, "cvIdeal": 0.1, "alfa": 1}', {"ventanaIdeal": 0, "cvIdeal": 0.1, "alfa": 1}),
    ('{"ventanaIdeal": -1, "cvIdeal": 0.1, "alfa": 1}', {"ventanaIdeal": -1, "cvIdeal": 0.1, "alfa": 1}),
    ('{"ventanaIdeal": null, "cvIdeal": null, "alfa": null}', {"ventanaIdeal": None, "cvIdeal": None, "alfa": None}),
    ('{"ventanaIdeal": "4", "cvIdeal": "0.1", "alfa": "2"}', {"ventanaIdeal": "4", "cvIdeal": "0.1", "alfa": "2"}),
    ('{"ventanaIdeal": 4, "cvIdeal": 0, "alfa": 1}', {"ventanaIdeal": 4, "cvIdeal": 0, "alfa": 1}),
    ('{"ventanaIdeal": 4, "cvIdeal": 0.1, "alfa": 0}', {"ventanaIdeal": 4, "cvIdeal": 0.1, "alfa": 0}),
    ('{"ventanaIdeal": 4, "cvIdeal": 0.1, "alfa": -1}', {"ventanaIdeal": 4, "cvIdeal": 0.1, "alfa": -1}),
    ('{"ventanaIdeal": Infinity, "cvIdeal": 0.1, "alfa": 3}', {"ventanaIdeal": INF, "cvIdeal": 0.1, "alfa": 3}),
]
ESTADOS = [
    ('{"totVentana": 17, "conCarga": 9, "totChoques": 1}', {"totVentana": 17, "conCarga": 9, "totChoques": 1}),
    ('{"totVentana": 0, "conCarga": 0, "totChoques": 0}', {"totVentana": 0, "conCarga": 0, "totChoques": 0}),
]


def test_desbalance_igual_a_node(legacy_js):
    listas = [[], ["A-01"], ["A-01", "A-02"], ["C-01", "C-02", "C-03"], ["X-01", "X-02"], ["A-01", "A-01"]]
    cvs = [("0.1", 0.1), ("0", 0), ('"0.5"', "0.5"), ("null", None)]
    js = legacy_js(f"""(function () {{
      var O = [{", ".join(e for e, _ in OCUPACIONES)}], L = {json.dumps(listas)}, CV = [{", ".join(e for e, _ in cvs)}];
      var cat = {json.dumps(CATALOGO)};
      return O.map(function (o) {{
        return [L.map(function (l) {{ return CV.map(function (cv) {{ return m.pfDesbalanceAsignatura_(l, o, cv); }}); }}),
                m.pfDesbalancePromedio_(cat, o)];
      }});
    }})()""")
    py = [[[[desbalance_asignatura(lista, o, cv) for _, cv in cvs] for lista in listas], desbalance_promedio(CATALOGO, o)]
          for _, o in OCUPACIONES]
    assert _canon(py) == _canon(json_js(js))


def test_desbalance_total_mayor_que_2_53_igual_a_node(legacy_js):
    # Revisión de la Sesión 6, H2: la suma de enteros de Python era exacta; en JS, un double.
    o = {"a": 9007199254740993, "b": 9007199254740993, "c": 2**60 + 1}
    js = legacy_js(f'[m.pfDesbalanceAsignatura_(["a", "b"], {json.dumps(o)}, 0.1),'
                   f' m.pfDesbalanceAsignatura_(["a", "b", "c"], {json.dumps(o)}, 0.1)]')
    py = [desbalance_asignatura(["a", "b"], o, 0.1), desbalance_asignatura(["a", "b", "c"], o, 0.1)]
    # == numérico exacto contra los números de Node leídos como double (su texto corto
    # vuelve al mismo double). _canon sobre los dos lados escondería la diferencia,
    # porque también redondea el int exacto de Python. El orden de las claves, con _canon.
    assert py == json.loads(json.dumps(js), parse_int=float)
    assert _canon(py) == _canon(json_js(js))


def test_razones_orden_de_las_sumas_igual_a_node(legacy_js):
    # Revisión de la Sesión 6, H3: sumar σ e ideal en otro orden cambia el último bit.
    # Ninguna prueba lo detectaba (G-08 y CATALOGO dan lo mismo en cualquier orden).
    cat = {"asignaturas": ["A", "B", "C", "D"],
           "cursoParalelos": {"A": ["a1", "a2"], "B": ["b1", "b2"], "C": ["c1", "c2"], "D": ["d1", "d2"]}}
    o = {"a1": 0, "a2": 0.2, "b1": 0, "b2": 0.4, "c1": 0, "c2": 0.6, "d1": 0.7, "d2": 0}
    e = {"totVentana": 3, "conCarga": 2, "totChoques": 0}
    cfg = {"ventanaIdeal": 4, "cvIdeal": 0.1, "alfa": 1}
    js = legacy_js(f"[m.pfRazones_({json.dumps(cat)}, {json.dumps(o)}, {json.dumps(e)}, {json.dumps(cfg)}),"
                   f" m.pfDesbalancePromedio_({json.dumps(cat)}, {json.dumps(o)})]")
    assert json_js([razones(cat, o, e, cfg), desbalance_promedio(cat, o)]) == json_js(js)


def test_desbalance_sin_paralelos_ni_asignaturas():
    assert desbalance_promedio({"asignaturas": [], "cursoParalelos": {}}, {}) == 0
    with pytest.raises(TypeError):  # en JS concatenaría el texto; inalcanzable desde la ocupación
        desbalance_asignatura(["A-01", "A-02"], {"A-01": "3"}, 0.1)


def test_razones_igual_a_node(legacy_js):
    catalogos = [CATALOGO, {"asignaturas": [], "cursoParalelos": {}}]
    js = legacy_js(f"""(function () {{
      var O = [{", ".join(e for e, _ in OCUPACIONES)}], C = [{", ".join(e for e, _ in CONFIGS)}];
      var E = [{", ".join(e for e, _ in ESTADOS)}], K = {json.dumps(catalogos)};
      var r = [];
      K.forEach(function (k) {{ O.forEach(function (o) {{ C.forEach(function (c) {{ E.forEach(function (e) {{
        r.push(m.pfRazones_(k, o, e, c));
      }}); }}); }}); }});
      return r;
    }})()""")
    py = [razones(k, o, e, c) for k in catalogos for _, o in OCUPACIONES for _, c in CONFIGS for _, e in ESTADOS]
    assert len(py) == len(js)
    for i, (a, b) in enumerate(zip(py, js)):
        assert _canon(a) == _canon(json_js(b)), i


def test_razones_ventana_ideal_invalida_usa_1e6():
    # [OBS] pfRazones_ usa ventanaIdeal tal cual (no pfUmbralVentana_): el divisor es 1e-6.
    r = razones({"asignaturas": [], "cursoParalelos": {}}, {}, {"totVentana": 3, "conCarga": 2, "totChoques": 0},
                {"ventanaIdeal": "", "cvIdeal": 0.1, "alfa": 1})
    assert r["ratioVentana"] == 3 / 1e-6


# --- Math.pow ---

POTENCIAS = [
    ("1", "NaN"), ("1", "Infinity"), ("-1", "-Infinity"), ("NaN", "0"), ("NaN", "1"), ("0", "-1"), ("-0", "-1"),
    ("-0", "-2"), ("-0", "3"), ("0", "0.5"), ("-8", "1/3"), ("-8", "3"), ("10", "400"), ("-10", "401"),
    ("-10", "400"), ("4", "0.5"), ("Infinity", "-1"), ("-Infinity", "3"), ("-Infinity", "0.5"),
    ("0.5", "Infinity"), ("2", "-Infinity"), ("2", "1024"), ("2", "-1080"), ("1.5", "2"), ("-3.5", "1"),
]


def test_pow_js_casos_especiales_igual_a_node(legacy_js):
    js = legacy_js("[" + ", ".join(f"[Math.pow({x}, {y}), Object.is(Math.pow({x}, {y}), -0)]" for x, y in POTENCIAS) + "]")
    a_py = {"NaN": NAN, "Infinity": INF, "-Infinity": -INF, "1/3": 1 / 3, "-0": -0.0}
    for (x, y), (esperado_js, es_menos_cero) in zip(POTENCIAS, js):
        r = pow_js(a_py.get(x, None) if x in a_py else float(x), a_py[y] if y in a_py else float(y))
        assert json_js(r) == json_js(esperado_js), (x, y)
        assert (r == 0 and math.copysign(1, r) < 0) == es_menos_cero, (x, y)


@pytest.fixture(scope="module")
def potencias_node(legacy_js):
    return legacy_js("""(function () {
      var rnd = m.pfRandom_(7), r = [];
      for (var i = 0; i < 3000; i++) {
        var x = i % 2 ? rnd() * 50 : rnd() * 3, y = [1, 2, 0.5, 1.3, 3, rnd() * 4][i % 6];
        r.push([x, y, Math.pow(x, y)]);
      }
      return r;
    })()""")


def test_pow_js_exacto_con_alfa_1_y_2(potencias_node):
    for x, y, esperado_js in potencias_node:
        if y in (1, 2):
            assert pow_js(x, y) == esperado_js


def test_pow_js_otro_exponente_a_lo_sumo_un_ulp(potencias_node):
    # [PROP] SPEC metricas, «Math.pow»: con un exponente que no es 1 ni 2, la libm de
    # Python puede diferir en 1 ulp del pow de V8. Se acepta y se documenta (alfa = 1).
    for x, y, esperado_js in potencias_node:
        assert abs(pow_js(x, y) - esperado_js) <= math.ulp(esperado_js), (x, y)
