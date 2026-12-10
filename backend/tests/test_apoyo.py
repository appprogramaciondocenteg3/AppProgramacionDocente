"""Las herramientas de comparación también se prueban: un comparador que normaliza de más
oculta justo los errores que debería encontrar (segunda revisión de la Sesión 5, H4)."""

from __future__ import annotations

import pytest
from apoyo import json_js


def test_json_js_escribe_las_claves_como_js(legacy_js):
    # JSON.stringify({[true]: 1, [5.0]: 2, [7]: 3}) → {"5":2,"7":3,"true":1}; json_js no
    # reordena (eso lo hace el motor con ordenar_claves), solo escribe las claves.
    assert json_js({5.0: 2, 7: 3, True: 1}) == json_js(legacy_js("{true: 1, 5.0: 2, 7: 3}"))


def test_json_js_rechaza_dos_claves_que_en_js_son_una():
    # {5: …, "5": …} en Python son dos claves; en JS, una. Antes json_js se quedaba con
    # la última sin avisar y la prueba podía pasar con un dict mal formado.
    with pytest.raises(AssertionError, match="misma clave"):
        json_js({5: True, "5": True})
    with pytest.raises(AssertionError, match="misma clave"):
        json_js([{"a": {1.0: 0, "1": 0}}])


def test_json_js_mira_orden_y_tipos():
    assert json_js({"b": 1, "a": 2}) != json_js({"a": 2, "b": 1})
    assert json_js([1, 1.0, True, None, float("nan")]) == "[1, 1, true, null, null]"
    assert json_js({"5": 1}) == json_js({5: 1})  # en JSON no se distinguen; el tipo lo miran las pruebas
