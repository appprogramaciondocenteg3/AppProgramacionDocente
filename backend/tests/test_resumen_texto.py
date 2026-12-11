"""El resumen como texto → motor.resumen.texto. Letra por letra con PF_Todo.gs.

pfFilasResumen_ (l. 2706), pfDistribucionTexto_ (l. 2717), pfBloquesTexto_ (l. 2721),
pfTextoResumen_ (l. 2726) y pfTextoModo_ (l. 2884). Asertos de runTestsPF l. 6151,
6161-6164 y 6186.
"""

from __future__ import annotations

import pytest
from apoyo import a_js, pf_fixture

from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.resumen import (
    armar_resumen,
    bloques_texto,
    distribucion_texto,
    filas_resumen,
    texto_modo,
    texto_resumen,
)

_OC_R = {"ICI1111-01": 40, "ICI2222-01": 30, "ICI2222-02": 10, "ICI3333-01": 20, "ICI4444-01": 20}
_EST_R = {"conCarga": 40, "totChoques": 6, "totVentanaCruda": 100, "histChoques": {"0": 36, "1": 2, "2": 2}}


def test_runtests_texto_del_modo():
    assert texto_modo({"busquedaLocal": False, "ventanasPorAlumno": 9.03, "desbalance": 26, "replicas": 20}) == (
        "Mejora local de ventanas: no\nVentanas por alumno: 9\n"
        "Desbalance entre paralelos de una asignatura: 1,3 alumnos (desviación promedio)")


def test_runtests_resumen_en_texto():
    res = armar_resumen(construir_catalogo(pf_fixture(), config_por_defecto()), _OC_R, _EST_R, 2, False, 8)
    assert [[p["curso"], distribucion_texto(p), p["desviacion"]] for p in res["peores"]] == [["ICI2222", "15 · 5", 5]]
    t = texto_resumen(res)
    assert "ICI2222: 15 · 5 (desv. 5)" in t and t.startswith("Mejora local de ventanas: no")


def test_runtests_choques_en_texto():
    cat = {"bloquesPorParalelo": {"X-01": [0], "Y-01": [0]}, "asignaturas": [], "cursoParalelos": {}}
    res = armar_resumen(cat, {}, _EST_R, 2, False, 8, [["X-01", "Y-01"]] * 3)
    assert "X-01 con Y-01 (Lu 1 - 2): 1,5 alumnos" in texto_resumen(res)


_CAT = {
    "asignaturas": ["D", "C", "U"],
    "cursoParalelos": {"D": ["D-01", "D-02"], "C": ["C-01", "C-02", "C-03"], "U": ["U-01"]},
    "bloquesPorParalelo": {"D-01": [3, 10], "D-02": [4], "C-01": [3, 10], "C-02": [4], "C-03": [20], "U-01": [20]},
}
_OCS = [{}, {"D-01": 7, "D-02": 2, "C-01": 1234567, "C-02": 0.04, "C-03": 3, "U-01": 9}]
_ESTS = [
    {"conCarga": 0, "totChoques": 0, "totVentanaCruda": 0, "histChoques": {}},
    {"conCarga": 2001, "totChoques": 33, "totVentanaCruda": 4001, "histChoques": {"0": 1990}},
]
_FOTOS = [None, [["D-01", "C-01"], ["D-01", "C-01"], ["C-03", "U-01"], ["D-02", "C-02"]]]


@pytest.mark.parametrize("replicas", [1, 3, 20, "2"])
def test_textos_igual_a_node(legacy_js, replicas):
    casos = [(o, e, f) for o in range(2) for e in range(2) for f in range(2)]
    js = legacy_js(f"""(function () {{
      var cat = {a_js(_CAT)}, oc = {a_js(_OCS)}, es = {a_js(_ESTS)}, fo = {a_js(_FOTOS)};
      return {a_js(casos)}.map(function (c) {{
        var r = m.pfArmarResumen_(cat, oc[c[0]], es[c[1]], {a_js(replicas)}, c[2] === 1, 8, fo[c[2]]);
        return [m.pfFilasResumen_(r), m.pfTextoResumen_(r), r.peores.map(m.pfDistribucionTexto_),
                r.choquesTop.map(m.pfBloquesTexto_)];
      }});
    }})()""")
    for (o, e, f), (filas, texto, dist, bloques) in zip(casos, js):
        res = armar_resumen(_CAT, _OCS[o], _ESTS[e], replicas, f == 1, 8, _FOTOS[f])
        assert filas_resumen(res) == filas
        assert texto_resumen(res) == texto
        assert [distribucion_texto(p) for p in res["peores"]] == dist
        assert [bloques_texto(p) for p in res["choquesTop"]] == bloques


def test_texto_con_servicio_y_bloques_nulos_igual_a_node(legacy_js):
    """Un resumen armado a mano (como el de la API): servicio verdadero y bloque nulo."""
    res = {"busquedaLocal": 1, "alumnos": 0.04, "alumnosConChoque": -2.35, "porcentajeConChoque": 0,
           "choques": None, "ventanasPorAlumno": "3", "desbalance": 1e21, "asignaturasConVarios": 0,
           "peores": [], "choquesTop": [{"a": "A", "b": "B", "alumnos": 2, "servicio": True,
                                         "bloques": [{"bloque": "Lu 1 - 2"}, {"bloque": None}]}]}
    assert texto_resumen(res) == legacy_js(f"m.pfTextoResumen_({a_js(res)})")


@pytest.mark.parametrize("info", [
    {"busquedaLocal": True, "ventanasPorAlumno": 1.2222222222222223, "desbalance": 0.5, "replicas": 1},
    {"busquedaLocal": 0, "ventanasPorAlumno": 0, "desbalance": 0, "replicas": 0},
    {"busquedaLocal": "sí", "ventanasPorAlumno": 0.04, "desbalance": 7, "replicas": "2"},
    {"ventanasPorAlumno": 25700.55, "desbalance": 1234567, "replicas": None},
    {},
])
def test_texto_modo_igual_a_node(legacy_js, info):
    assert texto_modo(info) == legacy_js(f"m.pfTextoModo_({a_js(info)})")
