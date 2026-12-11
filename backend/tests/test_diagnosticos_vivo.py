"""Diagnósticos (Sesión 12) contra el código antiguo en Node, en grillas inventadas y el escenario B.

Cada caso arma el mismo escenario en Python y en el navegador antiguo (``PF_App.html`` con
``PF_Todo.gs``, vía ``legacy_diagnosticos``) y compara todos los diagnósticos con el orden
de las claves (``json_js``). El HTML de ``textoChoqueMalla`` se compara sin etiquetas ni
entidades, y sus negritas aparte.
"""

from __future__ import annotations

import json

import pytest

from apoyo import a_js, json_js
from apoyo_diagnosticos import escenario_diag_js, escenario_diag_py, grilla_diagnosticos, grilla_modificada
from apoyo_movimientos import escenario_b
from motor.catalogo import construir_catalogo, curso_desde_paralelo
from motor.cambios import celdas_cambiadas, marcas_a3_cambiadas
from motor.constantes import TOTAL_BLOQUES
from motor.diagnosticos import (carreras_de, chocan_entre, choques_de_malla_todos, clases_movibles_de_sala,
                                combinaciones, conflictos_de_profesores, conflictos_profesor_asig, diagnostico_reparto,
                                es_prestacion, fuera_de_planilla, horas_faltantes, info_salas, nombre_de,
                                paralelos_sin_clases, por_que_reparto, profesores_asig, revisar_horas, semestre_de,
                                sobrecupo_total, solicitudes_a3, sugerencias_distribucion, sugerencias_salas_propias,
                                texto_choque_malla, texto_horas, texto_paralelo, tipo_fuera)
from motor.objeto_js import ordenar_claves

TIPOS = ["CATEDRA", "TALLER", "AYUDANTIA", "LABORATORIO"]

# Lo que hace el navegador; ``__X`` son globales que pone la prueba.
_JS = """
function limpiar(t) { return t.replace(/<[^>]*>/g, '').split('&lt;').join('<').split('&gt;').join('>')
  .split('&quot;').join('"').split('&amp;').join('&'); }
function negritas(t) { var out = [], re = /<b( class="peor")?>(.*?)<\\/b>/g, x;
  while ((x = re.exec(t))) out.push({ texto: limpiar(x[2]), clase: x[1] ? 'peor' : null }); return out; }
ctx.replicas = __R; ctx.busquedaLocal = false; grillaOriginal = H;
var out = {};
out.salasInfo = salasInfo;
out.ayudantes = catalogo.asignaturas.concat(['ZNO0000', 'OII1234']).map(function (a) {
  return [semestreDe(a), nombreDe(a), carrerasDe(a), esPrestacion(a)]; });
out.textoParalelo = catalogo.paralelos.map(textoParalelo);
out.malla = choquesDeMallaTodos();
out.textosMalla = out.malla.map(function (x) { var t = textoChoqueMalla(x); return { texto: limpiar(t), resaltados: negritas(t) }; });
out.chocanEntre = out.malla.map(function (x) { return chocanEntre([x.a, x.b]); })
  .concat([chocanEntre(catalogo.paralelos.slice(0, 4)), chocanEntre(catalogo.paralelos.slice(0, 1))]);
out.fuera = fueraDePlanilla();
out.tipos = Object.keys(out.fuera).map(function (k) { return tipoFuera(out.fuera[k]); });
out.sinHorario = paralelosSinHorario();
out.faltantes = catalogo.paralelos.concat(out.sinHorario).map(horasFaltantes);
out.revisar = m.pfRevisarHoras_(catalogo, cfg.horasMallas, cfg.paralelosCursos).map(function (x) { return [x, m.pfTextoHoras_(x)]; });
D.profesoresCursos = __PROF_CURSOS;
out.asig = catalogo.paralelos.slice(0, 6).concat(out.sinHorario.slice(0, 2)).map(function (p) {
  return ['CATEDRA', 'TALLER', 'AYUDANTIA', 'LABORATORIO'].map(function (t) {
    asig = { id: p, tipo: t, curso: m.pfCursoDesdeParalelo_(p) };
    var r = [profesoresAsig()];
    for (var id = 0; id < 35; id++) r.push(conflictosProfesorAsig(id));
    return r;
  });
});
asig = null;
out.conflictos = conflictosDeProfesores();
out.a3 = solicitudesA3();
out.propias = sugerenciasSalasPropias(); out.sinEspacio = piscisSinEspacio;
out.movibles = []; for (var f = 0; f < grilla.length + 1; f++) out.movibles.push(clasesMoviblesDeSala(f));
out.distribucion = sugerenciasDistribucion();
out.sobrecupo = sobrecupoTotal();
out.reparto = catalogo.asignaturas.slice().sort().map(function (a) {
  var rep = m.pfPorQueReparto_(ctx, a);
  var frases = rep ? rep.filas.map(function (f) { return [m.pfDiagnosticoReparto_(rep, f.paralelo, __R, false),
    m.pfDiagnosticoReparto_(rep, f.paralelo, __R, true)]; }) : [];
  return [rep, frases];
});
ctx.bloquesFoto = __BLOQUES_FOTO;
out.repartoFoto = catalogo.asignaturas.slice().sort().map(function (a) { var rep = m.pfPorQueReparto_(ctx, a);
  return [rep, rep ? rep.filas.map(function (f) { return m.pfDiagnosticoReparto_(rep, f.paralelo, __R, false); }) : []]; });
out.comb = __LISTAS.map(function (l) { return [m.pfCombinaciones_(catalogo, l), m.pfCombinaciones_(catalogo, l, { mejores: 2, limiteNodos: 40 })]; });
grilla = __G1; var cat0 = catalogo; catalogo = m.pfConstruirCatalogo_(__G1, cfg);
out.marcas = marcasA3Cambiadas(); out.celdas = celdasCambiadas();
catalogo = cat0; grilla = H;
out
"""


def _listas(cat):
    a = sorted(cat["asignaturas"])
    return [a[:2], a[:3], a[1:5], a[:6], [a[0], a[0]], [a[0], "ZNO0000", a[1]], [a[0]], ["ZNO0000"], a[::-1][:3]]


def _bloques_foto(cat):
    bf = {p: list(b) for p, b in cat["bloquesPorParalelo"].items()}
    for i, p in enumerate(list(bf)[:3]):
        bf[p] = [(b + 1 + i) % TOTAL_BLOQUES for b in bf[p]]
    bf["ZZZ0000-01"] = [5]
    return bf


def _prof_cursos(cat):
    return {p: "DANI" if i % 2 else "BETO, CARLA" for i, p in enumerate(cat["paralelos"][:4])}


def _python(h, pred, extra, g1, replicas):
    e = escenario_diag_py(h, pred, extra)
    cfg, cat, rec, ctx = e["cfg"], e["cat"], e["rec"], e["ctx"]
    si = info_salas(h, cat)
    out = {"salasInfo": si}
    out["ayudantes"] = [[semestre_de(cfg, a), nombre_de(cfg, a), carreras_de(cfg, a), es_prestacion(cfg, a)]
                        for a in cat["asignaturas"] + ["ZNO0000", "OII1234"]]
    out["textoParalelo"] = [texto_paralelo(p) for p in cat["paralelos"]]
    malla = choques_de_malla_todos(cat, cfg, {})
    out["malla"] = malla
    out["textosMalla"] = [texto_choque_malla(x, e["foto"], cat, replicas) for x in malla]
    out["chocanEntre"] = [chocan_entre([x["a"], x["b"]], ctx["indice"]) for x in malla] + [
        chocan_entre(cat["paralelos"][:4], ctx["indice"]), chocan_entre(cat["paralelos"][:1], ctx["indice"])]
    fuera = fuera_de_planilla(cat, h)
    out["fuera"] = fuera
    out["tipos"] = [tipo_fuera(g, cfg) for g in fuera.values()]
    sin_h = paralelos_sin_clases(cfg, cat)
    out["sinHorario"] = sin_h
    out["faltantes"] = [horas_faltantes(cfg, cat, p) for p in cat["paralelos"] + sin_h]
    out["revisar"] = [[x, texto_horas(x)] for x in revisar_horas(cat, cfg["horasMallas"], cfg["paralelosCursos"])]
    pc = _prof_cursos(cat)
    out["asig"] = [[[profesores_asig(p, t, cat, rec, cfg, pc)]
                    + [conflictos_profesor_asig(i, p, t, cat, rec, cfg, pc) for i in range(35)] for t in TIPOS]
                   for p in cat["paralelos"][:6] + sin_h[:2]]
    out["conflictos"] = conflictos_de_profesores(cat, rec)
    out["a3"] = solicitudes_a3(h, cat, rec)
    propias = sugerencias_salas_propias(h, cat, rec, cfg, si)
    out["propias"] = propias["sugerencias"]
    out["sinEspacio"] = propias["piscisSinEspacio"]
    out["movibles"] = [clases_movibles_de_sala(f, h, cat, rec, cfg, si) for f in range(len(h) + 1)]
    out["distribucion"] = sugerencias_distribucion(h, cat, rec, cfg, si)
    out["sobrecupo"] = sobrecupo_total(h, cat, si)
    ctx = dict(ctx)
    out["reparto"] = []
    for a in sorted(cat["asignaturas"]):
        rep = por_que_reparto(ctx, a)
        frases = [[diagnostico_reparto(rep, f["paralelo"], replicas, False),
                   diagnostico_reparto(rep, f["paralelo"], replicas, True)] for f in rep["filas"]] if rep else []
        out["reparto"].append([rep, frases])
    ctx["bloquesFoto"] = _bloques_foto(cat)
    out["repartoFoto"] = []
    for a in sorted(cat["asignaturas"]):
        rep = por_que_reparto(ctx, a)
        out["repartoFoto"].append([rep, [diagnostico_reparto(rep, f["paralelo"], replicas, False)
                                         for f in rep["filas"]] if rep else []])
    out["comb"] = [[combinaciones(cat, lista), combinaciones(cat, lista, {"mejores": 2, "limiteNodos": 40})]
                   for lista in _listas(cat)]
    cat1 = construir_catalogo(g1, cfg)
    out["marcas"] = marcas_a3_cambiadas(h, g1, cat1, si)
    out["celdas"] = celdas_cambiadas(h, g1, cat1)
    return out, e


def _comparar(py, js):
    for k in js:
        assert json_js(py[k]) == json_js(js[k]), k
    assert list(py) == list(js)


@pytest.mark.parametrize("semilla", [1, 2, 3, 4, 5, 6])
def test_diagnosticos_en_vivo(semilla, legacy_diagnosticos):
    h, pred, extra = grilla_diagnosticos(semilla)
    g1 = grilla_modificada(h, semilla)
    replicas = [1, 3, 20][semilla % 3]
    py, e = _python(h, pred, extra, g1, replicas)
    codigo = (escenario_diag_js(h, pred, extra)
              + _JS.replace("__R", str(replicas)).replace("__PROF_CURSOS", a_js(_prof_cursos(e["cat"])))
              .replace("__BLOQUES_FOTO", a_js(_bloques_foto(e["cat"]))).replace("__LISTAS", a_js(_listas(e["cat"])))
              .replace("__G1", a_js(g1)))
    js = legacy_diagnosticos(codigo, vista={"carreras": {}, "combinacion": None})
    _comparar(py, js)
    # que el escenario cubra lo que dice el SPEC
    assert py["malla"] and py["fuera"] and py["conflictos"] and py["a3"] and py["revisar"] and py["sinHorario"]


def test_escenario_b_en_vivo(legacy_diagnosticos):
    h, pred, extra = escenario_b()
    cat = construir_catalogo(h, {**extra})
    asig = sorted(cat["asignaturas"])
    extra = dict(extra, semestresAsignaturas={a: "1" for a in asig}, carrerasAsignaturas={a: ["ICI"] for a in asig},
                 horasMallas={a: {"CATEDRA": 4, "AYUDANTIA": 2, "TALLER": 0, "LABORATORIO": 0} for a in asig},
                 paralelosCursos=sorted(cat["paralelos"]) + [asig[0] + "-05"])
    py, e = _python(h, pred, extra, grilla_modificada(h, 9), 20)
    codigo = (escenario_diag_js(h, pred, extra)
              + _JS.replace("__R", "20").replace("__PROF_CURSOS", a_js(_prof_cursos(e["cat"])))
              .replace("__BLOQUES_FOTO", a_js(_bloques_foto(e["cat"]))).replace("__LISTAS", a_js(_listas(e["cat"])))
              .replace("__G1", a_js(grilla_modificada(h, 9))))
    js = legacy_diagnosticos(codigo, vista={"carreras": {}, "combinacion": None})
    _comparar(py, js)
    assert py["malla"] and py["reparto"]


@pytest.mark.parametrize("carreras", [{"ICI": True}, {"INF": True, "ICD": True}, {"XYZ": True}])
def test_malla_con_filtro_de_carreras(carreras, legacy_diagnosticos):
    h, pred, extra = grilla_diagnosticos(2)
    e = escenario_diag_py(h, pred, extra)
    js = legacy_diagnosticos(escenario_diag_js(h, pred, extra) + "choquesDeMallaTodos()",
                             vista={"carreras": carreras, "combinacion": None})
    assert json_js(choques_de_malla_todos(e["cat"], e["cfg"], carreras)) == json_js(js)


def test_grilla_grande_en_vivo(legacy_diagnosticos):
    """Más de 64 choques de malla: ``sort`` pasa de la inserción binaria a TimSort. El
    comparador (``a < b ? -1 : 1``) da 1 en los dos sentidos con la misma ``a``, pero los dos
    ``sort`` solo preguntan ``< 0``: queda un empate estable y el resultado es el mismo."""
    h, pred, extra = grilla_diagnosticos(12, salas=18, asignaturas=60, alumnos=900)
    e = escenario_diag_py(h, pred, extra)
    malla = choques_de_malla_todos(e["cat"], e["cfg"], {})
    js = legacy_diagnosticos(escenario_diag_js(h, pred, extra) + "[choquesDeMallaTodos(), conflictosDeProfesores()]",
                             vista={"carreras": {}, "combinacion": None})
    assert len(malla) >= 64
    assert json_js([malla, conflictos_de_profesores(e["cat"], e["rec"])]) == json_js(js)
