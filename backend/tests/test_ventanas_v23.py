"""Sesión RC3 (specs/ventanas-corregidas): el modo ``"v23"`` de las ventanas (V-23).

Regla confirmada [CONF Ignacio 2026-12-14]: las clases en el mismo bloque cuentan como choque
y no como ventana (el traslape deja de sumar 7), y la ventana ideal tiene que ser al menos 1.
Los casos están calculados a mano en el SPEC. El modo antiguo sigue por defecto: G-02 y G-08
no cambian (se comprueban aquí también, con el modo antiguo explícito).
"""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path

import pytest
from apoyo import FIXTURES, json_js, pf_fixture

from motor.azar import mulberry32
from motor.catalogo import ceros, construir_catalogo, ocupacion_completa
from motor.config import config_por_defecto
from motor.constantes import BLOQUES_POR_DIA, TOTAL_BLOQUES, TOTAL_DIAS
from motor.diagnosticos import combinaciones
from motor.fotografia import construir_fotografia, cursos_por_alumno
from motor.metricas import (
    VENTANAS_ANTIGUO,
    VENTANAS_V23,
    VentanaIdealInvalida,
    choques,
    estado_desde_fotografia,
    metricas_alumno,
    modo_ventanas_de_config,
    razones,
    umbral_ventana,
    validar_ventana_ideal,
    ventana,
    ventana_cruda,
    ventana_de_conteos,
    ventana_dia,
)
from motor.movimientos import (
    aplicar_movimiento,
    bloques_con_movimiento,
    contexto,
    metricas_tras_mover,
    preparar_movimiento,
)
from motor.vigencia import huella_config_foto, huella_estado

V23 = {"modo_ventanas": VENTANAS_V23}
ESCENARIO_B = FIXTURES / "escenario-b"


# --- R-MET-01 en v23: casos a mano (SPEC, «Casos calculados a mano») ---

CRUDAS = [  # (bloques, cruda antigua, cruda v23, choques)
    ([0, 0], 7, 0, 1),                 # G-02: dos clases a la vez
    ([0, 0, 0], 14, 0, 2),             # tres clases a la vez
    ([0, 0, 2], 8, 1, 1),              # traslape + 1 libre
    ([3, 3, 4], 8, 1, 1),              # traslape + almuerzo
    ([4, 4], 7, 0, 1),                 # traslape en la tarde, sin almuerzo
    ([0, 0, 7, 9], 8, 1, 1),           # lunes traslape; martes 1 libre
    ([0, 2, 4], 3, 3, 0),              # G-02 sin traslape: igual en los dos modos
    ([0, 6], 6, 6, 0),                 # G-02 sin traslape
    ([], 0, 0, 0),
    ([5], 0, 0, 0),
]


@pytest.mark.parametrize("bloques,antigua,v23,n_choques", CRUDAS)
def test_cruda_a_mano(bloques, antigua, v23, n_choques):
    assert ventana_cruda(bloques) == antigua
    assert ventana_cruda(bloques, modo_ventanas=VENTANAS_ANTIGUO) == antigua
    assert ventana_cruda(bloques, **V23) == v23
    assert choques(bloques) == n_choques  # los choques no cambian con el modo


PENALIZADAS = [  # (bloques, V, penalizada antigua, penalizada v23)
    ([0, 0], 4, 13, 0),          # 4 + 3² = 13 → 0
    ([0, 0, 0], 4, 104, 0),      # 4 + 10² = 104 → 0
    ([0, 0, 2], 4, 20, 1),       # 4 + 4² = 20 → 1
    ([0, 6], 4, 8, 8),           # sin traslape: 4 + 2² = 8 en los dos
    ([0, 3], 1, 2, 2),           # cruda 2 (2 libres, sin almuerzo), V = 1: 1 + 1² = 2
    ([0, 6], 1, 26, 26),         # cruda 6, V = 1: 1 + 5² = 26
    ([0, 6], 2.5, 14.75, 14.75),  # V decimal: 2,5 + 3,5² = 14,75
]


@pytest.mark.parametrize("bloques,v,antigua,v23", PENALIZADAS)
def test_penalizada_a_mano(bloques, v, antigua, v23):
    assert ventana(bloques, v) == antigua
    assert ventana(bloques, v, **V23) == v23


def test_v23_es_la_antigua_sin_repetidos():
    """Propiedad: en v23 la ventana cruda es la antigua sobre los bloques sin repetir (un
    traslape solo suma choques). 3 000 alumnos al azar, como runTestsPF."""
    rnd = mulberry32(2023)
    for _ in range(3000):
        bloques = [math.floor(rnd() * 12) for _ in range(1 + math.floor(rnd() * 8))]
        assert ventana_cruda(bloques, **V23) == ventana_cruda(sorted(set(bloques)))


def test_conteos_igual_a_bloques_en_v23():
    """``ventana_dia`` y ``ventana_de_conteos`` dan lo mismo que ``ventana`` en v23 (como el
    aserto de runTestsPF en el modo antiguo), con hasta 3 clases por bloque."""
    rnd = mulberry32(777)
    for _ in range(2000):
        conteos = ceros(TOTAL_BLOQUES)
        bloques = []
        for _ in range(math.floor(rnd() * 9)):
            b = math.floor(rnd() * TOTAL_BLOQUES)
            if conteos[b] < 3:
                conteos[b] += 1
                bloques.append(b)
        dias = sum(ventana_dia(conteos, d * BLOQUES_POR_DIA, **V23) for d in range(TOTAL_DIAS))
        assert dias == ventana_cruda(bloques, **V23)
        assert ventana_de_conteos(conteos, 4, **V23) == ventana(bloques, 4, **V23)


def test_modo_desconocido():
    with pytest.raises(ValueError, match="modo de ventanas"):
        ventana_cruda([0, 1], modo_ventanas="v09")
    with pytest.raises(ValueError, match="modo de ventanas"):
        ventana_dia([1, 1] + [0] * 33, 0, modo_ventanas="corregido")


# --- R-MET-02 en v23: la ventana ideal tiene que ser al menos 1 ---

@pytest.mark.parametrize("v", [1, 4, 2.5, 1.0, 40])
def test_ventana_ideal_valida(v):
    assert validar_ventana_ideal(v) == v
    assert umbral_ventana(v, **V23) == v


@pytest.mark.parametrize("v", [None, "", 0, -1, 0.5, 0.999, math.nan, math.inf, -math.inf, "4", "abc", True, False, [4]])
def test_ventana_ideal_invalida(v):
    with pytest.raises(VentanaIdealInvalida):
        validar_ventana_ideal(v)
    with pytest.raises(VentanaIdealInvalida):
        umbral_ventana(v, **V23)
    with pytest.raises(VentanaIdealInvalida):
        ventana([], v, **V23)  # también sin clases: el error sale al empezar
    with pytest.raises(VentanaIdealInvalida):
        estado_desde_fotografia([], {}, v, **V23)


def test_ventana_ideal_invalida_es_valueerror():
    assert issubclass(VentanaIdealInvalida, ValueError)


@pytest.mark.parametrize("v,umbral", [("", 4), (None, 4), (0, 4), (-1, 4), ("4", 4), (True, 1)])
def test_modo_antiguo_reemplaza_por_4(v, umbral):
    """El modo antiguo no cambia (R-MET-02 [OBS], specs/metricas)."""
    assert umbral_ventana(v) == umbral


# --- la configuración ---

@pytest.mark.parametrize("config", [None, {}, {"ventanaIdeal": 0}, {"modoVentanas": None, "ventanaIdeal": ""},
                                    {"modoVentanas": "antiguo", "ventanaIdeal": -3}])
def test_config_antigua(config):
    assert modo_ventanas_de_config(config) == VENTANAS_ANTIGUO


def test_config_v23():
    assert modo_ventanas_de_config({"modoVentanas": "v23", "ventanaIdeal": 4}) == VENTANAS_V23
    with pytest.raises(VentanaIdealInvalida):
        modo_ventanas_de_config({"modoVentanas": "v23", "ventanaIdeal": 0})
    with pytest.raises(VentanaIdealInvalida):
        modo_ventanas_de_config({"modoVentanas": "v23"})  # sin ventana ideal
    with pytest.raises(ValueError, match="modo de ventanas"):
        modo_ventanas_de_config({"modoVentanas": "V23", "ventanaIdeal": 4})


def test_config_por_defecto_no_trae_el_modo():
    """Ausente = antiguo: la configuración por defecto (y su huella) son las del original."""
    assert "modoVentanas" not in config_por_defecto()


# --- estado y FO (R-MET-06): ejemplo a mano ---

BPP = {"AAA1001-01": [0], "BBB2002-01": [0], "CCC3003-01": [2], "DDD4004-01": [9]}
FOTO = [["AAA1001-01", "BBB2002-01"], ["AAA1001-01", "CCC3003-01"],
        ["AAA1001-01", "BBB2002-01", "CCC3003-01"], [], None]


def test_estado_a_mano():
    """Alumno 1: [0, 0]; alumno 2: [0, 2]; alumno 3: [0, 0, 2]; dos sin carga.

    v23: crudas 0, 1, 1 → 2; penalizadas iguales (≤ 4) → 2; choques 1, 0, 1 → 2.
    Antiguo: crudas 7, 1, 8 → 16; penalizadas 13, 1, 20 → 34; choques 2.
    """
    v23 = estado_desde_fotografia(FOTO, BPP, 4, **V23)
    assert json_js(v23) == json_js({
        "totVentana": 2, "totVentanaCruda": 2, "totChoques": 2, "conCarga": 3,
        "histVentanaCruda": {"0": 1, "1": 2}, "histChoques": {"0": 1, "1": 2}})
    antiguo = estado_desde_fotografia(FOTO, BPP, 4)
    assert json_js(antiguo) == json_js({
        "totVentana": 34, "totVentanaCruda": 16, "totChoques": 2, "conCarga": 3,
        "histVentanaCruda": {"1": 1, "7": 1, "8": 1}, "histChoques": {"0": 1, "1": 2}})
    assert metricas_alumno(FOTO[2], BPP, 4, **V23) == {"ventana": 1, "ventanaCruda": 1, "choques": 1}


def _catalogo_mano():
    return {"asignaturas": ["AAA1001", "BBB2002"], "cursoParalelos": {"AAA1001": ["AAA1001-01"],
                                                                      "BBB2002": ["BBB2002-01"]}}


def test_razon_ventana_a_mano():
    """razónVentana = Σ penalizadas / (con carga × V): v23 2 / (3 × 4) = 1/6; antiguo 34 / 12."""
    cat = _catalogo_mano()
    cfg = dict(config_por_defecto(), modoVentanas="v23")
    r = razones(cat, {}, estado_desde_fotografia(FOTO, BPP, 4, **V23), cfg)
    assert r["ratioVentana"] == 2 / 12
    r = razones(cat, {}, estado_desde_fotografia(FOTO, BPP, 4), config_por_defecto())
    assert r["ratioVentana"] == 34 / 12


def test_razones_v23_valida_la_ventana_ideal():
    """Antes [OBS]: con V vacía el divisor es 1e-6 (3 000 000 en specs/metricas). En v23 no se acepta."""
    cat = _catalogo_mano()
    estado = {"totVentana": 3, "conCarga": 2, "totChoques": 0}
    antiguo = dict(config_por_defecto(), ventanaIdeal="")
    assert razones(cat, {}, estado, antiguo)["ratioVentana"] == 3 / 1e-6
    for v in ("", 0, -1, None):
        with pytest.raises(VentanaIdealInvalida):
            razones(cat, {}, estado, dict(config_por_defecto(), ventanaIdeal=v, modoVentanas="v23"))


# --- la fotografía: la mejora local decide igual en los dos modos ---

def _leer(nombre):
    return json.loads((ESCENARIO_B / nombre).read_text(encoding="utf-8"))


def _config_b(modo):
    param = _leer("config.json")
    cfg = config_por_defecto()
    cfg["semilla"] = param["semilla"]
    cfg["ventanaIdeal"] = param["ventanaIdeal"]
    if modo:
        cfg["modoVentanas"] = modo
    return cfg


def test_fotografia_b_igual_en_v23(esperado):
    """La mejora local nunca toca un traslape (SPEC, «La mejora local»): la fotografía del
    escenario B en v23 es G-04. Las cifras sí cambian si hay alumnos con traslape."""
    cfg = _config_b("v23")
    cat = construir_catalogo(_leer("horario.json"), cfg)
    foto = construir_fotografia(cursos_por_alumno(_leer("prediccion.json"), cat, cfg), cat, cfg)["fotografia"]
    assert foto == esperado("G-04")["resultado"]["fotografia"]
    v23 = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"], **V23)
    antiguo = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    assert json_js(antiguo) == json_js(esperado("G-06")["resultado"]["estado"])
    assert v23["totChoques"] == antiguo["totChoques"]
    assert v23["conCarga"] == antiguo["conCarga"]
    # cada choque de un alumno quita exactamente 7 ventanas crudas (un traslape por choque)
    assert v23["totVentanaCruda"] == antiguo["totVentanaCruda"] - BLOQUES_POR_DIA * antiguo["totChoques"]


def test_g08_sin_cambios(esperado):
    """G-08 con el modo antiguo (por defecto): la FO no cambia."""
    cfg = _config_b(None)
    cat = construir_catalogo(_leer("horario.json"), cfg)
    foto = construir_fotografia(cursos_por_alumno(_leer("prediccion.json"), cat, cfg), cat, cfg)["fotografia"]
    est = estado_desde_fotografia(foto, cat["bloquesPorParalelo"], cfg["ventanaIdeal"])
    obtenido = razones(cat, ocupacion_completa(cat, foto), est, cfg)
    g08 = esperado("G-08")["resultado"]["conMejoraLocal"]
    for clave in g08:
        assert obtenido[clave] == g08[clave], clave


# --- movimientos: el incremental en v23 es igual al recálculo en v23 ---

def _ctx(modo):
    cfg = config_por_defecto()
    if modo:
        cfg["modoVentanas"] = modo
    cat = construir_catalogo(pf_fixture(), cfg)
    matricula = [["rut", "asignaturas"], [1, "ICI1111, ICI2222"], [2, "ICI1111, ICI3333"],
                 [3, "ICI2222, ICI4444"], [4, "ICI1111, ICI2222, ICI3333, ICI4444"]]
    foto = construir_fotografia(cursos_por_alumno(matricula, cat, cfg), cat, cfg)["fotografia"]
    return cfg, contexto(cat, foto, cfg)


def test_prep_antiguo_igual_al_original():
    """Sin modo, ``prep`` no lleva ``modoVentanas`` (es el del original)."""
    _, ctx = _ctx(None)
    assert "modoVentanas" not in preparar_movimiento(ctx, "ICI2222-01", 1)
    _, ctx = _ctx("v23")
    assert preparar_movimiento(ctx, "ICI2222-01", 1)["modoVentanas"] == "v23"


@pytest.mark.parametrize("paralelo,desde", [("ICI2222-01", 1), ("ICI1111-01", 0), ("ICI3333-01", 4)])
def test_metricas_tras_mover_v23(paralelo, desde):
    """En los 35 destinos, ``metricas_tras_mover`` en v23 == las métricas recalculadas en v23
    (como el aserto de runTestsPF l. 6033-6041 en el modo antiguo). Algunos destinos crean
    traslapes (mover ICI2222-01 al bloque 0 lo junta con ICI1111-01)."""
    _, ctx = _ctx("v23")
    prep = preparar_movimiento(ctx, paralelo, desde)
    afectados = ctx["indice"][paralelo]
    hubo_traslape = False
    for hasta in range(TOTAL_BLOQUES):
        bpp = bloques_con_movimiento(ctx["bloquesPorParalelo"], paralelo, desde, hasta)
        for i, a in enumerate(afectados):
            r = metricas_tras_mover(prep["alumnos"][i], prep, hasta)
            esperado_ = metricas_alumno(ctx["fotografia"][a], bpp, 4, **V23)
            assert r == esperado_, (hasta, a)
            hubo_traslape |= r["choques"] > 0
    assert hubo_traslape


@pytest.mark.parametrize("reubicar", [False, True])
def test_aplicar_movimiento_v23_igual_a_recalculo(reubicar):
    """El estado incremental en v23 == el estado completo en v23 de la fotografía resultante."""
    _, ctx = _ctx("v23")
    est = estado_desde_fotografia(ctx["fotografia"], ctx["bloquesPorParalelo"], 4, **V23)
    for paralelo, desde, hasta in (("ICI2222-01", 1, 0), ("ICI3333-01", 4, 0), ("ICI1111-01", 0, 1)):
        mov = aplicar_movimiento(est, ctx, paralelo, desde, hasta, {"reubicar": reubicar})
        foto = list(ctx["fotografia"])
        for r in mov["reubicaciones"]:
            foto[r["alumno"]] = r["paralelos"]
        completo = estado_desde_fotografia(foto, mov["bloquesPorParalelo"], 4, **V23)
        for clave in ("totChoques", "totVentana", "totVentanaCruda", "conCarga"):
            assert mov["estado"][clave] == completo[clave], (paralelo, clave)
        assert json_js(mov["estado"]["histVentanaCruda"]) == json_js(completo["histVentanaCruda"])


def test_aplicar_rehace_un_prep_de_otro_modo():
    """Un ``prep`` armado en el modo antiguo no se reutiliza en v23."""
    _, ctx_a = _ctx(None)
    _, ctx = _ctx("v23")
    est = estado_desde_fotografia(ctx["fotografia"], ctx["bloquesPorParalelo"], 4, **V23)
    con_prep = aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0, {"prep": preparar_movimiento(ctx_a, "ICI2222-01", 1)})
    sin_prep = aplicar_movimiento(est, ctx, "ICI2222-01", 1, 0)
    assert json_js(con_prep["estado"]) == json_js(sin_prep["estado"])


# --- diagnósticos y vigencia ---

def test_combinaciones_v23():
    """Dos asignaturas que siempre chocan en el bloque 0: la mejor combinación tiene 1 choque y
    0 ventanas en v23 (7 en el modo antiguo)."""
    cat = {"cursoParalelos": {"AAA1001": ["AAA1001-01"], "BBB2002": ["BBB2002-01"]},
           "bloquesPorParalelo": {"AAA1001-01": [0], "BBB2002-01": [0]}}
    antiguo = combinaciones(cat, ["AAA1001", "BBB2002"])
    v23 = combinaciones(cat, ["AAA1001", "BBB2002"], **V23)
    assert antiguo["mejores"][0]["ventanas"] == 7
    assert v23["mejores"][0]["ventanas"] == 0
    assert v23["mejores"][0]["choques"] == antiguo["mejores"][0]["choques"] == 1


def test_huellas():
    """El modo v23 cambia las dos huellas; el antiguo (ausente) deja las del original."""
    cfg = config_por_defecto()
    cat = construir_catalogo(pf_fixture(), cfg)
    v23 = dict(cfg, modoVentanas="v23")
    antiguo = dict(cfg, modoVentanas="antiguo")
    assert huella_estado(cat, "m", antiguo) == huella_estado(cat, "m", cfg)
    assert huella_estado(cat, "m", v23) != huella_estado(cat, "m", cfg)
    assert huella_config_foto(antiguo) == huella_config_foto(cfg)
    assert huella_config_foto(v23) != huella_config_foto(cfg)
    # una huella no valida: con V inválida da un valor, no lanza
    huella_estado(cat, "m", dict(v23, ventanaIdeal=0))


# --- ningún llamado del motor olvida el modo (como tests/test_llamados_con_modo.py, RC1b) ---


MOTOR = Path(__file__).resolve().parents[1] / "motor"
# Funciones con ``modo_ventanas=`` por palabra clave y por defecto el modo antiguo. Un llamado
# sin el modo mezclaría las ventanas antiguas con un estado en v23.
CON_MODO_VENTANAS = frozenset({"busqueda_local", "combinaciones", "estado_desde_fotografia", "metricas_alumno",
                               "umbral_ventana", "ventana", "ventana_cruda", "ventana_de_conteos", "ventana_dia"})


def _sin_modo(codigo: str) -> list[str]:
    arbol = ast.parse(codigo)
    ligados = {n.arg for n in ast.walk(arbol) if isinstance(n, ast.arg)}
    ligados |= {n.id for n in ast.walk(arbol) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    malos = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        f = nodo.func
        nombre = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
        if nombre not in CON_MODO_VENTANAS or (isinstance(f, ast.Name) and nombre in ligados):
            continue
        if not any(k.arg in ("modo_ventanas", None) for k in nodo.keywords):
            malos.append(f"l. {nodo.lineno}: {nombre}")
    return malos


# Sesión 13g: también la API. Un ``estado`` sin el modo y una configuración en v23 dan cifras
# mezcladas sin error (specs/escenario-ventanas).
APP = MOTOR.parent / "app"


@pytest.mark.parametrize("carpeta", [MOTOR, APP], ids=["motor", "app"])
def test_llamados_del_motor_con_modo_ventanas(carpeta):
    archivos = list(carpeta.rglob("*.py"))
    assert archivos
    faltan = {str(p.relative_to(carpeta)): m for p in archivos if (m := _sin_modo(p.read_text(encoding="utf-8")))}
    assert faltan == {}


def test_la_lista_con_modo_ventanas_esta_al_dia():
    """Toda función del motor con ``modo_ventanas`` por defecto está en ``CON_MODO_VENTANAS``."""
    con_defecto = set()
    for p in MOTOR.rglob("*.py"):
        for nodo in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.FunctionDef):
                a = nodo.args
                nombres = [x.arg for x in a.kwonlyargs]
                defectos = [d is not None for d in a.kw_defaults]
                posicionales = [x.arg for x in a.posonlyargs + a.args]
                pos_def = [False] * (len(posicionales) - len(a.defaults)) + [True] * len(a.defaults)
                if any(n == "modo_ventanas" and d for n, d in zip(nombres + posicionales, defectos + pos_def)):
                    con_defecto.add(nodo.name)
    assert con_defecto == CON_MODO_VENTANAS


def test_el_detector_marca_un_llamado_sin_modo():
    assert _sin_modo("from motor.metricas import ventana_cruda\nventana_cruda([0, 0])\n") == ["l. 2: ventana_cruda"]
    assert _sin_modo("m.ventana([0], 4, modo_ventanas=x)\n") == []
    assert _sin_modo("def f(ventana):\n    ventana(1)\n") == []
