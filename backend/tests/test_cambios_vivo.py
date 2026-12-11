"""Cambios (Sesión 11) en vivo con Node: el motor Python contra ``PF_App.html`` y ``PF_Todo.gs``.

Las funciones del navegador se cargan con ``tools/paridad/cargar-cliente.js`` (fixture
``legacy_cliente``), que las extrae de ``PF_App.html`` sin tocar ``legacy/`` y les pone las
variables globales de la app. Grillas inventadas de ``apoyo_movimientos.grilla_inventada``
(datos inventados), con salas réplica y marcas A3 agregadas aquí.
"""

from __future__ import annotations

import math
from typing import Any

import pytest

from apoyo import a_js, json_js
from apoyo_movimientos import escenario_b, grilla_inventada
from motor.azar import mulberry32
from motor.cambios import (agregar_clase, contexto_de_trabajo, deshacer, estimar_agregar, estudiantes_de_celda,
                           fila_de_bloque, id_bloque_de_fila, mover_clase, mover_en_grilla, nombres_salas,
                           offsets_a_limpiar, offsets_a_mover, opciones_sala, paralelos_sin_horario, propuesta_nuevo,
                           repartir_de_nuevo, salas_libres, siguiente_numero, simular_agregar, simular_completo,
                           simular_destino, trabajo_inicial, validar_origen)
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto

REPLICA = {"S4": "S3"}


def _grilla(semilla: int, alumnos: int = 60) -> tuple[list[list[Any]], list[list[Any]]]:
    """Grilla inventada con 4 salas; S4 es réplica de S3 (algunas clases de S3 la llevan) y
    algunas clases piden A3."""
    h, p = grilla_inventada(semilla, salas=4, asignaturas=8, alumnos=alumnos)
    rnd = mulberry32(semilla + 7)
    c3, c4 = 3 + 5 * 2, 3 + 5 * 3
    for f in h[2:]:
        if f[c3] and not f[c4] and rnd() < 0.8:
            f[c4:c4 + 5] = [f[c3], f[c3 + 1], f[c3 + 2], "S4", f[c3 + 4]]
        for c in (3, 8, c3):
            if f[c] and rnd() < 0.25:
                f[c + 3] = "A3*" if rnd() < 0.5 else "A3"
    return h, p


def _config(semilla: int, replica: bool = True) -> dict[str, Any]:
    cfg = config_por_defecto()
    cfg.update({"semilla": semilla, "ventanaIdeal": 4})
    if replica:
        cfg["salasReplica"] = dict(REPLICA)
    return cfg


def _preparar_js(cfg: dict[str, Any], replicas: int, busqueda_local: bool) -> str:
    """El estado de la app cargada: ``cfg``, ``grilla``, ``catalogo``, ``recursos``, ``salasInfo``
    y la fotografía generada en la app (``ctx``)."""
    return (f"cfg = m.pfConfigPorDefecto(); Object.assign(cfg, {a_js(cfg)}); grilla = H.map(function (f) "
            "{ return f.slice(); }); catalogo = m.pfConstruirCatalogo_(grilla, cfg); "
            "recursos = m.pfRecursos_(grilla, catalogo, cfg.horasMallas); armarSalas(); "
            f"__PREDICCION = P; generarFotografia({replicas}, {a_js(busqueda_local)}, false, '');")


# --- mover en la grilla: 35 destinos × salas, con réplica, A3 y destino ocupado ---


@pytest.mark.parametrize("semilla", [3, 11, 29])
def test_mover_en_grilla_35_destinos(legacy_cliente, semilla):
    h, _ = _grilla(semilla)
    cfg = _config(semilla)
    cat = construir_catalogo(h, cfg)
    nombres = nombres_salas(h)
    propias = [e for e in cat["entradas"] if not e["replica"]]
    en_s3 = sorted((e for e in propias if e["columna"] == 13),  # S3: su réplica es S4; primero las que la tienen
                   key=lambda e: h[e["fila"]][18] != h[e["fila"]][13])
    con_a3 = [e for e in propias if e["columna"] != 13 and "A3" in str(h[e["fila"]][e["columna"] + 3])]
    otras = [e for e in propias if e not in en_s3 and e not in con_a3]
    entradas = en_s3[:4] + con_a3[:2] + otras[:2]
    casos = [{"e": {"fila": e["fila"], "columna": e["columna"]}, "p": e["paralelo"], "fd": fila_de_bloque(h, b),
              "cd": cd} for e in entradas for b in range(35) for cd in cat["columnasDeSala"]]
    js = legacy_cliente(
        _preparar_js(cfg, 1, True).split("__PREDICCION")[0]
        + "CASOS.map(function (k) { var g = grilla.map(function (f) { return f.slice(); }); var fm = []; "
          "var nota = moverEnGrilla(g, k.e, k.fd, k.cd, k.p, fm); "
          "return [nota, fm, g[k.e.fila], g[k.fd], g.length]; })",
        H=h, CASOS=casos)
    assert js[0][0] is not None
    vistos = set()
    for k, esperado in zip(casos, js):
        g, nota, formatos = mover_en_grilla(h, k["e"], k["fd"], k["cd"], k["p"], cfg, nombres)
        assert json_js([nota, formatos, g[k["e"]["fila"]], g[k["fd"]], len(g)]) == json_js(esperado), k
        vistos.add(nota)
    assert vistos == {"", " + su réplica", " · se quita su réplica"}  # las tres ramas de la réplica


def test_mover_en_grilla_no_muta_y_filas_raras():
    h, _ = _grilla(5)
    antes = json_js(h)
    cat = construir_catalogo(h, _config(5))
    e = next(x for x in cat["entradas"] if not x["replica"])
    mover_en_grilla(h, e, 9, 8, e["paralelo"], _config(5))
    assert json_js(h) == antes
    with pytest.raises(TypeError):  # g[-1] en JS es undefined: no se lee la última fila de Python
        mover_en_grilla(h, e, -1, 8, e["paralelo"], _config(5))
    g, _, _ = mover_en_grilla(h, e, e["fila"], e["columna"], e["paralelo"], _config(5))
    assert g[e["fila"]][e["columna"]] == ""  # [OBS] origen = destino: la clase desaparece


# --- simulaciones completas ---


@pytest.mark.parametrize("semilla, busqueda_local", [(4, True), (4, False), (17, True), (23, False)])
def test_simulaciones_completas(legacy_cliente, semilla, busqueda_local):
    h, p = _grilla(semilla)
    cfg = _config(semilla)
    t = trabajo_inicial(h, p, cfg, 2, busqueda_local)
    ctx = contexto_de_trabajo(t, cfg)
    nombres = nombres_salas(h)
    rnd = mulberry32(semilla)
    entradas = [e for e in ctx["catalogo"]["entradas"] if not e["replica"]]
    pruebas = []
    for _ in range(6):
        e = entradas[math.floor(rnd() * len(entradas))]
        destino = math.floor(rnd() * 35)
        libres = salas_libres(h, fila_de_bloque(h, destino), e["columna"], None, cfg)
        sala = libres[-1] if libres and rnd() < 0.5 else None
        pruebas.append({"paralelo": e["paralelo"], "entrada": {"fila": e["fila"], "columna": e["columna"]},
                        "idBloque": e["bloque"], "destino": destino, "sala": sala, "elegido": rnd() < 0.5})
    nuevos = [{"id": e["paralelo"], "texto": h[e["fila"]][e["columna"]], "tipo": "TALLER"} for e in entradas[:3]]
    codigo = _preparar_js(cfg, 2, busqueda_local) + """
      var antes = simularCompleto(grilla), r = { antes: antes, destinos: [], agregar: [] };
      PRUEBAS.forEach(function (k) {
        mov = { paralelo: k.paralelo, entrada: k.entrada, idBloque: k.idBloque, destino: k.elegido ? k.destino : -5,
                sala: k.sala };
        var v = simularDestino(k.destino); if (v) delete v.segundos; r.destinos.push(v);
      });
      NUEVOS.forEach(function (a) {
        asig = a; a.destino = null; a.sala = null;
        var est = [], sim = [];
        for (var id = 0; id < 35; id += 5) {
          est.push(estimarAgregar(id)); var v = simularAgregar(id); if (v) delete v.segundos; sim.push(v);
        }
        r.agregar.push([est, sim]);
      });
      var g = grilla.map(function (f) { return f.slice(); }), k = PRUEBAS[0];
      var fd = m.pfFilaDeBloque_(g, k.destino), l = m.pfSalasLibres_(g, fd, -1, null, cfg);
      if (l.length) { moverEnGrilla(grilla, k.entrada, fd, l[0].columna - 1, k.paralelo); reconstruir();
        r.cambian = repartirDeNuevo(); r.reparto = [ctx.fotografia, ctx.estado, ctx.bloquesFoto]; }
      r"""
    js = legacy_cliente(codigo, H=h, P=p, PRUEBAS=pruebas, NUEVOS=nuevos)
    antes = simular_completo(h, p, cfg, busqueda_local, 2)
    assert json_js(antes) == json_js(js["antes"])
    for k, esperado in zip(pruebas, js["destinos"]):
        col = k["sala"]["columna"] if k["elegido"] and k["sala"] else None
        v = simular_destino(h, k["entrada"], k["paralelo"], k["destino"], p, cfg, busqueda_local, 2, col, nombres,
                            antes=antes)
        assert json_js(v) == json_js(esperado)
    for a, (est, sim) in zip(nuevos, js["agregar"]):
        ids = list(range(0, 35, 5))
        assert json_js([estimar_agregar(ctx, a["id"], i, 2) for i in ids]) == json_js(est)
        assert json_js([simular_agregar(h, i, a["texto"], a["tipo"], p, cfg, busqueda_local, 2, antes=antes)
                        for i in ids]) == json_js(sim)
    if "cambian" in js:
        k = pruebas[0]
        fd = fila_de_bloque(h, k["destino"])
        movida, _, _ = mover_en_grilla(h, k["entrada"], fd, salas_libres(h, fd, -1, None, cfg)[0]["columna"] - 1,
                                       k["paralelo"], cfg, nombres)
        r = repartir_de_nuevo(construir_catalogo(movida, cfg), p, cfg, busqueda_local, t["fotografia"])
        assert r["cambian"] == js["cambian"]
        assert json_js([r["fotografia"], r["estado"], r["bloquesFoto"]]) == json_js(js["reparto"])


def test_simulaciones_escenario_b(legacy_cliente):
    """El destino de G-11 con la caché de la app (``simulacionActual``) y sin ella."""
    h, p, extra = escenario_b()
    cfg = config_por_defecto()
    cfg.update(extra)
    col = h[0].index("S3")
    e = {"fila": fila_de_bloque(h, 1), "columna": col}
    js = legacy_cliente(_preparar_js(cfg, 1, True) + f"""
      mov = {{ paralelo: 'CCC3003-01', entrada: {a_js(e)}, idBloque: 1, destino: 14, sala: {{ columna: {col + 1} }} }};
      var v = simularDestino(14); delete v.segundos; var w = simularDestino(14); delete w.segundos; [v, w]""",
                        H=h, P=p)
    v = simular_destino(h, e, "CCC3003-01", 14, p, cfg, True, 1, col + 1, nombres_salas(h))
    assert json_js(v) == json_js(js[0]) == json_js(js[1])
    assert v["delta"] == -1


# --- cadenas de cambios y deshacer ---


def _movimientos(t: dict[str, Any], cfg: dict[str, Any], rnd: Any, n: int) -> list[dict[str, Any]]:
    """Elige ``n`` movimientos válidos sobre el trabajo de Python (como al pinchar en la app)."""
    ctx = contexto_de_trabajo(t, cfg)
    entradas = [e for e in ctx["catalogo"]["entradas"] if not e["replica"]]
    salida = []
    while len(salida) < n:
        e = entradas[math.floor(rnd() * len(entradas))]
        destino = math.floor(rnd() * 35)
        if destino in ctx["catalogo"]["bloquesPorParalelo"][e["paralelo"]]:
            continue
        g = t["grilla"]
        est = estudiantes_de_celda(g[e["fila"]], e["columna"])
        libres = salas_libres(g, fila_de_bloque(g, destino), e["columna"], est, cfg)
        if libres:
            salida.append({"paralelo": e["paralelo"], "entrada": {"fila": e["fila"], "columna": e["columna"]},
                           "idBloque": e["bloque"], "destino": destino, "sala": libres[0]})
    return salida


def _foto(t: dict[str, Any]) -> list[Any]:
    return [t["grilla"], t["fotografia"], t["estado"], t["bloquesFoto"], t["pendientes"], len(t["pila"])]


# 5 y 21: movimientos que cambian los alumnos con choque (``verificado`` ≠ 0)
@pytest.mark.parametrize("semilla, busqueda_local", [(8, True), (13, False), (31, True), (5, True), (21, False)])
def test_cadena_de_movimientos_y_deshacer(legacy_cliente, semilla, busqueda_local):
    h, p = _grilla(semilla)
    cfg = _config(semilla)
    nombres = nombres_salas(h)
    t = trabajo_inicial(h, p, cfg, 3, busqueda_local)
    rnd = mulberry32(semilla)
    pasos, movs = [_foto(t)], []
    for _ in range(4):  # cada movimiento se elige sobre el estado de ese momento
        mv = _movimientos(t, cfg, rnd, 1)[0]
        movs.append(mv)
        t = mover_clase(t, cfg, p, mv["entrada"], mv["paralelo"], mv["idBloque"], mv["destino"],
                        mv["sala"]["columna"], mv["sala"]["nombre"], nombres)
        pasos.append(_foto(t))
    for _ in range(5):  # el quinto, con la pila vacía, no hace nada
        t = deshacer(t)
        pasos.append(_foto(t))
    js = legacy_cliente(_preparar_js(cfg, 3, busqueda_local) + """
      function foto() { return JSON.parse(JSON.stringify([grilla, ctx.fotografia, ctx.estado, ctx.bloquesFoto,
                                                          pendientes, pilaDeshacer.length])); }
      var pasos = [foto()];
      MOVS.forEach(function (k) {
        mov = { paralelo: k.paralelo, entrada: k.entrada, idBloque: k.idBloque, destino: k.destino, sala: k.sala,
                verificacion: null };
        aplicarMovimiento(); pasos.push(foto());
      });
      for (var i = 0; i < 5; i++) { deshacerUltimo(); pasos.push(foto()); }
      pasos""", H=h, P=p, MOVS=movs)
    assert len(js) == len(pasos)
    for i, (py, esperado) in enumerate(zip(pasos, js)):
        assert json_js(py) == json_js(esperado), f"paso {i}"
    assert json_js(pasos[-1]) == json_js(pasos[0])  # filas completas: vuelve exactamente al inicio


# «nuevo primero»: al deshacer el existente queda el agregar y el foto del nuevo (quita 1, no 2)
@pytest.mark.parametrize("semilla, nuevo_primero", [(6, False), (19, False), (6, True)])
def test_agregar_clase_y_deshacer(legacy_cliente, semilla, nuevo_primero):
    h, p = _grilla(semilla)
    cfg = _config(semilla)
    nombres = nombres_salas(h)
    t = trabajo_inicial(h, p, cfg, 2, True)
    cat = construir_catalogo(h, cfg)
    existente = next(e for e in cat["entradas"] if not e["replica"])
    asignatura = cat["asignaturas"][0]
    numero = siguiente_numero(asignatura, [], cat)
    nuevos = [
        {"id": existente["paralelo"], "texto": h[existente["fila"]][existente["columna"]], "tipo": "TALLER",
         "existente": True},
        {"id": f"{asignatura}-{numero:02d}", "texto": f"{asignatura}-{numero}", "tipo": "CATEDRA", "existente": False},
    ]
    if nuevo_primero:
        nuevos.reverse()
    pasos = [_foto(t)]
    for a in nuevos:
        ya = construir_catalogo(t["grilla"], cfg)["bloquesPorParalelo"].get(a["id"]) or []
        destino = next(b for b in range(35) if b not in ya and salas_libres(t["grilla"], fila_de_bloque(t["grilla"], b),
                                                                             -1, None, cfg))
        sala = salas_libres(t["grilla"], fila_de_bloque(t["grilla"], destino), -1, None, cfg)[0]
        a.update(destino=destino, sala=sala, verificacion={"delta": -0.5} if a["existente"] else None)
        t = agregar_clase(t, cfg, p, a["texto"], a["tipo"], destino, sala["columna"], a["existente"], sala["nombre"],
                          nombres, -0.5 if a["existente"] else None)
        pasos.append(_foto(t))
    for _ in range(2):
        t = deshacer(t)
        pasos.append(_foto(t))
    js = legacy_cliente(_preparar_js(cfg, 2, True) + """
      function foto() { return JSON.parse(JSON.stringify([grilla, ctx.fotografia, ctx.estado, ctx.bloquesFoto,
                                                          pendientes, pilaDeshacer.length])); }
      var pasos = [foto()];
      NUEVOS.forEach(function (a) { asig = a; a.verificados = {}; agregarClase(); pasos.push(foto()); });
      deshacerUltimo(); pasos.push(foto()); deshacerUltimo(); pasos.push(foto());
      pasos""", H=h, P=p, NUEVOS=nuevos)
    for i, (py, esperado) in enumerate(zip(pasos, js)):
        assert json_js(py) == json_js(esperado), f"paso {i}"
    tipos = ["agregar", "foto", "agregar"] if nuevo_primero else ["agregar", "agregar", "foto"]
    assert [c.get("tipo") for c in pasos[2][4]] == tipos
    assert len(pasos[3][4]) == (2 if nuevo_primero else 1)


def test_deshacer_regeneracion(legacy_cliente):
    """La entrada de deshacer de ``generarFotografia`` (la crea la Sesión 13) se restaura igual."""
    h, p = _grilla(9)
    cfg = _config(9)
    t = trabajo_inicial(h, p, cfg, 2, True)
    js = legacy_cliente(_preparar_js(cfg, 2, True) + """
      var u0 = [ctx.replicas, ctx.busquedaLocal, ctx.fotografia, ctx.estado, ctx.bloquesFoto];
      generarFotografia(5, false, false, '');
      var entrada = JSON.parse(JSON.stringify(pilaDeshacer[pilaDeshacer.length - 1]));
      var regenerada = [ctx.replicas, ctx.busquedaLocal, ctx.fotografia, ctx.estado, ctx.bloquesFoto];
      deshacerUltimo();
      [entrada, JSON.parse(JSON.stringify(regenerada)),
       JSON.parse(JSON.stringify([ctx.replicas, ctx.busquedaLocal, ctx.fotografia, ctx.estado, ctx.bloquesFoto,
                                  D.fotoPendiente === undefined, pendientes.length]))]""", H=h, P=p)
    entrada, regenerada, despues = js
    r = trabajo_inicial(h, p, cfg, 5, False)
    assert json_js([5, False, r["fotografia"], r["estado"], r["bloquesFoto"]]) == json_js(regenerada)
    con_entrada = dict(r, pila=[entrada])
    d = deshacer(con_entrada)
    assert json_js([d["replicas"], d["busquedaLocal"], d["fotografia"], d["estado"], d["bloquesFoto"],
                    "fotoPendiente" not in d, len(d["pendientes"])]) == json_js(despues)
    assert json_js([d["fotografia"], d["estado"], d["bloquesFoto"]]) == \
        json_js([t["fotografia"], t["estado"], t["bloquesFoto"]])


# --- PF_Mover y PF_Nuevo contra PF_Todo.gs ---


@pytest.mark.parametrize("semilla", [2, 14])
def test_pf_mover_y_pf_nuevo_en_vivo(legacy_js, semilla):
    h, _ = _grilla(semilla)
    cfg = _config(semilla)
    cat = construir_catalogo(h, cfg)
    filas = list(range(-1, len(h) + 1))
    raras = [None, [], ["Lu"], ["Lu 1 - 2", "", "1 - 2"], ["Xx 1 - 2", "", "1 - 2"], ["Lu", "", "constructor"],
             ["Ma 3 - 4", "", " 3 - 4 "], "Lu 1 - 2",
             ["Lu", "3 - 4", "1 - 2"], ["Lu", "1 - 2", ""]]  # el bloque va en la columna C, no en la B
    formulas = [["", "", "", "", ""], ["=A", "", "", "", ""], ["", 0, "", "=B", ""], ["", "", "", "", "=X"],
                ["x"], [], [None, None, "=1", None, None]]
    origenes = [{"paralelo": e["paralelo"], "fila": e["fila"] + 1, "columna": e["columna"] + 1, "destino": d}
                for e in cat["entradas"][:6] for d in (0, 14, 34, 35)]
    origenes += [{"paralelo": "ZZZ0000-01", "fila": 3, "columna": 4, "destino": 1}, {"fila": 3, "columna": 4},
                 {"paralelo": None, "fila": 3, "columna": 9, "destino": 2}, {"paralelo": "X", "fila": 3, "columna": 5}]
    claves = sorted({e["paralelo"][:-3] for e in cat["entradas"]}) + ["NOEXISTE"]
    valores_d = [[f"{c}-{n}"] for c in claves for n in (1, 2, 4, 7, 10)] + [[""], ["ZAA1000-00"]]  # un número NaN («-X») es H8: test_cambios.py
    valores_d += [[f"{c}-{n}"] for c in claves for n in (10, 7)] + [[f"{claves[0]}-07"]]  # repetidos
    js = legacy_js(
        f"(function () {{ var H = {a_js(h)}, cfg = m.pfConfigPorDefecto(); Object.assign(cfg, {a_js(cfg)}); "
        "var cat = m.pfConstruirCatalogo_(H, cfg); return {"
        f"libres: {a_js(filas)}.map(function (f) {{ return [m.pfSalasLibres_(H, f, 8, 25, cfg), "
        "m.pfSalasLibres_(H, f, -1, null), m.pfSalasLibres_(H, f, 13, 70, cfg)]; }), "
        f"ids: {a_js(raras)}.map(m.pfIdBloqueDeFila_).concat(H.map(m.pfIdBloqueDeFila_)), "
        f"offsets: {a_js(formulas)}.map(function (a) {{ return {a_js(formulas)}.map(function (b) {{ "
        "return [m.pfOffsetsAMover_(a, b), m.pfOffsetsALimpiar_(a, b)]; }); }), "
        f"origen: {a_js(origenes)}.map(function (p) {{ var x = {{}}; for (var k in p) if (p[k] !== undefined) "
        "x[k] = p[k]; return [m.pfValidarOrigen_(H, x), (function () { try { return m.pfOpcionesSala ? "
        "null : null; } catch (e) { return null; } })()]; }), "
        "est: H.map(function (f) { return [3, 8, 13, 18].map(function (c) { return m.pfEstudiantesDeCelda_(f, c); }); }), "
        f"siguiente: {a_js(claves)}.map(function (c) {{ return [m.pfSiguienteNumero_(c, [], cat), "
        "m.pfSiguienteNumero_(c, [3, '12', 'x', null, 1e3], cat)]; }), "
        f"sinHorario: {a_js(claves)}.map(function (c) {{ return m.pfParalelosSinHorario_({a_js(valores_d)}, c, cat); }}), "
        "propuesta: cat.paralelos.map(function (p) { return m.pfPropuestaNuevo_(H, cat, p); }) }; })()")
    assert json_js([[salas_libres(h, f, 8, 25, cfg), salas_libres(h, f, -1, None),
                     salas_libres(h, f, 13, 70, cfg)] for f in filas]) == json_js(js["libres"])
    assert json_js([id_bloque_de_fila(f) for f in raras] + [id_bloque_de_fila(f) for f in h]) == json_js(js["ids"])
    assert [[[offsets_a_mover(a, b), offsets_a_limpiar(a, b)] for b in formulas] for a in formulas] == js["offsets"]
    assert json_js([validar_origen(h, o) for o in origenes]) == json_js([x[0] for x in js["origen"]])
    assert json_js([[estudiantes_de_celda(f, c) for c in (3, 8, 13, 18)] for f in h]) == json_js(js["est"])
    assert json_js([[siguiente_numero(c, [], cat), siguiente_numero(c, [3, "12", "x", None, 1e3], cat)]
                    for c in claves]) == json_js(js["siguiente"])
    assert json_js([paralelos_sin_horario(valores_d, c, cat) for c in claves]) == json_js(js["sinHorario"])
    assert json_js([propuesta_nuevo(h, cat, x) for x in cat["paralelos"]]) == json_js(js["propuesta"])
    # pfOpcionesSala lee la hoja; su parte pura (validar, bloque de destino, Est. y salas libres):
    for o in origenes:
        r = opciones_sala(h, cfg, o)
        v = validar_origen(h, o)
        if "error" in v:
            assert r == v
        elif fila_de_bloque(h, o.get("destino", math.nan)) < 0:
            assert r == {"error": "No encontré el bloque de destino en la hoja."}
        else:
            assert r["salas"] == salas_libres(h, fila_de_bloque(h, o["destino"]), v["columna"], r["estudiantes"], cfg)
