"""Paridad de la normalización del catálogo → motor.catalogo. HANDOFF §4.1, §10.

pfTexto_ (l. 139), pfNormalizarParalelo_ (l. 169), pfCursoDesdeParalelo_ (l. 184),
pfEsExterno_ (l. 193), pfNormalizarCurso_ (l. 202).
"""

import json

import pytest

from motor.catalogo import (
    curso_desde_paralelo,
    es_externo,
    normalizar_curso,
    normalizar_paralelo,
    texto,
)


# --- G-03, parte de paralelos y token (la de números está en test_formato.py) ---

def test_g03_paralelos(esperado):
    caso = esperado("G-03")
    entradas = caso["entradas"]["paralelos"]
    resultado = caso["resultado"]["paralelos"]
    assert [r["entrada"] for r in resultado] == entradas
    for r in resultado:
        p = normalizar_paralelo(r["entrada"])
        assert p == r["paralelo"], r["entrada"]
        asignatura = None if p is None else curso_desde_paralelo(p)
        assert asignatura == r["asignatura"], r["entrada"]


def test_g03_token(esperado):
    caso = esperado("G-03")
    asignaturas = caso["entradas"]["setAsignaturas"]
    token = caso["resultado"]["token"]
    assert normalizar_curso(token["entrada"], asignaturas, False) == token["sinCorregir"]  # B-01
    assert normalizar_curso(token["entrada"], asignaturas, True) == token["corregido"]
    # El valor por defecto de corregir es el vigente (false): reproduce B-01.
    assert normalizar_curso(token["entrada"], asignaturas) == token["sinCorregir"]


# --- Asertos de runTestsPF (PF_Todo.gs l. 5701-5708 y 5796-5799), tal cual ---

def test_runtestspf_normalizacion():
    assert normalizar_paralelo("ICI1241-1") == "ICI1241-01"           # paralelo con un dígito
    assert normalizar_paralelo("FIN100-14-6") == "FIN100-14-06"       # sigla con guion propio
    assert curso_desde_paralelo("FIN100-14-06") == "FIN100-14"        # curso desde paralelo
    assert normalizar_paralelo("CLAVE PROTEGIDA") is None             # clave protegida se ignora
    set_a = {"FIN100-14": True, "ICI1241": True}
    assert normalizar_curso("FIN100-14", set_a, False) == "FIN100"    # sigla con guion, sin corregir
    assert normalizar_curso("FIN100-14", set_a, True) == "FIN100-14"  # sigla con guion, corrigiendo


def test_runtestspf_externos():
    assert normalizar_paralelo("MAT1002-XX") == "MAT1002-XX"  # se normaliza sin romperse
    assert curso_desde_paralelo("MAT1002-XX") == "MAT1002"    # y su curso es MAT1002
    assert es_externo("MAT1002-XX") is True                   # XX es externo
    assert es_externo("ICI1241-01") is False                  # un paralelo normal no lo es


# --- Casos límite, comparados en vivo con PF_Todo.gs ---

CASOS_LIMITE = [
    # vacíos, None y longitudes en el borde (≤ 6 se ignora)
    None, "", "   ", "ABC123", "ABCD123", "ABCD1234", "ICI1241", "ICI12410",
    # espacios: los de trim() de JS, y los que Python recorta pero JS no
    " ICI1241-1 ", " ICI1241-1　", "﻿ICI124101", "\x85ICI124101\x85", "\x1cICI1241-1",
    "ICI1241-1\n", "ICI1241- 5", " ICI1241 -5",
    # guiones: varios, sin número, sin sigla, número largo
    "A-B-C-D1", "ICI1241-", "-123456", "--------", "IER010-100", "IER010-1000", "FIN100-14-",
    "MAT1002-X", "MAT1002-XX", "MAT1002-xx", "MAT1002-xX", "MAT1002-XX ", "MAT1002-XXX", "XX-XX-XX",
    # sin guion: termina o no en 2 dígitos ASCII
    "ICI124101", "ICIABCDEF", "ICI1241٠١", "ICI1241१२", "ICI12410A", "ICI12345678901",
    # fuera del plano básico: length y slice de JS cuentan unidades UTF-16
    "ICI😀1241", "ICI1241😀", "😀😀😀", "😀😀😀😀", "ICI1241-😀", "ICI😀-1",
    # protegida y parecidas
    "CLAVE PROTEGIDA", "clave protegida", " CLAVE PROTEGIDA ", "CLAVE  PROTEGIDA",
    # claves del prototipo de Object en JS
    "constructor", "toString", "__proto__", "hasOwnProperty", "valueOf",
    # siglas del catálogo de la prueba
    "FIN100-14", "ICI1241", "ABCDEFGH12",
    # números y booleanos (String() de JS)
    1234567, 12345678, 12345.5, 123456789012, 1e21, -1234567, 0, True, False,
]

ASIGNATURAS = {"FIN100-14": True, "ICI1241": True, "ICI124101": True, "ABCDEFGH12": True}


@pytest.fixture(scope="module")
def resultados_legacy(legacy_js):
    programa = (
        "(function () {"
        f"  var casos = {json.dumps(CASOS_LIMITE)};"
        f"  var setA = {json.dumps(ASIGNATURAS)};"
        "  return casos.map(function (x) {"
        "    var p = m.pfNormalizarParalelo_(x);"
        "    return {"
        "      texto: m.pfTexto_(x),"
        "      paralelo: p,"
        "      asignatura: p === null ? null : m.pfCursoDesdeParalelo_(p),"
        "      curso: (typeof x === 'string' || x === null) ? m.pfCursoDesdeParalelo_(x) : null,"
        "      externo: m.pfEsExterno_(x),"
        "      sinCorregir: m.pfNormalizarCurso_(x, setA, false),"
        "      corregido: m.pfNormalizarCurso_(x, setA, true),"
        "      vacio: m.pfNormalizarCurso_(x, {}, true)"
        "    };"
        "  });"
        "})()"
    )
    return legacy_js(programa)


@pytest.mark.parametrize("i", range(len(CASOS_LIMITE)), ids=[repr(c) for c in CASOS_LIMITE])
def test_casos_limite_como_legacy(resultados_legacy, i):
    x = CASOS_LIMITE[i]
    p = normalizar_paralelo(x)
    obtenido = {
        "texto": texto(x),
        "paralelo": p,
        "asignatura": None if p is None else curso_desde_paralelo(p),
        "curso": curso_desde_paralelo(x) if isinstance(x, str) or x is None else None,
        "externo": es_externo(x),
        "sinCorregir": normalizar_curso(x, ASIGNATURAS, False),
        "corregido": normalizar_curso(x, ASIGNATURAS, True),
        "vacio": normalizar_curso(x, {}, True),
    }
    assert obtenido == resultados_legacy[i]


def test_tipo_no_previsto():
    with pytest.raises(TypeError):
        texto(["ICI1241-01"])
    with pytest.raises(TypeError):
        normalizar_paralelo({"a": 1})


def test_sin_catalogo():
    assert normalizar_curso("FIN100-14", None, True) == "FIN100"
    assert normalizar_curso(None, None) == ""
