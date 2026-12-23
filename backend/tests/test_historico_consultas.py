"""Los ejemplos de V-25 que responde esta sesión, con las consultas tal como están en el SPEC (sección 2)."""

from __future__ import annotations

import pytest

from apoyo_escenario import cliente, predecir
from apoyo_historico import archivado, consulta, crear, sql
from apoyo_importacion import ALUMNOS_MINIMA, MALLAS_MINIMA, planilla_minima


@pytest.fixture
def historico(tmp_path):
    """``importacion-a`` con 4 réplicas y 1,5 horas por bloque, archivada dos veces en 2027-1."""
    c = cliente(tmp_path)
    url = crear(c)
    assert predecir(c, url, 1, N_SIMULACIONES=4).status_code == 200
    r = c.patch(f"{url}/configuracion", json={"version": 2, "horasPorBloque": 1.5})
    assert r.status_code == 200, r.text
    archivado(c, url, 3)
    archivado(c, url, 3)
    return tmp_path, c, url


def test_3a_prediccion_por_asignatura(historico) -> None:
    carpeta, *_ = historico
    filas = {f[1]: f[3] for f in sql(carpeta, consulta("3a"))}
    assert {k: filas[k] for k in ("AAA1001", "BBB2002", "CCC3003", "DDD4004", "EEE5005")} == {
        "AAA1001": 0.25, "BBB2002": 1.75, "CCC3003": 3, "DDD4004": 0, "EEE5005": 1}


def test_3b_prediccion_por_paralelo(historico) -> None:
    carpeta, *_ = historico
    filas = sql(carpeta, consulta("3b"))
    por_asignatura: dict[str, float] = {}
    for _, asignatura, _, alumnos in filas:
        por_asignatura[asignatura] = por_asignatura.get(asignatura, 0) + alumnos
    predichos = {f[1]: f[3] for f in sql(carpeta, consulta("3a"))}
    assert len(filas) == len({f[2] for f in filas}) and por_asignatura["BBB2002"] == predichos["BBB2002"] == 1.75
    assert por_asignatura["CCC3003"] == 3
    # FIN100-14, IER010 y MAT1002 están en el horario, pero no se predicen: sin fila, no un 0 inventado.
    assert set(por_asignatura) == set(predichos) and por_asignatura["DDD4004"] == 0


def test_3a_suma_a_quienes_la_toman_como_reemplazo(tmp_path) -> None:
    """MAT1002 no se dicta y se homologa con AAA1001: tres alumnos piden AAA1001 y dos, MAT1002."""
    mallas = [*MALLAS_MINIMA, ["MAT1002", 4, "", 1, "", "HOM", "AAA1001", "ICI", 1]]
    alumno = ALUMNOS_MINIMA[1]
    alumnos = [ALUMNOS_MINIMA[0], *([[*alumno[:3], "AAA1001", 0]] * 3), *([[*alumno[:3], "MAT1002", 0]] * 2)]
    c = cliente(tmp_path)
    url = crear(c, planilla_minima(MALLAS=mallas, ALUMNOS=alumnos))
    assert predecir(c, url, 1, N_SIMULACIONES=4).status_code == 200
    archivado(c, url, 2)
    assert sql(tmp_path, "SELECT sin_homologar, homologando FROM prediccion_asignaturas") == [(3, 2)]
    assert [f[3] for f in sql(tmp_path, consulta("3a"))] == [f[3] for f in sql(tmp_path, consulta("3b"))] == [5]


def test_4_asignaturas_y_horas_de_cada_profesor(historico) -> None:
    carpeta, c, url = historico
    filas = sql(carpeta, consulta("4"))
    assert [f for f in filas if f[1] == "ANA PEREZ"] == [
        ("2027-1", "ANA PEREZ", "AAA1001", "Álgebra Inventada", 2, 3.0),
        ("2027-1", "ANA PEREZ", "BBB2002", "Base Inventada", 1, 1.5)]
    total: dict[str, list[float]] = {}
    for _, profesor, _, _, bloques, horas in filas:
        suma = total.setdefault(profesor, [0, 0])
        suma[0] += bloques
        suma[1] += horas
    carga = c.get(f"{url}/profesores/carga").json()
    carga = carga if isinstance(carga, list) else next(v for v in carga.values() if isinstance(v, list))
    assert total == {x["profesor"]: [x["bloques"], x["horas"]] for x in carga if x["bloques"]}


def test_4_sin_horas_por_bloque_las_horas_no_son_cero(tmp_path) -> None:
    c = cliente(tmp_path)
    archivado(c, crear(c))
    assert {f[5] for f in sql(tmp_path, consulta("4"))} == {None}


def test_5a_y_5b_salas_y_bloques_mas_usados(historico) -> None:
    carpeta, *_ = historico
    salas = sql(carpeta, consulta("5a"))
    assert salas[0][2:] == ("IBC 2-C", 10, 8, 32) and len(salas) == 3
    bloques = sql(carpeta, consulta("5b"))
    assert len(bloques) == 32 and sum(f[3] for f in bloques) == sum(f[3] for f in salas)
    assert bloques[0][2:] == ("Lu 1 - 2", 3)


def test_5c_salas_y_bloques_libres(historico) -> None:
    carpeta, c, url = historico
    assert len(sql(carpeta, consulta("5c"))) == 73
    con_protegidos = consulta("5c").replace(" AND b.protegido = 0", "")
    assert con_protegidos != consulta("5c")
    libres = {(f[1], f[2]) for f in sql(carpeta, con_protegidos)}
    de_la_app = set()
    visibles = dict(sql(carpeta, "SELECT columna, nombre_visible FROM salas"))
    for bloque, etiqueta in sql(carpeta, "SELECT bloque, etiqueta FROM bloques"):
        r = c.get(f"{url}/salas-libres", params={"bloque": bloque})
        assert r.status_code == 200, r.text
        de_la_app |= {(etiqueta, visibles[s["columna"]]) for s in r.json()["salas"]}
    assert libres == de_la_app and len(libres) == 76
