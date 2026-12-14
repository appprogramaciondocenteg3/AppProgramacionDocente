"""Otras ediciones (Sesión 11b) en vivo con Node: el motor Python contra ``PF_App.html``.

Cadenas al azar que mezclan las ediciones de R-EDI (tipo, A3, eliminar, cambiar sala,
invertir profesores, eliminar los de fuera de la planilla, las sugerencias de distribución
y de salas propias) con movimientos, y después las deshacen todas. En cada paso se
comparan la grilla, la fotografía, el estado, ``bloquesFoto``, los pendientes y **la pila
entera** con el orden de las claves (``json_js``). Las funciones del navegador se cargan con
``tools/paridad/cargar-cliente.js`` (fixture ``legacy_ediciones``) sin tocar ``legacy/``.
Datos inventados (``grilla_inventada``, ``grilla_diagnosticos``).
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

import pytest

from apoyo import a_js, json_js
from apoyo_diagnosticos import grilla_diagnosticos
from motor.azar import mulberry32
from motor.cambios import (alternar_a3, aplicar_cambio_sala, cambiar_sala, cambiar_tipo, contexto_de_trabajo,
                           deshacer, eliminar_clase, eliminar_fuera, estudiantes_de_celda, fila_de_bloque,
                           intercambiar_salas, invertir_profesores, mover_clase, nombres_salas, salas_libres,
                           salas_mismo_bloque, se_puede_invertir, trabajo_inicial)
from motor.catalogo import construir_catalogo
from motor.config import config_por_defecto
from motor.diagnosticos import fuera_de_planilla, info_salas, sugerencias_distribucion, sugerencias_salas_propias
from test_cambios_vivo import _grilla

TIPOS = ["CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"]
OPS = ["tipo", "a3", "eliminar", "sala", "profesores", "fuera", "distribucion", "salaPropia", "mover", "deshacer"]

# Driver de la app: elige la clase como el panel (mov) y llama a la función del navegador.
JS_CADENA = """
  function foto() { return JSON.parse(JSON.stringify([grilla, ctx.fotografia, ctx.estado, ctx.bloquesFoto,
                                                      pendientes, pilaDeshacer])); }
  function E(f, c) { return catalogo.entradas.filter(function (x) { return x.fila === f && x.columna === c; })[0]; }
  function elegir(o) { var e = E(o.fila, o.columna); mov = { entrada: e, paralelo: o.paralelo, idBloque: e.bloque,
                                                            columna: o.columna }; }
  var pasos = [foto()];
  OPS.forEach(function (o) {
    if (o.op === 'tipo') { elegir(o); cambiarTipo(o.tipo); }
    else if (o.op === 'a3') { elegir(o); alternarA3(); }
    else if (o.op === 'eliminar') { elegir(o); eliminarClase(); }
    else if (o.op === 'sala') { elegir(o); abrirCambioSala(); cambiarSala(o.k); }
    else if (o.op === 'profesores') { mov = null; invertirProfesores(o.paralelo); }
    else if (o.op === 'fuera') { marcadosFuera = {}; o.marcados.forEach(function (k) { marcadosFuera[k] = true; });
                                 eliminarFuera(); }
    else if (o.op === 'distribucion') { mov = null; aplicarDistribucion(o.k); }
    else if (o.op === 'salaPropia') { mov = null; aplicarSugerenciaSala(o.k); }
    else if (o.op === 'mover') { elegir(o); mov.destino = o.destino; mov.sala = o.sala; mov.verificacion = null;
                                 aplicarMovimiento(); }
    else if (o.op === 'deshacer') { mov = null; deshacerUltimo(); }
    pasos.push(foto());
  });
  pasos"""


def _preparar_js(cfg: dict[str, Any], replicas: int, busqueda_local: bool) -> str:
    """La app cargada: ``cfg``, ``grilla``, ``catalogo``, ``recursos``, ``salasInfo`` y la
    fotografía generada en la app."""
    return (f"cfg = m.pfConfigPorDefecto(); Object.assign(cfg, {a_js(cfg)}); grilla = H.map(function (f) "
            "{ return f.slice(); }); catalogo = m.pfConstruirCatalogo_(grilla, cfg); "
            "recursos = m.pfRecursos_(grilla, catalogo, cfg.horasMallas); armarSalas(); "
            f"__PREDICCION = P; generarFotografia({replicas}, {a_js(busqueda_local)}, false, '');")


def _foto(t: dict[str, Any]) -> list[Any]:
    return [t["grilla"], t["fotografia"], t["estado"], t["bloquesFoto"], t["pendientes"], t["pila"]]


class Cadena:
    """Aplica en Python las ediciones elegidas al azar y anota cada una para repetirla en Node."""

    def __init__(self, h: list[list[Any]], p: list[list[Any]], cfg: dict[str, Any], replicas: int,
                 busqueda_local: bool) -> None:
        self.p, self.cfg = p, cfg
        self.nombres = nombres_salas(h)
        self.info = info_salas(h, construir_catalogo(h, cfg))  # salasInfo: una vez, con la grilla cargada
        self.t = trabajo_inicial(h, p, cfg, replicas, busqueda_local)
        self.pasos = [_foto(self.t)]
        self.ops: list[dict[str, Any]] = []

    def _anotar(self, t: dict[str, Any], op: dict[str, Any]) -> None:
        self.t = t
        self.ops.append(op)
        self.pasos.append(_foto(t))

    def _entrada(self, rnd: Any, replica: bool = False) -> dict[str, Any]:
        es = [e for e in construir_catalogo(self.t["grilla"], self.cfg)["entradas"] if replica or not e["replica"]]
        return es[math.floor(rnd() * len(es))]

    def aplicar(self, nombre: str, rnd: Any) -> bool:
        """Aplica una edición del tipo ``nombre``; ``False`` si no hay ninguna posible ahora."""
        t, cfg = self.t, self.cfg
        if nombre == "deshacer":
            self._anotar(deshacer(t), {"op": "deshacer"})
            return True
        if nombre in ("fuera", "distribucion", "salaPropia", "profesores"):
            return self._sin_clase(nombre, rnd)
        e = self._entrada(rnd, replica=nombre == "eliminar" and rnd() < 0.2)
        base = {"op": nombre, "fila": e["fila"], "columna": e["columna"], "paralelo": e["paralelo"]}
        if nombre == "tipo":
            tipo = TIPOS[math.floor(rnd() * 4)]
            self._anotar(cambiar_tipo(t, cfg, e, e["paralelo"], tipo), dict(base, tipo=tipo))
        elif nombre == "a3":
            self._anotar(alternar_a3(t, e, e["paralelo"], self.nombres), base)
        elif nombre == "eliminar":
            self._anotar(eliminar_clase(t, cfg, self.p, e, e["paralelo"]), base)
        elif nombre == "sala":
            libres = salas_mismo_bloque(t["grilla"], e, cfg)
            if not libres:
                return False
            k = math.floor(rnd() * len(libres))
            self._anotar(cambiar_sala(t, cfg, e, e["paralelo"], libres[k], self.nombres), dict(base, k=k))
        elif nombre == "mover":
            bpp = construir_catalogo(t["grilla"], cfg)["bloquesPorParalelo"]
            destino = math.floor(rnd() * 35)
            if destino in bpp[e["paralelo"]]:
                return False
            g = t["grilla"]
            libres = salas_libres(g, fila_de_bloque(g, destino), e["columna"],
                                  estudiantes_de_celda(g[e["fila"]], e["columna"]), cfg)
            if not libres:
                return False
            s = libres[0]
            self._anotar(mover_clase(t, cfg, self.p, e, e["paralelo"], e["bloque"], destino, s["columna"],
                                     s["nombre"], self.nombres), dict(base, destino=destino, sala=s))
        return True

    def _sin_clase(self, nombre: str, rnd: Any) -> bool:
        t, cfg = self.t, self.cfg
        ctx = contexto_de_trabajo(t, cfg)
        cat, rec, g = ctx["catalogo"], ctx["recursos"], t["grilla"]
        if nombre == "profesores":
            paralelos = list(dict.fromkeys(e["paralelo"] for e in cat["entradas"]))
            p = paralelos[math.floor(rnd() * len(paralelos))]
            self._anotar(invertir_profesores(t, cfg, p), {"op": nombre, "paralelo": p})
        elif nombre == "fuera":
            claves = list(fuera_de_planilla(cat, g))
            if not claves:
                return False
            marcados = [k for k in claves if rnd() < 0.5] + (["ZZZ0000-1"] if rnd() < 0.3 else [])
            if rnd() < 0.5:
                marcados.reverse()
            self._anotar(eliminar_fuera(t, cfg, marcados), {"op": nombre, "marcados": marcados})
        elif nombre == "distribucion":
            ops = sugerencias_distribucion(g, cat, rec, cfg, self.info)
            if not ops:
                return False
            k = math.floor(rnd() * len(ops))
            o = ops[k]
            nuevo = (aplicar_cambio_sala(t, cfg, o["a"]["e"], o["a"]["e"]["paralelo"], o["a"]["a"], self.nombres)
                     if o["tipo"] == "mover" else intercambiar_salas(t, o, self.nombres))
            self._anotar(nuevo, {"op": nombre, "k": k, "tipo": o["tipo"]})
        elif nombre == "salaPropia":
            sug = sugerencias_salas_propias(g, cat, rec, cfg, self.info)["sugerencias"]
            if not sug:
                return False
            k = math.floor(rnd() * len(sug))
            x = sug[k]
            self._anotar(aplicar_cambio_sala(t, cfg, x["e"], x["e"]["paralelo"], x["sala"]["columna"] - 1,
                                             self.nombres), {"op": nombre, "k": k})
        return True

    def deshacer_todo(self) -> None:
        for _ in range(len(self.t["pila"]) + 1):  # la última, con la pila vacía, no hace nada
            self.aplicar("deshacer", None)


def _comparar(legacy_ediciones: Any, c: Cadena, h: list[list[Any]], p: list[list[Any]], replicas: int,
              busqueda_local: bool) -> None:
    js = legacy_ediciones(_preparar_js(c.cfg, replicas, busqueda_local) + JS_CADENA, H=h, P=p, OPS=c.ops)
    assert len(js) == len(c.pasos)
    for i, (py, esperado) in enumerate(zip(c.pasos, js)):
        op = c.ops[i - 1] if i else None
        assert json_js(py) == json_js(esperado), f"paso {i}: {op}"


def _cadena(c: Cadena, semilla: int, n: int, pesos: dict[str, int]) -> Counter:
    rnd = mulberry32(semilla)
    bolsa = [k for k, v in pesos.items() for _ in range(v)]
    hechos: Counter = Counter()
    intentos = 0
    while sum(hechos.values()) < n and intentos < 20 * n:
        intentos += 1
        nombre = bolsa[math.floor(rnd() * len(bolsa))]
        if c.aplicar(nombre, rnd):
            hechos[nombre] += 1
    return hechos


def _dos_profesores(h: list[list[Any]], semilla: int) -> list[list[Any]]:
    """Algunas clases con dos o tres profesores («B, A»), para que invertir cambie algo."""
    rnd = mulberry32(semilla + 101)
    listas = ["BETO, ANA", "ANA, BETO, CARL", " CARL ,, DANI ", "DANI"]
    for f in h[2:]:
        for c in range(3, len(f) - 5, 5):
            if f[c] and rnd() < 0.35:
                f[c + 2] = listas[math.floor(rnd() * len(listas))]
    return h


PESOS_REPLICA = {"tipo": 3, "a3": 3, "eliminar": 3, "sala": 3, "profesores": 3, "mover": 2, "deshacer": 1}
PESOS_DIAG = {"tipo": 2, "a3": 2, "eliminar": 2, "sala": 2, "profesores": 2, "fuera": 2, "distribucion": 3,
              "salaPropia": 3, "mover": 1, "deshacer": 1}


@pytest.mark.parametrize("semilla, busqueda_local", [(3, True), (8, False), (13, True), (21, True), (34, False)])
def test_cadena_con_replica_y_a3(legacy_ediciones, semilla, busqueda_local):
    """Grillas con réplica S4 → S3 y A3: tipo, A3, eliminar, cambiar sala, profesores, mover."""
    h, p = _grilla(semilla)
    h = _dos_profesores(h, semilla)
    cfg = config_por_defecto()
    cfg.update({"semilla": semilla, "ventanaIdeal": 4, "salasReplica": {"S4": "S3"}})
    c = Cadena(h, p, cfg, 2, busqueda_local)
    _cadena(c, semilla, 14, PESOS_REPLICA)
    c.deshacer_todo()
    _comparar(legacy_ediciones, c, h, p, 2, busqueda_local)
    assert json_js(c.pasos[-1]) == json_js(c.pasos[0])  # filas completas: vuelve exactamente al inicio


@pytest.mark.parametrize("semilla", [2, 5, 12])
def test_cadena_con_diagnosticos(legacy_ediciones, semilla):
    """Grillas de diagnósticos: excluidas, PISCIS, sobrecupo y A3; con las sugerencias aplicadas."""
    h, p, extra = grilla_diagnosticos(semilla)
    h = _dos_profesores(h, semilla)
    cfg = config_por_defecto()
    cfg.update(extra)
    cfg.update({"semilla": semilla, "ventanaIdeal": 4})
    c = Cadena(h, p, cfg, 1, True)
    hechos = _cadena(c, semilla * 3 + 1, 16, PESOS_DIAG)
    c.deshacer_todo()
    _comparar(legacy_ediciones, c, h, p, 1, True)
    assert json_js(c.pasos[-1]) == json_js(c.pasos[0])
    assert hechos["distribucion"] + hechos["salaPropia"] + hechos["fuera"] > 0


def test_cubre_cada_tipo_de_cambio(legacy_ediciones):
    """Las cadenas de arriba pasan por todos los tipos de cambio y por los casos raros."""
    vistos: Counter = Counter()
    for semilla in (3, 8, 13, 21, 34):
        h, p = _grilla(semilla)
        h = _dos_profesores(h, semilla)
        cfg = config_por_defecto()
        cfg.update({"semilla": semilla, "ventanaIdeal": 4, "salasReplica": {"S4": "S3"}})
        c = Cadena(h, p, cfg, 2, True)
        _cadena(c, semilla, 14, PESOS_REPLICA)
        _contar(c, vistos)
    for semilla in (2, 5, 12):
        h, p, extra = grilla_diagnosticos(semilla)
        h = _dos_profesores(h, semilla)
        cfg = config_por_defecto()
        cfg.update(extra)
        cfg.update({"semilla": semilla, "ventanaIdeal": 4})
        c = Cadena(h, p, cfg, 1, True)
        _cadena(c, semilla * 3 + 1, 16, PESOS_DIAG)
        _contar(c, vistos)
    for clave in ("actividad", "a3", "eliminar", "foto", "eliminarVarios", "intercambio", "profesores",
                  "mover", "sala", "réplica eliminada", "tipo de la réplica", "a3 quitada", "sin cambio"):
        assert vistos[clave] > 0, (clave, vistos)


def _contar(c: Cadena, vistos: Counter) -> None:
    """Cuenta, paso a paso, el tipo de cada cambio aplicado y los casos raros que cubre."""
    for i, op in enumerate(c.ops):
        antes, despues = c.pasos[i], c.pasos[i + 1]
        if op["op"] == "deshacer":
            continue
        if json_js(antes) == json_js(despues):
            vistos["sin cambio"] += 1
            continue
        nuevos = despues[4][len(antes[4]):]
        for cambio in nuevos:
            vistos[cambio.get("tipo") or ("mover" if cambio["reubicar"] else "sala")] += 1
            vistos["réplica eliminada"] += "(y su réplica)" in cambio.get("texto", "")
            vistos["a3 quitada"] += "ya no pide" in cambio.get("texto", "")
        if op["op"] == "tipo":
            vistos["tipo de la réplica"] += len(despues[5][-1]["celdas"]) == 2


# --- casos dirigidos ---


def test_eliminar_la_ultima_clase_y_deshacer(legacy_ediciones):
    """Sin clases, el paralelo sale del horario: cambios ``eliminar`` y ``foto``; deshacer quita los dos."""
    h, p = _grilla(6)
    cfg = config_por_defecto()
    cfg.update({"semilla": 6, "ventanaIdeal": 4, "salasReplica": {"S4": "S3"}})
    c = Cadena(h, p, cfg, 3, False)
    cat = construir_catalogo(h, cfg)
    for paralelo in [q for q, b in cat["bloquesPorParalelo"].items() if len(b) == 1][:2]:
        e = next(x for x in construir_catalogo(c.t["grilla"], cfg)["entradas"]
                 if x["paralelo"] == paralelo and not x["replica"])
        c._anotar(eliminar_clase(c.t, cfg, p, e, paralelo),
                  {"op": "eliminar", "fila": e["fila"], "columna": e["columna"], "paralelo": paralelo})
    assert [x.get("tipo") for x in c.t["pendientes"]] == ["eliminar", "foto", "eliminar", "foto"]
    assert [u["nPendientes"] for u in c.t["pila"]] == [2, 2]
    c.deshacer_todo()
    assert len(c.pasos[-2][4]) == 0
    _comparar(legacy_ediciones, c, h, p, 3, False)


def test_fuera_en_el_orden_de_marcado(legacy_ediciones):
    """Varios grupos marcados al revés (el texto usa los 4 primeros y «…»), una clave que ya no
    está y, después, una sola. Las claves son textos que se normalizan como paralelo, así que
    nunca son números: ``Object.keys(marcadosFuera)`` es el orden en que se marcaron."""
    h, p, extra = grilla_diagnosticos(7)
    vacias = [(f, 3 + 5 * s) for f in range(2, len(h)) for s in range(6) if not h[f][3 + 5 * s]]
    for (f, col), valor in zip(vacias[:5], ["ZQA0001-1", "ZQB0002-3", "ZQA0001-1", "ZQC0003-2", "ZQD0004-1"]):
        h[f][col] = valor
    cfg = config_por_defecto()
    cfg.update(extra)
    cfg.update({"semilla": 7})
    c = Cadena(h, p, cfg, 1, False)
    claves = list(fuera_de_planilla(construir_catalogo(h, cfg), h))
    assert len(claves) > 4 and "ZQA0001-1" in claves
    marcados = ["ZZZ0000-9"] + list(reversed(claves))
    c._anotar(eliminar_fuera(c.t, cfg, marcados[:-1]), {"op": "fuera", "marcados": marcados[:-1]})
    c._anotar(eliminar_fuera(c.t, cfg, ["ZQB0002-3"]), {"op": "fuera", "marcados": ["ZQB0002-3"]})  # ya no está
    c._anotar(eliminar_fuera(c.t, cfg, [marcados[-1]]), {"op": "fuera", "marcados": [marcados[-1]]})
    c.deshacer_todo()
    _comparar(legacy_ediciones, c, h, p, 1, False)
    assert c.pasos[1][4][0]["texto"].endswith("…)")
    assert json_js(c.pasos[2]) == json_js(c.pasos[1])
    assert " 1 curso que " in c.pasos[3][4][1]["texto"]


def test_se_puede_invertir_como_el_panel(legacy_ediciones):
    """La condición del botón «invertir cátedra ↔ taller» de ``pintarDetalleClase``."""
    casos = []
    for semilla in (3, 8, 13, 21):
        h, _ = _grilla(semilla)
        for f in h[2:]:  # profesores distintos por tipo, para que el botón aparezca
            for c in (3, 8):
                if f[c] and f[c + 1] == "TALLER":
                    f[c + 2] = "BETO, ANA"
        cfg = config_por_defecto()
        cfg.update({"semilla": semilla, "salasReplica": {"S4": "S3"}})
        ctx = contexto_de_trabajo(trabajo_inicial(h, _, cfg, 1, False), cfg)
        paralelos = list(dict.fromkeys(e["paralelo"] for e in ctx["catalogo"]["entradas"]))
        py = [se_puede_invertir(ctx["recursos"], q) for q in paralelos]
        js = legacy_ediciones(f"cfg = m.pfConfigPorDefecto(); Object.assign(cfg, {a_js(cfg)}); "
                              "catalogo = m.pfConstruirCatalogo_(H, cfg); "
                              "recursos = m.pfRecursos_(H, catalogo, cfg.horasMallas); "
                              """Q.map(function (p) {
                                var prof = m.pfProfesorDelParalelo_(recursos, p);
                                if (!prof.profesores.length) return false;
                                var pa = prof.porActividad || {};
                                var tiposP = Object.keys(pa).filter(function (t) { return pa[t].length; });
                                var distintos = tiposP.some(function (t) { return pa[t].join(',') !== pa[tiposP[0]].join(','); });
                                return !!(pa.CATEDRA && pa.TALLER && distintos);
                              })""", H=h, Q=paralelos)
        assert py == js
        casos += py
    assert True in casos and False in casos


@pytest.mark.parametrize("semilla", [4, 17])
def test_cadena_con_filas_cortas(legacy_ediciones, semilla):
    """Filas sin las celdas vacías del final: escribir y deshacer las alargan igual que en JS."""
    h, p = _grilla(semilla)
    h = _dos_profesores(h, semilla)
    for f in h[2:]:
        while f and f[-1] in ("", None):
            f.pop()
    cfg = config_por_defecto()
    cfg.update({"semilla": semilla, "ventanaIdeal": 4, "salasReplica": {"S4": "S3"}})
    c = Cadena(h, p, cfg, 1, False)
    _cadena(c, semilla + 50, 12, PESOS_REPLICA)
    c.deshacer_todo()
    _comparar(legacy_ediciones, c, h, p, 1, False)


@pytest.mark.parametrize("replicas", [0, None])
def test_tipo_desconocido_y_replicas_cero(legacy_ediciones, replicas):
    """Un tipo anterior que no es de los 4 («seminario») o vacío, y el cambio ``foto`` con R 0
    o ``None`` (``R()`` da 1)."""
    h, p = _grilla(6)
    cfg = config_por_defecto()
    cfg.update({"semilla": 6, "ventanaIdeal": 4})
    clases = [e for e in construir_catalogo(h, cfg)["entradas"] if not e["replica"]]
    h[clases[0]["fila"]][clases[0]["columna"] + 1] = "seminario"
    h[clases[1]["fila"]][clases[1]["columna"] + 1] = ""
    c = Cadena(h, p, cfg, replicas, True)
    for e in clases[:2]:
        c._anotar(cambiar_tipo(c.t, cfg, e, e["paralelo"], "LABORATORIO"),
                  {"op": "tipo", "fila": e["fila"], "columna": e["columna"], "paralelo": e["paralelo"],
                   "tipo": "LABORATORIO"})
    cuenta = Counter(x["paralelo"] for x in construir_catalogo(h, cfg)["entradas"])
    e = next(x for x in clases[2:] if cuenta[x["paralelo"]] == 1)
    unica = e["paralelo"]
    c._anotar(eliminar_clase(c.t, cfg, p, e, unica),
              {"op": "eliminar", "fila": e["fila"], "columna": e["columna"], "paralelo": unica})
    assert [x["texto"].split(": ")[-1] for x in c.t["pendientes"][:2]] == ["seminario → laboratorio",
                                                                          "sin tipo → laboratorio"]
    assert c.t["pendientes"][-1]["replicas"] == 1
    c.deshacer_todo()
    _comparar(legacy_ediciones, c, h, p, "null" if replicas is None else replicas, True)
