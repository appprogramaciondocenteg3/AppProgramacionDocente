"""Revisión de la Sesión 12 (specs/diagnosticos-exportar/SPEC.md › Revisión).

Cada prueba falla con el código anterior a la revisión:
- H1: ``choques_de_malla_todos`` lanzaba ``NotImplementedError`` con 64 pares o más si un
  semestre no es número («Electivo»): el comparador deja de ser un orden. Ahora sigue el
  TimSort de V8 (``motor.timsort_v8``). El orden depende de la versión de V8, así que se
  compara con valores escritos, sacados de Node 26.13.0 (V8 14.6), como manda
  backend/CLAUDE.md; con un semestre numérico se compara en vivo.
- H2: ``combinaciones``: ``total`` se redondeaba una sola vez pasado 2^53; JS redondea en
  cada producto.
- H3: ``seleccion["salas"]`` con columnas enteras (la convención de los dicts de columnas)
  no marcaba ninguna sala: JS no distingue ``3`` de ``"3"``.
"""

from __future__ import annotations

import math

import pytest

from apoyo import a_js, json_js
from apoyo_diagnosticos import escenario_diag_py, grilla_diagnosticos
from motor.cambios import marcas_a3_cambiadas
from motor.diagnosticos import BLOQUEOS_DE_SALA, choques_de_malla_todos, combinaciones, info_salas, tipo_fuera
from motor.diagnosticos.fuera import es_bloqueo
from motor.exportar import clases_visibles, semana_como_tabla, tabla_horarios
from motor.formato import numero_js, orden_utf16_js
from motor.objeto_js import ordenar_v8, verdadero
from motor.timsort_v8 import ordenar_v8_completo

# --- H1: choques de malla con un semestre que no es número y 64 pares o más ---

_SEMESTRES = ["3", "Electivo", "Infinity", "Electivo", "1", "2", "2", "02", "Electivo", "Electivo",
              "Electivo", "02", "3", "02", "02", "3", "Electivo", "3", "Electivo", "1", "02", "3", "3", "2",
              "Infinity", "Electivo", "Infinity", "Electivo", "Infinity", "02", "02", "Electivo", "Infinity", "1",
              "02", "Infinity"]


def _malla_con_electivos() -> tuple[dict, dict]:
    """36 asignaturas de ICI en dos bloques: 156 pares, con «Electivo» (NaN) e «Infinity». Se
    eligió porque ahí el orden de V8 no es el de ``sorted`` ni el de otro ``minGallop``."""
    asigs = [f"Z{chr(65 + i)}{100 + 7 * i}" for i in range(len(_SEMESTRES))]
    cp, entradas = {}, []
    for i, a in enumerate(asigs):
        n = 1 if i % 4 == 0 else 2  # algunas sin alternativa
        cp[a] = [f"{a}-{k + 1:02d}" for k in range(n)]
        entradas.append({"paralelo": cp[a][0], "bloque": 3, "replica": False})
        if i % 3:
            entradas.append({"paralelo": cp[a][-1], "bloque": 17, "replica": False})
    cfg = {"semestresAsignaturas": dict(zip(asigs, _SEMESTRES)), "carrerasAsignaturas": {a: ["ICI"] for a in asigs}}
    return {"entradas": entradas, "cursoParalelos": cp}, cfg


# Node 26.13.0 (V8 14.6): choquesDeMallaTodos() con ese catálogo, como «a|b».
_ESPERADO_H1 = [
    "ZB107-02|ZI156-01", "ZE128-01|Zb331-01", "ZH149-01|ZU240-01", "ZA100-01|ZM184-01", "ZA100-01|ZP205-01",
    "ZA100-01|ZR219-01", "ZA100-01|ZV247-01", "ZA100-01|ZW254-01", "ZB107-01|ZI156-01", "ZB107-01|ZQ212-01",
    "ZB107-02|ZQ212-01", "ZC114-01|ZY268-01", "ZC114-01|Z]296-01", "ZC114-01|Za324-01", "ZD121-01|ZI156-01",
    "ZD121-01|ZQ212-01", "ZE128-01|ZT233-01", "ZE128-01|ZT233-02", "ZH149-02|ZU240-01", "ZI156-01|ZJ163-01",
    "ZI156-01|ZK170-01", "ZI156-01|ZQ212-01", "ZI156-01|ZS226-01", "ZI156-01|ZZ275-01", "ZI156-01|Z\\289-01",
    "ZI156-01|Z`317-01", "ZJ163-01|ZQ212-01", "ZK170-01|ZQ212-01", "ZL177-01|ZU240-01", "ZN191-01|ZU240-01",
    "ZO198-01|ZU240-01", "ZM184-01|ZP205-01", "ZM184-01|ZR219-01", "ZM184-01|ZV247-01", "ZM184-01|ZW254-01",
    "ZC114-02|Z]296-01", "ZI156-01|ZK170-02", "ZI156-01|ZZ275-02", "ZI156-01|Z`317-02", "ZK170-02|ZQ212-01",
    "ZL177-02|ZU240-01", "ZN191-02|ZU240-01", "ZO198-02|ZU240-01", "ZQ212-01|ZS226-01", "ZQ212-01|ZZ275-01",
    "ZQ212-01|Z\\289-01", "ZQ212-01|Z`317-01", "ZU240-01|Z^303-01", "ZU240-01|Z_310-01", "ZU240-01|Zc338-01",
    "ZC114-02|Za324-01", "ZQ212-01|ZZ275-02", "ZQ212-01|Z`317-02", "ZU240-01|Z^303-02", "ZU240-01|Zc338-02",
    "ZY268-01|Z[282-01", "ZY268-01|Z]296-01", "ZY268-01|Za324-01", "ZY268-01|Zd345-01", "Z[282-01|Z]296-01",
    "Z[282-01|Za324-01", "Z[282-02|Z]296-01", "Z[282-02|Za324-01", "Z]296-01|Za324-01", "Z]296-01|Zd345-01",
    "Z]296-01|Zd345-02", "Za324-01|Zd345-01", "Za324-01|Zd345-02", "ZB107-01|ZD121-01", "ZB107-01|ZJ163-01",
    "ZB107-01|ZK170-01", "ZB107-01|ZS226-01", "ZB107-01|ZZ275-01", "ZB107-01|Z\\289-01", "ZB107-01|Z`317-01",
    "ZB107-02|ZK170-02", "ZB107-02|ZZ275-02", "ZB107-02|Z`317-02", "ZF135-01|ZG142-01", "ZF135-01|ZX261-01",
    "ZG142-01|ZX261-01", "ZH149-01|ZL177-01", "ZH149-01|ZN191-01", "ZH149-01|ZO198-01", "ZH149-01|Z_310-01",
    "ZH149-01|Zc338-01", "ZC114-01|Z[282-01", "ZC114-01|Zd345-01", "ZD121-01|ZJ163-01", "ZD121-01|ZK170-01",
    "ZD121-01|ZS226-01", "ZD121-01|ZZ275-01", "ZD121-01|Z\\289-01", "ZD121-01|Z`317-01", "ZT233-01|Zb331-01",
    "ZF135-02|ZX261-02", "ZH149-01|Z^303-01", "ZH149-02|ZL177-02", "ZH149-02|ZN191-02", "ZH149-02|ZO198-02",
    "ZH149-02|Z^303-02", "ZH149-02|Zc338-02", "ZJ163-01|ZK170-01", "ZJ163-01|ZS226-01", "ZJ163-01|ZZ275-01",
    "ZJ163-01|Z\\289-01", "ZJ163-01|Z`317-01", "ZK170-01|ZS226-01", "ZK170-01|ZZ275-01", "ZK170-01|Z\\289-01",
    "ZK170-01|Z`317-01", "ZL177-01|ZN191-01", "ZL177-01|ZO198-01", "ZL177-01|Z^303-01", "ZL177-01|Z_310-01",
    "ZL177-01|Zc338-01", "ZL177-02|ZO198-02", "ZL177-02|Z^303-02", "ZN191-01|ZO198-01", "ZN191-01|Z^303-01",
    "ZN191-01|Z_310-01", "ZN191-01|Zc338-01", "ZN191-02|ZO198-02", "ZN191-02|Z^303-02", "ZO198-01|Z^303-01",
    "ZO198-01|Z_310-01", "ZO198-01|Zc338-01", "ZO198-02|Z^303-02", "ZO198-02|Zc338-02", "Z^303-02|Zc338-02",
    "ZC114-02|Zd345-02", "ZK170-02|ZZ275-02", "ZK170-02|Z`317-02", "ZL177-02|ZN191-02", "ZL177-02|Zc338-02",
    "ZN191-02|Zc338-02", "ZR219-02|ZW254-02", "ZZ275-02|Z`317-02", "Z_310-01|Zc338-01", "ZP205-01|ZW254-01",
    "ZR219-01|ZV247-01", "ZR219-01|ZW254-01", "ZC114-02|Z[282-02", "ZS226-01|ZZ275-01", "ZS226-01|Z\\289-01",
    "ZS226-01|Z`317-01", "ZV247-01|ZW254-01", "ZZ275-01|Z\\289-01", "ZZ275-01|Z`317-01", "Z^303-01|Zc338-01",
    "Z[282-01|Zd345-01", "Z\\289-01|Z`317-01", "Z^303-01|Z_310-01", "ZP205-01|ZR219-01", "ZP205-01|ZV247-01",
    "Z[282-02|Zd345-02"
]


def test_h1_malla_con_electivos_y_64_pares_como_v8():
    cat, cfg = _malla_con_electivos()
    r = choques_de_malla_todos(cat, cfg)
    assert len(r) >= 64
    assert any(math.isnan(numero_js(x["semestre"])) for x in r)
    assert [x["a"] + "|" + x["b"] for x in r] == _ESPERADO_H1


def test_h1_malla_con_semestres_numericos_y_64_pares_en_vivo(legacy_diagnosticos):
    """Sin «Electivo» el comparador es un orden: cualquier V8 da lo mismo y se compara en vivo."""
    cat, cfg = _malla_con_electivos()
    cfg["semestresAsignaturas"] = {a: ("3" if s == "Electivo" else s) for a, s in cfg["semestresAsignaturas"].items()}
    r = choques_de_malla_todos(cat, cfg)
    js = legacy_diagnosticos("choquesDeMallaTodos()", catalogo=cat, cfg=cfg, vista={"carreras": {}})
    assert len(r) >= 64
    assert json_js(r) == json_js(js)


def _comparar_malla(a: dict, b: dict) -> float:
    r = int(b["z"]) - int(a["z"])
    if r:
        return r
    d = numero_js(a["s"]) - numero_js(b["s"])
    return d if verdadero(d) else (-1 if orden_utf16_js(a["a"]) < orden_utf16_js(b["a"]) else 1)


def _lista_timsort() -> list[dict]:
    """300 elementos con la primera mitad ya ordenada por ``a`` (corridas largas: galope)."""
    sems = ["1", "2", "3", "Electivo", "Infinity"]
    lista = [{"i": i, "a": f"P{(i * 37) % 61:03d}", "s": sems[(i * 3) % 5] if i % 11 else "Electivo", "z": i % 9 == 0}
             for i in range(300)]
    return sorted(lista[:150], key=lambda x: x["a"]) + lista[150:]


# Node 26.13.0 (V8 14.6): la lista de arriba con el comparador de choquesDeMallaTodos, como índices.
_ESPERADO_TIMSORT = [
    0, 216, 99, 198, 81, 297, 180, 45, 261, 27, 144, 126, 225, 90, 270, 72, 54, 36, 135, 162, 207, 252, 117, 279, 9,
    189, 234, 63, 243, 108, 288, 171, 153, 18, 61, 5, 122, 33, 155, 15, 30, 35, 127, 137, 147, 2, 94, 66, 160, 10, 7,
    119, 38, 221, 71, 132, 165, 226, 170, 20, 25, 277, 142, 104, 43, 76, 231, 264, 175, 109, 114, 124, 48, 53, 236,
    86, 58, 241, 91, 185, 246, 96, 190, 251, 40, 195, 256, 200, 50, 205, 266, 210, 271, 60, 215, 276, 65, 281, 253,
    230, 235, 240, 245, 250, 255, 260, 265, 152, 157, 167, 172, 177, 182, 220, 70, 75, 192, 197, 202, 212, 217, 222,
    227, 275, 280, 285, 290, 295, 282, 287, 292, 12, 17, 32, 42, 232, 237, 247, 257, 262, 267, 272, 244, 249, 254,
    259, 269, 274, 129, 134, 68, 101, 284, 139, 73, 106, 289, 78, 111, 294, 22, 83, 55, 116, 299, 88, 149, 183, 188,
    121, 154, 37, 4, 187, 159, 164, 14, 169, 174, 179, 184, 194, 199, 204, 229, 239, 193, 203, 208, 213, 218, 223,
    228, 233, 238, 93, 248, 98, 131, 286, 136, 80, 85, 95, 100, 47, 258, 291, 57, 19, 141, 105, 52, 62, 67, 82, 24,
    29, 263, 113, 296, 146, 39, 118, 151, 1, 34, 268, 273, 123, 156, 278, 6, 128, 161, 283, 11, 133, 44, 166, 16, 77,
    49, 138, 110, 21, 143, 115, 293, 176, 26, 120, 125, 130, 140, 145, 150, 87, 92, 102, 107, 112, 59, 298, 148, 209,
    181, 242, 31, 97, 214, 64, 186, 219, 69, 79, 84, 89, 103, 3, 8, 191, 41, 224, 74, 158, 163, 13, 196, 46, 168, 201,
    51, 173, 23, 206, 56, 178, 28, 211
]


def test_h1_timsort_con_comparador_no_consistente_como_v8():
    assert [x["i"] for x in ordenar_v8_completo(_lista_timsort(), _comparar_malla)] == _ESPERADO_TIMSORT


def test_h1_timsort_con_un_orden_es_ordenar_v8():
    lista = _lista_timsort()

    def orden(x: dict, y: dict) -> float:
        return (x["i"] * 7919) % 211 - (y["i"] * 7919) % 211 or (-1 if x["a"] < y["a"] else 1)

    for n in (0, 1, 7, 8, 63, 64, 65, 150):
        assert ordenar_v8_completo(lista[:n], orden) == ordenar_v8(lista[:n], orden, total=True)


# --- H2: total de combinaciones pasado 2^53 ---


@pytest.mark.parametrize("n_asig,n_par", [(18, 9), (22, 7), (25, 5)])
def test_h2_total_pasado_2_53_como_js(n_asig, n_par, legacy_js):
    cp = {f"Z{a:03d}": [f"Z{a:03d}-{p:02d}" for p in range(n_par)] for a in range(n_asig)}
    bpp = {p: [i % 35] for i, p in enumerate(x for v in cp.values() for x in v)}
    cat = {"cursoParalelos": cp, "bloquesPorParalelo": bpp}
    op = {"limiteNodos": 30}
    py = combinaciones(cat, list(cp), op)
    js = legacy_js(f"m.pfCombinaciones_({a_js(cat)}, {a_js(list(cp))}, {a_js(op)})")
    assert float(py["total"]) == float(js["total"])
    # el resto, igual (el total como flotante: ver test_metricas_fo › _canon)
    py["total"] = js["total"] = 0
    assert json_js(py) == json_js(js)


# --- H3: salas marcadas con columnas enteras ---


def test_h3_salas_marcadas_con_columnas_enteras():
    h, pred, extra = grilla_diagnosticos(2)
    e = escenario_diag_py(h, pred, extra)
    cat, rec, cfg = e["cat"], e["rec"], e["cfg"]
    si = info_salas(h, cat)
    cols = sorted(si)[:2]
    texto = {"salas": {str(c): True for c in cols}, "campos": {"SALA": True}}
    entero = {"salas": {c: True for c in cols}, "campos": {"SALA": True}}
    con_texto = [tabla_horarios(h, cat, rec, cfg, si, texto), clases_visibles(h, cat, rec, texto),
                 semana_como_tabla(h, cat, rec, si, texto)]
    assert any(g["filas"] for g in con_texto[0])
    assert json_js([tabla_horarios(h, cat, rec, cfg, si, entero), clases_visibles(h, cat, rec, entero),
                    semana_como_tabla(h, cat, rec, si, entero)]) == json_js(con_texto)


# --- Mutaciones de la revisión que sobrevivían (H4: huecos de las pruebas) ---


@pytest.mark.parametrize("comunes", [19, 20, 21])
def test_h4_combinaciones_tope_20(comunes, legacy_js):
    """Dos asignaturas de un paralelo que coinciden en ``comunes`` bloques: el mínimo se
    encuentra hasta el tope 20; con 21, ``minChoques`` es ``null``."""
    cat = {"cursoParalelos": {"ZA100": ["ZA100-01"], "ZB200": ["ZB200-01"], "ZC300": ["ZC300-01", "ZC300-02"]},
           "bloquesPorParalelo": {"ZA100-01": list(range(comunes)), "ZB200-01": list(range(comunes)),
                                  "ZC300-01": [34], "ZC300-02": [33]}}
    asigs = ["ZA100", "ZB200", "ZC300"]
    js = legacy_js(f"m.pfCombinaciones_({a_js(cat)}, {a_js(asigs)})")
    py = combinaciones(cat, asigs)
    assert json_js(py) == json_js(js)
    assert py["minChoques"] == (comunes if comunes <= 20 else None)


def test_h4_malla_sin_semestre_no_choca(legacy_diagnosticos):
    """Dos asignaturas sin semestre (``""`` en los dos) y con una carrera en común no chocan."""
    cat = {"entradas": [{"paralelo": "ZA100-01", "bloque": 0}, {"paralelo": "ZB200-01", "bloque": 0},
                        {"paralelo": "ZC300-01", "bloque": 0}, {"paralelo": "ZD400-01", "bloque": 0}],
           "cursoParalelos": {"ZA100": ["ZA100-01"], "ZB200": ["ZB200-01"], "ZC300": ["ZC300-01"],
                              "ZD400": ["ZD400-01"]}}
    cfg = {"semestresAsignaturas": {"ZC300": "2", "ZD400": "2", "ZB200": ""},
           "carrerasAsignaturas": {a: ["ICI"] for a in cat["cursoParalelos"]}}
    js = legacy_diagnosticos("choquesDeMallaTodos()", catalogo=cat, cfg=cfg, vista={"carreras": {}})
    py = choques_de_malla_todos(cat, cfg)
    assert json_js(py) == json_js(js)
    assert [(x["a"], x["b"]) for x in py] == [("ZC300-01", "ZD400-01")]


def test_h4_tipo_fuera_con_oii_en_medio(legacy_diagnosticos):
    """«Optativos» solo si el texto **empieza** por OII; con OII en medio es un paralelo que no
    está en CursosYProfes."""
    grupos = [{"texto": t, "motivo": "paralelo", "curso": t.split("-")[0], "celdas": []}
              for t in ["OII1234-1", "ZOII123-1", "oii1234-1", "XX-OII-1"]]
    cfg = {"tiposAsignaturas": {}, "hojaAsignaturasUsada": "Asignaturas"}
    js = legacy_diagnosticos(f"{a_js(grupos)}.map(tipoFuera)", cfg=cfg)
    assert [tipo_fuera(g, cfg) for g in grupos] == js
    assert js[1] == "Paralelos que no están en CursosYProfes"


def test_h4_marcas_a3_con_cap_en_medio_del_nombre(legacy_diagnosticos):
    """Al quitar una marca A3, la fila 1 «tiene nombre» si algún texto no **empieza** por
    «cap»: «Escapes» cuenta como nombre (``formula``); «capac: 30» y «Capilla» no (se
    restaura el tipo de la sala)."""
    fila1 = ["", "", "", "Escapes", "capac: 30", "", "", "", "Capilla", "", "", "", ""]
    orig = [fila1, [""] * 13, ["Lu", "", "1 - 2", "ZA100-1", "CATEDRA", "ANA", "A3*", 10, "ZB200-1", "CATEDRA",
                                "BETO", "*", 5]]
    ahora = [list(f) for f in orig]
    ahora[2][6] = "Escapes"
    ahora[2][11] = "Capilla"
    cat = {"columnasDeSala": [3, 8]}
    si = {3: {"tipo": "Escapes"}, 8: {"tipo": "Capilla"}}
    js = legacy_diagnosticos("marcasA3Cambiadas()", grillaOriginal=orig, grilla=ahora, catalogo=cat,
                             salasInfo={str(k): v for k, v in si.items()})
    py = marcas_a3_cambiadas(orig, ahora, cat, si)
    assert py == js
    assert [x["restaurar"] for x in py] == ["formula", "Capilla"]


@pytest.mark.parametrize("texto", ["SALA RESERVADA", "PRE-RESERVA", "Reservado ICI", "reserva", "PEDIDA RESERVADO"])
def test_h4_v21_solo_lo_que_empieza_por_reserv(texto, legacy_diagnosticos):
    """``es_bloqueo``: «RESERV» al principio; si no, el texto sigue en su grupo antiguo (que
    en el modo antiguo es igual a JS)."""
    g = {"texto": texto, "motivo": "asignatura", "curso": "", "celdas": []}
    cfg = {"hojaAsignaturasUsada": "Asignaturas"}
    assert tipo_fuera(g, cfg) == legacy_diagnosticos(f"tipoFuera({a_js(g)})", cfg=cfg)
    empieza = texto.upper().startswith("RESERV")
    assert es_bloqueo(texto) is empieza
    assert tipo_fuera(g, cfg, "v21") == (BLOQUEOS_DE_SALA if empieza else tipo_fuera(g, cfg))
