"""Pruebas de la revisión de la Sesión 10: casos que dejaban vivas mutaciones (M14, M19, M22) y
una rareza del original (H2).

Cada una compara con ``PF_Todo.gs`` en Node; las de mutaciones fallaban con su mutación
(specs/movimientos/SPEC.md › Revisión). Datos inventados.
"""

from __future__ import annotations

from apoyo import a_js, json_js
from apoyo_movimientos import escenario_b, escenario_js, escenario_py
from motor.constantes import TOTAL_BLOQUES, etiqueta_bloque
from motor.metricas import estado_desde_fotografia
from motor.movimientos import (aplicar_movimiento, cambios_desde_foto, conflictos_del_bloque, conflictos_del_paralelo, contexto,
                               mejor_destino, sugerencia_mejora, sugerencias)


def test_mejor_destino_si_todos_los_destinos_tienen_conflictos(legacy_js):
    """M14: con todos los bloques protegidos, el primer destino mejora pero tiene un conflicto,
    así que ``mejor_destino`` no lo propone (``s[0].conflictos.length`` → ``continue``)."""
    h, p, extra = escenario_b()
    extra = dict(extra, usarBusquedaLocal=True, bloquesProtegidos=[etiqueta_bloque(b) for b in range(TOTAL_BLOQUES)])
    py = escenario_py(h, p, extra)
    primero = sugerencias(py["est"], py["ctx"], "CCC3003-01", 1, 1)[0]
    assert primero["conflictos"] and sugerencia_mejora(primero)  # la prueba distingue la rama
    js = legacy_js(f"(function () {{ {escenario_js(h, p, extra)} "
                   "return [m.pfMejorDestino_(est, ctx, 'CCC3003-01'), "
                   "m.pfMejorDestino_(est, ctx, 'CCC3003-01', { reubicar: true })]; })()")
    assert js == [None, None]
    assert [mejor_destino(py["est"], py["ctx"], "CCC3003-01"),
            mejor_destino(py["est"], py["ctx"], "CCC3003-01", {"reubicar": True})] == js


def test_conflictos_del_paralelo_limite_por_defecto_8(legacy_js):
    """M19: sin límite (o 0) se cortan 8 filas, en el paralelo y en el bloque; aquí hay 10 pares."""
    otros = [f"X{i}-01" for i in range(10)]
    bpp = {"A-01": [1], **{o: [1] for o in otros}}
    foto = [["A-01", *otros], ["A-01", otros[0]]]
    ctx = contexto({"bloquesPorParalelo": bpp}, foto, None, None)
    py = [conflictos_del_paralelo(ctx, "A-01"), conflictos_del_paralelo(ctx, "A-01", 0),
          conflictos_del_bloque(ctx, "A-01", 1), conflictos_del_bloque(ctx, "A-01", 1, 0)]
    assert [len(x["filas"]) for x in py] == [8, 8, 8, 8] and py[0]["total"] == py[2]["total"] == 11
    js = legacy_js(f"(function () {{ var ctx = m.pfContexto_({{ bloquesPorParalelo: {a_js(bpp)} }}, {a_js(foto)}, null, null);"
                   " return [m.pfConflictosDelParalelo_(ctx, 'A-01'), m.pfConflictosDelParalelo_(ctx, 'A-01', 0),"
                   " m.pfConflictosDelBloque_(ctx, 'A-01', 1), m.pfConflictosDelBloque_(ctx, 'A-01', 1, 0)]; })()")
    assert json_js(py) == json_js(js)


def test_cambios_desde_foto_ordena_por_utf16(legacy_js):
    """M22: «😀» (sustitutos 0xD83D…) va antes que «\\uFFFF» en UTF-16, al revés que por punto de código."""
    foto = {"\uffff-01": [1], "😀-01": [2], "A-01": [3]}
    ahora = {"\uffff-01": [4], "😀-01": [5], "A-01": [6]}
    py = cambios_desde_foto(foto, ahora)
    assert [c["paralelo"] for c in py] == ["A-01", "😀-01", "\uffff-01"]
    assert json_js(py) == json_js(legacy_js(f"m.pfCambiosDesdeFoto_({a_js(foto)}, {a_js(ahora)})"))


def test_bloque_repetido_en_el_paralelo_rompe_el_invariante_como_el_original(legacy_js):
    """[OBS] Con un bloque repetido en la lista del paralelo (``[3, 3]``), el original resta
    una sola clase en el incremental y ``pfBloquesConMovimiento_`` quita las dos: el estado
    incremental no es el del recálculo. El motor lo reproduce. Inalcanzable desde el
    catálogo (``pfConstruirCatalogo_`` arma los bloques con un conjunto)."""
    bpp = {"C-01": [3, 3], "A-01": [3, 8]}
    foto = [["C-01", "A-01"], ["A-01"]]
    ctx = contexto({"bloquesPorParalelo": bpp}, foto, None, None)
    est = estado_desde_fotografia(foto, bpp, 4)
    mov = aplicar_movimiento(est, ctx, "C-01", 3, 5)
    recalculo = estado_desde_fotografia(foto, mov["bloquesPorParalelo"], 4)
    js = legacy_js(f"(function () {{ var bpp = {a_js(bpp)}, foto = {a_js(foto)};"
                   " var ctx = m.pfContexto_({ bloquesPorParalelo: bpp }, foto, null, null);"
                   " var est = m.pfEstadoDesdeFotografia_(foto, bpp, 4);"
                   " var r = m.pfAplicarMovimiento_(est, ctx, 'C-01', 3, 5);"
                   " return [r, m.pfEstadoDesdeFotografia_(foto, r.bloquesPorParalelo, 4)]; })()")
    assert json_js([mov, recalculo]) == json_js(js)
    assert mov["estado"]["totChoques"] != recalculo["totChoques"]
