"""Revisión de la Sesión 11 (specs/cambios/SPEC.md › Revisión): pruebas que faltaban.

- H1: un índice de fila decimal (``3.0``) no debe mutar la grilla recibida.
- H3: ``validar_mover`` y ``opciones_sala`` contra ``pfMoverParalelo`` y ``pfOpcionesSala`` de
  verdad, con la hoja simulada (``pfHoja_``, ``pfLeerConfig_`` y ``pfEmpezar_`` reemplazadas en
  el contexto de Node; ``pfIntercambiarCeldas_`` corta en cuanto pasan las validaciones).
- H4: mutaciones que sobrevivían: salas con el mismo nombre (``armarSalas``), el cambio ``foto``
  con réplicas 0 (``R()`` = ``replicas || 1``) y una ``ventanaIdeal`` distinta de 4.

Datos inventados (``apoyo_movimientos.grilla_inventada``).
"""

from __future__ import annotations

import copy

import pytest

from apoyo import a_js, json_js
from motor.cambios import (agregar_clase, deshacer, estudiantes_de_celda, fila_de_bloque,
                           mover_clase, mover_en_grilla, nombres_salas, opciones_sala, salas_libres,
                           siguiente_numero, trabajo_inicial, validar_mover)
from motor.catalogo import construir_catalogo
from motor.recursos import construir_recursos
from test_cambios_vivo import _config, _grilla, _preparar_js

_FOTO_JS = ("JSON.parse(JSON.stringify([grilla, ctx.fotografia, ctx.estado, ctx.bloquesFoto, pendientes, "
            "pilaDeshacer.length]))")


def _foto(t):
    return [t["grilla"], t["fotografia"], t["estado"], t["bloquesFoto"], t["pendientes"], len(t["pila"])]


# --- H1: índices de fila decimales ---


def test_fila_decimal_no_muta_la_grilla():
    h, _ = _grilla(5)
    cfg = _config(5)
    cat = construir_catalogo(h, cfg)
    e = next(x for x in cat["entradas"] if not x["replica"])
    destino = next(b for b in range(35) if b not in cat["bloquesPorParalelo"][e["paralelo"]]
                   and salas_libres(h, fila_de_bloque(h, b), -1, None, cfg))
    fd = fila_de_bloque(h, destino)
    cd = salas_libres(h, fd, -1, None, cfg)[0]["columna"] - 1
    antes = json_js(h)
    con_int = mover_en_grilla(h, {"fila": e["fila"], "columna": e["columna"]}, fd, cd, e["paralelo"], cfg)
    con_float = mover_en_grilla(h, {"fila": float(e["fila"]), "columna": e["columna"]}, float(fd), cd,
                                e["paralelo"], cfg)
    assert json_js(h) == antes  # como JS, 3.0 es la fila 3, pero sin tocar la grilla recibida
    assert json_js(con_float) == json_js(con_int)


def test_deshacer_con_fila_decimal_no_muta():
    g = [["Día", "", "Bloque", "a", "b", "c", "d", "e"]]
    t = {"grilla": g, "fotografia": [], "estado": None, "bloquesFoto": None, "pendientes": [{"x": 1}],
         "pila": [{"celdas": [{"fila": 0.0, "columna": 3, "valores": [1, 2, 3, 4, 5]}]}]}
    d = deshacer(t)
    assert d["grilla"] == [["Día", "", "Bloque", 1, 2, 3, 4, 5]]
    assert g == [["Día", "", "Bloque", "a", "b", "c", "d", "e"]]


# --- H3: validaciones de pfMoverParalelo y pfOpcionesSala con la hoja simulada ---

_HOJA_SIMULADA = """
cfg = m.pfConfigPorDefecto(); Object.assign(cfg, CFG); grilla = H;
pfEmpezar_ = function () {}; pfLeerConfig_ = function () { return cfg; };
var HOJA = { getDataRange: function () { return { getValues: function () {
               return grilla.map(function (f) { return f.slice(); }); } }; },
             getRange: function () { return { getFormulas: function () { return [["", "", "", "", ""]]; } }; } };
pfHoja_ = function () { return HOJA; };
pfIntercambiarCeldas_ = function () { throw { valido: true }; };
function probar(p) {
  try { var r = m.pfMoverParalelo(p); return r.error; }
  catch (e) { if (e && e.valido) return 'VALIDO'; throw e; }
}
CASOS.map(function (p) { return [probar(p), m.pfOpcionesSala(p)]; })"""


@pytest.mark.parametrize("semilla", [3, 29])
def test_validar_mover_y_opciones_sala_contra_el_panel(legacy_cliente, semilla):
    h, _ = _grilla(semilla)
    cfg = _config(semilla)
    cat = construir_catalogo(h, cfg)
    rec = construir_recursos(h, cat, cfg.get("horasMallas"))
    ents = cat["entradas"]
    casos = [{"paralelo": e["paralelo"], "fila": e["fila"] + 1, "columna": e["columna"] + 1, "destino": d,
              "columnaDestino": cd + 1, "reubicar": False}
             for e in ents[::4] for d in (0, 7, 14, 34, 35, -1, e["bloque"])
             for cd in cat["columnasDeSala"] + [0, 99]]
    casos += [{"paralelo": "ZZZ0000-01", "fila": 3, "columna": 4, "destino": 2, "columnaDestino": 4},
              {"fila": 3, "columna": 4, "destino": 2, "columnaDestino": 4},
              {"paralelo": ents[0]["paralelo"], "fila": ents[0]["fila"] + 1, "columna": ents[0]["columna"] + 1}]
    js = legacy_cliente(_HOJA_SIMULADA, H=h, CFG=cfg, CASOS=casos)
    vistos = set()
    for p, (error_js, opciones_js) in zip(casos, js):
        r = validar_mover(h, cfg, rec, p)
        assert r.get("error", "VALIDO") == error_js, p
        assert json_js(opciones_sala(h, cfg, p)) == json_js(opciones_js), p
        vistos.add(error_js.split(" ")[0])
    # pasan todas las ramas: válido, columna, bloque, sala, réplica, ocupada, ya tiene clases y origen
    assert {"VALIDO", "Esa", "La", "No"} <= vistos and any("ya tiene clases" in x for x, _ in js)


# --- H4: huecos que dejaban vivas algunas mutaciones ---


def _grilla_piscis(semilla: int):
    """S3 y S4 sin nombre en la fila 1 y con «PISCIS» en la columna Sala: se numeran."""
    h, p = _grilla(semilla)
    for s in (2, 3):
        c = 3 + 5 * s
        h[0][c] = ""
        for f in h[2:]:
            if f[c] and not str(f[c + 3]).startswith("A3"):
                f[c + 3] = "PISCIS"
    return h, p


def test_nombres_salas_como_arma_salas(legacy_cliente):
    h, _ = _grilla_piscis(12)
    cfg = _config(12, replica=False)
    js = legacy_cliente(_preparar_js(cfg, 1, True).split("__PREDICCION")[0]
                        + "var o = {}; for (var k in salasInfo) o[k] = salasInfo[k].nombre; o", H=h)
    nombres = nombres_salas(h)
    assert json_js({str(k): v for k, v in nombres.items()}) == json_js(js)
    assert [nombres[13], nombres[18]] == ["PISCIS 1", "PISCIS 2"]


def test_nombres_de_la_grilla_cargada_tras_mover_a3():
    """[OBS] ``salasInfo`` se arma una vez al cargar (``armarSalas``, PF_App.html l. 355). Al
    mover una clase A3 el origen recibe «PISCIS 1» en la columna Sala y los nombres de la grilla
    nueva cambian: quien llama debe pasar ``nombres_salas`` de la grilla cargada."""
    h, _ = _grilla_piscis(12)
    cfg = _config(12, replica=False)
    fila = next(i for i in range(2, len(h)) if h[i][13])
    h[fila][16] = "A3"
    cat = construir_catalogo(h, cfg)
    e = next(x for x in cat["entradas"] if x["fila"] == fila and x["columna"] == 13)
    destino = next(b for b in range(35) if b not in cat["bloquesPorParalelo"][e["paralelo"]]
                   and salas_libres(h, fila_de_bloque(h, b), -1, None, cfg))
    fd = fila_de_bloque(h, destino)
    cargada = nombres_salas(h)
    g, _, _ = mover_en_grilla(h, e, fd, salas_libres(h, fd, -1, None, cfg)[0]["columna"] - 1, e["paralelo"], cfg,
                              cargada)
    assert g[fila][16] == "PISCIS 1"
    assert nombres_salas(g)[18] == "PISCIS" != cargada[18]


@pytest.mark.parametrize("replicas", [0, None])
def test_cambio_foto_con_replicas_cero(legacy_cliente, replicas):
    h, p = _grilla(6)
    cfg = _config(6)
    t = trabajo_inicial(h, p, cfg, replicas, True)
    cat = construir_catalogo(h, cfg)
    a = cat["asignaturas"][0]
    n = siguiente_numero(a, [], cat)
    sala = salas_libres(h, fila_de_bloque(h, 3), -1, None, cfg)[0]
    t2 = agregar_clase(t, cfg, p, f"{a}-{n}", "CATEDRA", 3, sala["columna"], False, sala["nombre"],
                       nombres_salas(h))
    js = legacy_cliente(
        _preparar_js(cfg, "undefined" if replicas is None else replicas, True)
        + f"asig = {{ id: '{a}-{n:02d}', texto: '{a}-{n}', tipo: 'CATEDRA', existente: false, destino: 3, "
        f"sala: {a_js(sala)}, verificados: {{}} }}; agregarClase(); {_FOTO_JS}", H=h, P=p)
    assert json_js(_foto(t2)) == json_js(js)
    assert t2["pendientes"][1]["replicas"] == 1


def test_mover_y_deshacer_con_otra_ventana_ideal(legacy_cliente):
    h, p = _grilla(8)
    cfg = _config(8)
    cfg["ventanaIdeal"] = 6
    t = trabajo_inicial(h, p, cfg, 1, True)
    cat = construir_catalogo(h, cfg)
    e = next(x for x in cat["entradas"] if not x["replica"])
    destino = next(b for b in range(35) if b not in cat["bloquesPorParalelo"][e["paralelo"]]
                   and salas_libres(h, fila_de_bloque(h, b), e["columna"], None, cfg))
    est = estudiantes_de_celda(h[e["fila"]], e["columna"])
    sala = salas_libres(h, fila_de_bloque(h, destino), e["columna"], est, cfg)[0]
    entrada = {"fila": e["fila"], "columna": e["columna"]}
    t1 = mover_clase(t, cfg, p, entrada, e["paralelo"], e["bloque"], destino, sala["columna"], sala["nombre"],
                     nombres_salas(h))
    copia = copy.deepcopy(t1)
    t2 = deshacer(t1)
    assert json_js(t1) == json_js(copia)
    js = legacy_cliente(
        _preparar_js(cfg, 1, True)
        + f"var a = {_FOTO_JS}; mov = {{ paralelo: {a_js(e['paralelo'])}, entrada: {a_js(entrada)}, "
        f"idBloque: {e['bloque']}, destino: {destino}, sala: {a_js(sala)}, verificacion: null }}; "
        f"aplicarMovimiento(); var b = {_FOTO_JS}; deshacerUltimo(); [a, b, {_FOTO_JS}]", H=h, P=p)
    assert json_js([_foto(t), _foto(t1), _foto(t2)]) == json_js(js)
