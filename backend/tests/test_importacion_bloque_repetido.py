"""Un bloque en dos filas queda en una (ARQUITECTURA A14, decisión del equipo; Sesión 13c)."""

from __future__ import annotations

from apoyo_escenario import cliente, importar
from apoyo_importacion import grilla_minima, planilla_minima
from app.importacion import importar_xlsx

CLASE = ["AAA1001-1", "CATEDRA", "ANA", "", 20]
OTRA = ["BBB2002-1", "CATEDRA", "BETO", "", 10]


def _dos_filas(primera, segunda, salas=2):
    """Lu 1-2 en la fila 3 y otra vez en la 38; ``{sala: [valores]}`` de cada una."""
    g = grilla_minima({(3, k): v for k, v in primera.items()}, salas)
    g.append(["Lu 1 - 2", "", "1 - 2"] + [""] * (5 * salas))
    for k, v in segunda.items():
        g[37][3 + 5 * k:3 + 5 * k + len(v)] = v
    return g


def _leer(g):
    r = importar_xlsx(planilla_minima(HorariosYSalas=g))
    return r.datos, [a for a in r.informe.avisos if a.codigo in ("sala_doble", "bloque_repetido")]


def test_las_clases_de_la_segunda_fila_pasan_a_la_primera() -> None:
    d, avisos = _leer(_dos_filas({0: CLASE}, {1: OTRA}))
    g = d.horarios
    assert g[2][3] == "AAA1001-1" and g[2][8:10] == ["BBB2002-1", "CATEDRA"] and not any(g[37])
    (b,) = [x for x in d.clases if x["paralelo"] == "BBB2002-01"]
    assert (b["fila"], b["celda"]) == (3, "I38")  # la fila de la grilla y la celda del archivo
    assert [a.celda for a in avisos] == ["C38"]


def test_gana_la_primera_aunque_sea_una_reserva() -> None:
    """Criterio 8, y sus variantes."""
    for primera, segunda in ((["RESERVADO DECANATO"], CLASE), (CLASE, ["RESERVADO DECANATO"]),
                             (["RESERVADO UNO"], ["RESERVADO DOS"]), (["CLAVE PROTEGIDA"], CLASE), (CLASE, OTRA)):
        d, avisos = _leer(_dos_filas({0: primera}, {0: segunda}))
        assert d.horarios[2][3] == primera[0] and not any(d.horarios[37])
        doble = [a for a in avisos if a.codigo == "sala_doble"]
        assert [(a.celda, a.texto) for a in doble] == [("D38", segunda[0])]


def test_la_disponibilidad_se_junta_sin_repetir() -> None:
    g = _dos_filas({0: CLASE}, {1: OTRA})
    for fila, valores in ((0, [""] * 3), (1, ["Disponibilidad", "sigla", "profesor"]), (2, ["A", "A", "ANA"]),
                          (37, ["A, B", "B", "BETO"])):
        g[fila] += valores
    for f in g:
        f += [""] * (16 - len(f))
    d, _ = _leer(g)
    assert d.horarios[2][13] == "A, B" and d.horarios[37][13:16] == ["", "B", "BETO"]


def test_las_salas_de_las_dos_filas_salen_ocupadas(tmp_path) -> None:
    """Criterio 7."""
    c = cliente(tmp_path)
    u = "/escenarios/" + importar(c, planilla_minima(HorariosYSalas=_dos_filas({0: CLASE}, {1: OTRA}, 3))).json()["escenarioId"]
    assert [s["nombre"] for s in c.get(f"{u}/salas-libres?bloque=0").json()["salas"]] == ["S3"]


def test_una_fila_repetida_mas_corta_que_su_sala_no_corre_las_demas() -> None:
    """Revisión de la 13c, H1: el lector recorta las celdas vacías del final de cada fila."""
    for corta in (["RESERVADO"], ["BBB2002-1", "CATEDRA"], ["BBB2002-1", "CATEDRA", "BETO"]):
        g = _dos_filas({1: OTRA, 2: CLASE}, {0: corta}, 3)
        g[1] += ["Disponibilidad", "sigla", "profesor"]
        g[2] += [""] * (18 - len(g[2])) + ["A", "A", "ANA"]
        d, _ = _leer(g)
        fila = [x or "" for x in d.horarios[2]]
        assert fila[3:8] == corta + [""] * (5 - len(corta))
        assert (fila[8:13], fila[13:18], fila[18:]) == (OTRA, CLASE, ["A", "A", "ANA"])
        assert all(d.horarios[x["fila"] - 1][x["columna"] - 1] == x["texto"] for x in d.clases)
