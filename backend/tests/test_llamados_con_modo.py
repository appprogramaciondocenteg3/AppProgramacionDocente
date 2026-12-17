"""Sesión RC1b (specs/modo-corregido-motor): ningún llamado a las cuatro funciones de la
normalización queda sin modo fuera de ``catalogo/normalizacion.py``, y ningún llamado a las
funciones del motor con el parámetro ``normalizacion=`` lo omite.

Si un llamado nuevo usa el modo por defecto, mezclaría el modo antiguo con un catálogo armado
en ``"v09"`` (``MAT1002-0X`` contra ``MAT1002-01``). Lo correcto es leer el modo del catálogo
(``normalizacion_de``) o de la configuración (``normalizacion_de_config``) y usar sus métodos,
o pasar ``modo`` (o ``normalizacion=``) de forma explícita.

Revisión de la Sesión RC1b, H2: el detector también resuelve los alias de import
(``import curso_desde_paralelo as cdp``), marca ``getattr(m, "es_externo")`` y revisa las
funciones con ``normalizacion=``.
"""

import ast
from pathlib import Path

import pytest

MOTOR = Path(__file__).resolve().parents[1] / "motor"
EXCEPTUADO = MOTOR / "catalogo" / "normalizacion.py"
# Las cuatro funciones de normalizacion.py → posición (0-based) del argumento ``modo``.
POSICION_MODO = {"normalizar_paralelo": 1, "curso_desde_paralelo": 1, "es_externo": 1, "normalizar_curso": 3}
# Funciones del motor con el parámetro ``normalizacion=`` (solo por palabra clave; por defecto el
# modo antiguo). ``test_la_lista_con_normalizacion_esta_al_dia`` exige que la lista esté completa.
CON_NORMALIZACION = frozenset({"choques_por_par", "choques_principales", "codigo_tabla", "columna_replica", "estimaciones_por_fila",
                               "paralelos_con_taller", "texto_paralelo", "validar_origen"})
VIGILADAS = frozenset(POSICION_MODO) | CON_NORMALIZACION
# Mismo nombre, otra función: (archivo relativo a motor/, nombre) → por qué no lleva el modo.
OTRA_FUNCION = {
    ("cambios/grilla.py", "texto_paralelo"): "recibe el dict p y escribe su paralelo tal como llegó; no normaliza",
}


def _nombre(nodo: ast.expr) -> str | None:
    if isinstance(nodo, ast.Name):
        return nodo.id
    if isinstance(nodo, ast.Attribute):
        return nodo.attr
    return None


def _alias(arbol: ast.AST) -> dict[str, str]:
    """``from m import f as g`` → ``{"g": "f"}``, para las funciones vigiladas."""
    return {a.asname: a.name for nodo in ast.walk(arbol) if isinstance(nodo, ast.ImportFrom)
            for a in nodo.names if a.asname and a.name in VIGILADAS}


def _locales(arbol: ast.AST) -> set[str]:
    """Nombres que el archivo usa como parámetro o variable y no importa: ``texto_paralelo``
    es un parámetro de texto en ``cambios/pendientes.py`` y ``cambios/simulacion.py``."""
    importados = {a.asname or a.name for nodo in ast.walk(arbol) if isinstance(nodo, ast.ImportFrom)
                  for a in nodo.names}
    ligados = {nodo.arg for nodo in ast.walk(arbol) if isinstance(nodo, ast.arg)}
    ligados |= {nodo.id for nodo in ast.walk(arbol) if isinstance(nodo, ast.Name) and isinstance(nodo.ctx, ast.Store)}
    return ligados - importados


def _tiene_modo(nodo: ast.Call, nombre: str) -> bool:
    if any(k.arg is None for k in nodo.keywords):  # **kwargs: se revisa a mano
        return True
    if nombre in POSICION_MODO:
        return len(nodo.args) > POSICION_MODO[nombre] or any(k.arg == "modo" for k in nodo.keywords)
    return any(k.arg == "normalizacion" for k in nodo.keywords)


def llamados_sin_modo(codigo: str, archivo: str | None = None) -> list[str]:
    """Llamados a las funciones vigiladas sin ``modo`` (o sin ``normalizacion=``), usos de ellas
    como valor (``map(f, …)``) y lecturas con ``getattr``. ``archivo`` (relativo a ``motor/``)
    aplica las excepciones de ``OTRA_FUNCION``."""
    arbol = ast.parse(codigo)
    alias = _alias(arbol)
    excluidas = {n for (a, n) in OTRA_FUNCION if a == archivo}
    locales = _locales(arbol)

    def vigilada(nodo: ast.expr) -> str | None:
        n = _nombre(nodo)
        if isinstance(nodo, ast.Name):
            if n in locales:
                return None  # un parámetro o una variable con ese nombre, no la función
            n = alias.get(n, n)
        return n if n in VIGILADAS and n not in excluidas else None

    problemas = []
    llamadas = set()
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        if (isinstance(nodo.func, ast.Name) and nodo.func.id == "getattr" and len(nodo.args) > 1
                and isinstance(nodo.args[1], ast.Constant) and nodo.args[1].value in VIGILADAS):
            problemas.append(f"l. {nodo.lineno}: {nodo.args[1].value} obtenida con getattr")
        nombre = vigilada(nodo.func)
        if nombre:
            llamadas.add(id(nodo.func))
            if not _tiene_modo(nodo, nombre):
                falta = "modo" if nombre in POSICION_MODO else "normalizacion="
                problemas.append(f"l. {nodo.lineno}: {nombre} sin {falta}")
    for nodo in ast.walk(arbol):
        es_uso = isinstance(nodo, (ast.Name, ast.Attribute)) and isinstance(nodo.ctx, ast.Load)
        nombre = vigilada(nodo) if es_uso else None
        if nombre and id(nodo) not in llamadas:
            problemas.append(f"l. {nodo.lineno}: {nombre} usada como valor")
    return problemas


@pytest.mark.parametrize("archivo", sorted(p for p in MOTOR.rglob("*.py") if p != EXCEPTUADO),
                         ids=lambda p: p.relative_to(MOTOR).as_posix())
def test_ningun_llamado_sin_modo(archivo):
    assert llamados_sin_modo(archivo.read_text(encoding="utf-8"), archivo.relative_to(MOTOR).as_posix()) == []


def test_el_detector_encuentra_los_llamados_sin_modo():
    malo = """
from motor.catalogo import curso_desde_paralelo, normalizar_curso
import motor.catalogo as cat
a = curso_desde_paralelo(p)
b = cat.es_externo(p)
c = normalizar_curso(m, asig, False)
d = list(map(cat.normalizar_paralelo, celdas))
"""
    assert llamados_sin_modo(malo) == [
        "l. 4: curso_desde_paralelo sin modo", "l. 5: es_externo sin modo", "l. 6: normalizar_curso sin modo",
        "l. 7: normalizar_paralelo usada como valor",
    ]


def test_el_detector_acepta_el_modo_explicito():
    bueno = """
a = curso_desde_paralelo(p, "v09")
b = es_externo(p, modo=norm.modo, servicio=s)
c = normalizar_curso(m, asig, False, norm.modo)
d = normalizar_paralelo(celda, norm.modo, norm.siglas_con_guion)
e = texto_paralelo(p, normalizacion=norm)
f = validar_origen(g, p, **opciones)
"""
    assert llamados_sin_modo(bueno) == []


def test_el_detector_resuelve_alias_y_getattr():
    malo = """
from motor.catalogo import curso_desde_paralelo as cdp
from motor.diagnosticos import texto_paralelo as tp
import motor.catalogo as cat
a = cdp(p)
b = sorted(ps, key=cdp)
c = getattr(cat, "es_externo")(p)
d = tp(p)
"""
    assert sorted(llamados_sin_modo(malo)) == [
        "l. 5: curso_desde_paralelo sin modo", "l. 6: curso_desde_paralelo usada como valor",
        "l. 7: es_externo obtenida con getattr", "l. 8: texto_paralelo sin normalizacion=",
    ]


def test_el_detector_no_confunde_un_parametro_con_la_funcion():
    # cambios/pendientes.py: ``texto_paralelo`` es un parámetro de texto, no la función.
    assert llamados_sin_modo("def agregar(texto_paralelo):\n    return texto_paralelo + '!'") == []
    # Pero si se importa, cuenta aunque además haya una variable con ese nombre.
    assert llamados_sin_modo("from m import texto_paralelo\ntexto_paralelo = 1\nx = texto_paralelo(p)") == [
        "l. 3: texto_paralelo sin normalizacion="]


def test_el_detector_revisa_las_funciones_con_normalizacion():
    malo = """
a = texto_paralelo(p)
b = codigo_tabla(p, normalizacion=norm)
c = columna_replica(g, rep, f, c, p)
d = choques_principales(foto, bpp, 10)
"""
    assert llamados_sin_modo(malo) == [
        "l. 2: texto_paralelo sin normalizacion=", "l. 4: columna_replica sin normalizacion=",
        "l. 5: choques_principales sin normalizacion=",
    ]
    # En cambios/grilla.py, texto_paralelo es otra función (OTRA_FUNCION).
    assert llamados_sin_modo("x = texto_paralelo(p)", "cambios/grilla.py") == []


def test_la_lista_con_normalizacion_esta_al_dia():
    # Toda función del motor con ``normalizacion`` por palabra clave está en CON_NORMALIZACION.
    con_parametro = {nodo.name for p in MOTOR.rglob("*.py") for nodo in ast.walk(ast.parse(p.read_text("utf-8")))
                     if isinstance(nodo, ast.FunctionDef) and any(a.arg == "normalizacion" for a in nodo.args.kwonlyargs)}
    assert con_parametro == CON_NORMALIZACION


def test_las_excepciones_siguen_vigentes():
    for (archivo, nombre) in OTRA_FUNCION:
        assert f"def {nombre}(p:" in (MOTOR / archivo).read_text(encoding="utf-8")


def test_el_modulo_del_modo_esta_incluido():
    # modo.py llama a las cuatro funciones: si perdiera el modo, la prueba de arriba fallaría.
    assert (MOTOR / "catalogo" / "modo.py") in set(MOTOR.rglob("*.py"))
    codigo = (MOTOR / "catalogo" / "modo.py").read_text(encoding="utf-8")
    assert "curso_desde_paralelo(id_paralelo, self.modo)" in codigo
