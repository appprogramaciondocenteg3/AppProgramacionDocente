"""Las 17 trampas del SPEC (specs/historico-base/SPEC.md, «Criterios de aceptación»): una prueba cada una."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing

import pytest

from apoyo_escenario import PARAMETROS_B, alterar, carpeta_bd, cliente, predecir
from apoyo_historico import (archivado, archivar, cambiar, con_clases, consulta, crear, ruta_base, sql,
                             tablas_de_la_carga, todas_las_celdas)
from apoyo_importacion import ALUMNOS_MINIMA, MALLAS_MINIMA, grilla_minima, planilla_minima
from app.historico.base import Base

ANA_1 = ["AAA1001-1", "CATEDRA", "ANA PEREZ"]


def _con_prediccion(c, contenido: bytes | None = None) -> tuple[str, int]:
    """Un escenario listo para editar: sin fotografía, la app no deja."""
    url = crear(c, contenido)
    assert predecir(c, url, 1).status_code == 200
    return url, 2


def _malla(clave: str, semestre: int, carrera: str = "ICI") -> list[object]:
    return [clave, 4, "", semestre, "", "SI", "", carrera, 0.8]


def test_t1_salas_con_el_mismo_nombre_y_sin_nombre(tmp_path) -> None:
    grilla = grilla_minima({(3, 0): ANA_1}, salas=3)
    grilla[0][3], grilla[0][8], grilla[0][13] = "Piscis  Sur", "Piscis  Sur", ""
    c = cliente(tmp_path)
    archivado(c, crear(c, planilla_minima(HorariosYSalas=grilla)))
    filas = sql(tmp_path, "SELECT columna, nombre, nombre_visible, nombre_busqueda FROM salas ORDER BY columna")
    assert [f[0] for f in filas] == [4, 9, 14]
    assert filas[0][1] == filas[1][1] and filas[2][1]
    assert len({f[2] for f in filas}) == 3
    assert filas[0][3] == filas[1][3] == "PISCIS SUR"


def test_t2_la_columna_cuenta_desde_1_en_todas_las_tablas(tmp_path) -> None:
    c = cliente(tmp_path)
    archivado(c, crear(c))
    for vista in ("salas", "celdas", "clases", "clase_profesores"):
        assert sql(tmp_path, f"SELECT MIN(columna) FROM {vista}") == [(4,)], vista
    assert sql(tmp_path, "SELECT columna, nombre, replica_de FROM salas WHERE replica_de IS NOT NULL") == [(9, "IBC 2-B", 4)]
    assert sql(tmp_path, "SELECT paralelo FROM clases WHERE bloque = 0 AND columna = 14") == [("FIN100-14-01",)]


def test_t3_una_fila_sin_su_sala_se_rechaza(tmp_path) -> None:
    c = cliente(tmp_path)
    archivado(c, crear(c))
    base = Base(carpeta_bd(tmp_path))
    antes = sql(tmp_path, "SELECT COUNT(*) FROM t_celdas")
    with pytest.raises(sqlite3.IntegrityError), base.escribir() as con:
        con.execute("INSERT INTO t_celdas VALUES (1, 30, 4, 'otra')")
        con.execute("INSERT INTO t_celdas VALUES (1, 30, 99, 'otra')")
    assert sql(tmp_path, "SELECT COUNT(*) FROM t_celdas") == antes
    # Lo que otro programa dejó sin su sala también se ve: antes de confirmar se revisa toda la base.
    with closing(sqlite3.connect(ruta_base(tmp_path))) as otra, otra:
        otra.execute("INSERT INTO t_celdas VALUES (1, 30, 99, 'otra')")
    with pytest.raises(sqlite3.IntegrityError, match="t_celdas"), base.escribir() as con:
        con.execute("UPDATE t_cargas SET vigente = 0")
    assert sql(tmp_path, "SELECT vigente FROM t_cargas") == [(1,)]


def test_t4_se_archiva_la_clase_donde_esta_ahora(tmp_path) -> None:
    c = cliente(tmp_path)
    url, version = _con_prediccion(c, con_clases({(3, 0): ANA_1}))
    version = cambiar(c, url, version, tipo="mover", paralelo="AAA1001-01", bloqueDesde=0, destino=8, salaDestino=9)
    archivado(c, url, version)
    assert sql(tmp_path, "SELECT bloque, columna, paralelo FROM clases") == [(8, 9, "AAA1001-01")]
    assert sql(tmp_path, "SELECT bloque, columna, tipo FROM celdas") == [(8, 9, "clase")]


def test_t5_lo_que_ocupa_la_sala_sin_ser_clase(tmp_path) -> None:
    url = crear(cliente(tmp_path))

    def mal_escrito(d):  # la importación lo salta y deja la celda vacía: solo puede venir de un escenario guardado
        fila = next(f for f in d["importacion"]["datos"]["horarios"] if f[0] == "Vi 1 - 2")
        fila[3:6] = ["FIN100-1401", "CATEDRA", ""]

    c = alterar(tmp_path, url, mal_escrito)
    archivado(c, url)
    tipos = {(b, col): t for b, col, t in sql(tmp_path, "SELECT bloque, columna, tipo FROM celdas")}
    assert tipos[9, 14] == "reserva"  # RESERVADO DECANATO, Ma 5 - 6
    assert tipos[28, 4] == "invalida"  # FIN100-1401, Vi 1 - 2
    assert tipos[8, 14] == "fuera_de_listas"  # ZZZ9999-1, Ma 3 - 4
    assert tipos[15, 14] == "otra"  # CLAVE PROTEGIDA, Mi 3 - 4
    clases = set(sql(tmp_path, "SELECT bloque, columna FROM clases"))
    assert clases == {k for k, t in tipos.items() if t == "clase"}
    todo = "\n".join(todas_las_celdas(tmp_path))
    for texto in ("DECANATO", "FIN100-1401", "ZZZ9999", "PROTEGIDA"):
        assert texto not in todo


def test_t6_la_replica_y_la_clase_que_pide_a3_no_se_cuentan_de_mas(tmp_path) -> None:
    c = cliente(tmp_path)
    url, version = _con_prediccion(c)
    archivado(c, url, version)
    assert sql(tmp_path, "SELECT bloque, columna, paralelo FROM clases WHERE replica = 1") == [(0, 9, "AAA1001-01")]
    assert sql(tmp_path, "SELECT COUNT(*) FROM clase_profesores WHERE columna = 9") == [(0,)]
    antes = {f[2]: f[3:5] for f in sql(tmp_path, consulta("5a"))}
    profesores = sql(tmp_path, consulta("4"))
    assert "IBC 2-B" not in antes
    version = cambiar(c, url, version, tipo="a3", paralelo="AAA1001-01", bloque=0, columna=3)  # la API cuenta desde 0
    archivado(c, url, version)
    assert sql(tmp_path, "SELECT bloque, columna FROM clases WHERE pide_a3 = 1") == [(0, 4)]
    ocupados, con_clase = antes["IBC 2-C"]
    assert {f[2]: f[3:5] for f in sql(tmp_path, consulta("5a"))}["IBC 2-C"] == (ocupados, con_clase - 1)
    assert sql(tmp_path, consulta("4")) == profesores


def _con_siglas(clases: dict[tuple[int, int], list[object]], siglas: list[tuple[str, str]]) -> bytes:
    grilla = grilla_minima(clases)
    grilla[0] += ["", "", ""]
    grilla[1] += ["Disponibilidad", "sigla", "profesor"]
    for f in grilla[2:]:
        f += ["", "", ""]
    for k, (sigla, nombre) in enumerate(siglas):
        grilla[2 + k][-2:] = [sigla, nombre]
    return planilla_minima(HorariosYSalas=grilla)


def test_t7_un_profesor_con_dos_siglas_y_escrito_con_y_sin_tilde(tmp_path) -> None:
    c = cliente(tmp_path)
    archivado(c, crear(c, _con_siglas({(3, 0): ["AAA1001-1", "CATEDRA", "ANA PÉREZ"], (4, 0): ANA_1},
                                      [("AP", "ANA PEREZ"), ("AP2", "ANA PÉREZ")])))
    assert sql(tmp_path, "SELECT profesor, nombre FROM profesores") == [("ANA PEREZ", "ANA PÉREZ")]
    assert sql(tmp_path, "SELECT sigla, profesor FROM profesor_siglas ORDER BY sigla") == [
        ("AP", "ANA PEREZ"), ("AP2", "ANA PEREZ")]
    assert [f[4] for f in sql(tmp_path, consulta("4"))] == [2]


def test_t8_dos_nombres_que_solo_difieren_en_la_tilde_en_una_actividad(tmp_path) -> None:
    c = cliente(tmp_path)
    url, version = _con_prediccion(c, con_clases({(3, 0): ANA_1}))
    version = cambiar(c, url, version, tipo="profesor", paralelo="AAA1001-01", actividad="CATEDRA",
                      profesores=["ANA PEREZ", "ANA PÉREZ"])
    archivado(c, url, version)
    assert sql(tmp_path, "SELECT profesor, origen FROM actividad_profesores") == [("ANA PEREZ", "editada")]


def test_t9_la_misma_asignatura_dos_veces_en_una_malla(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c, planilla_minima(MALLAS=[*MALLAS_MINIMA, MALLAS_MINIMA[1]]))
    assert predecir(c, url, 1).status_code == 200
    archivado(c, url, 2)
    assert sql(tmp_path, "SELECT asignatura, malla, alumnos FROM prediccion_mallas") == [("AAA1001", "ICI", 1)]
    assert sql(tmp_path, "SELECT asignatura, sin_homologar FROM prediccion_asignaturas") == [("AAA1001", 1)]


def test_t10_dos_catedras_con_profesores_distintos(tmp_path) -> None:
    c = cliente(tmp_path)
    archivado(c, crear(c, con_clases({(3, 0): ANA_1, (4, 0): ["AAA1001-1", "CATEDRA", "EVA LUNA"]})))
    assert [(f[1], f[4]) for f in sql(tmp_path, consulta("4"))] == [("ANA PEREZ", 1), ("EVA LUNA", 1)]
    assert sql(tmp_path, "SELECT profesor FROM actividad_profesores") == [("ANA PEREZ",), ("EVA LUNA",)]


def test_t11_los_tres_origenes(tmp_path) -> None:
    c = cliente(tmp_path)
    url, version = _con_prediccion(c)
    version = cambiar(c, url, version, tipo="profesor", paralelo="DDD4004-01", actividad="CATEDRA", profesores=["EVA LUNA"])
    archivado(c, url, version)
    origenes = {(p, a): (n, o) for p, a, n, o in
                sql(tmp_path, "SELECT paralelo, actividad, profesor, origen FROM actividad_profesores")}
    assert origenes["DDD4004-01", "CATEDRA"] == ("EVA LUNA", "editada")
    assert origenes["AAA1001-01", "CATEDRA"] == ("ANA PEREZ", "hoja")
    assert origenes["AAA1001-02", "CATEDRA"] == ("ANA PEREZ", "deducida")


def _dos_mallas(alumnos: int = 1) -> bytes:
    """AAA1001 en ICI y en ICI_ (el plan 101-1), con esos alumnos en cada una."""
    filas = [[ALUMNOS_MINIMA[1][0], plan, "", "AAA1001", 0] for plan in ("101-2", "101-1") for _ in range(alumnos)]
    return planilla_minima(MALLAS=[MALLAS_MINIMA[0], _malla("AAA1001", 1), _malla("AAA1001", 2, "ICI_")],
                           ALUMNOS=[ALUMNOS_MINIMA[0], *filas])


def test_t12_dos_mallas_de_una_carrera(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c, _dos_mallas())
    assert predecir(c, url, 1).status_code == 200
    archivado(c, url, 2)
    assert sql(tmp_path, "SELECT malla, carrera FROM mallas ORDER BY malla") == [("ICI", "ICI"), ("ICI_", "ICI")]
    assert sql(tmp_path, "SELECT carrera, SUM(alumnos) FROM prediccion_mallas JOIN mallas USING (periodo, malla) "
                         "GROUP BY carrera") == [("ICI", 2)]


def test_t13_las_cifras_se_dividen_una_sola_vez(tmp_path) -> None:
    """Con R = 1 y con R = 4, lo mismo que muestra la pantalla. CCC3003 y EEE5005 no dependen del sorteo de
    quién aprueba lo que cursa: sus cifras no cambian con R."""
    c = cliente(tmp_path)
    url = crear(c)
    fijas = []
    for version, replicas in ((1, 1), (2, 4)):
        assert predecir(c, url, version, N_SIMULACIONES=replicas).status_code == 200
        archivado(c, url, version + 1)
        assert sql(tmp_path, "SELECT replicas FROM cargas") == [(replicas,)]
        p = c.get(f"{url}/prediccion").json()["prediccion"]
        pantalla = {x["clave"]: t for x, t in zip(p["etiquetas"], p["resumen"]["totales"], strict=True)}
        asignaturas = {a: tuple(v) for a, *v in sql(
            tmp_path, "SELECT asignatura, sin_homologar, homologando, maximo_real, reprueban FROM prediccion_asignaturas")}
        assert asignaturas == {k: tuple(t[1:]) for k, t in pantalla.items()}
        assert dict(sql(tmp_path, "SELECT asignatura, alumnos FROM prediccion_mallas")) == {
            k: t[0] for k, t in pantalla.items()}
        paralelos = dict(sql(tmp_path, "SELECT paralelo, alumnos FROM prediccion_paralelos"))
        peores = c.get(f"{url}/fotografia").json()["fotografia"]["resumen"]["peores"]
        assert peores and all(paralelos[x["paralelo"]] == x["alumnos"] for a in peores for x in a["paralelos"])
        assert asignaturas["BBB2002"][2] == 2  # maximo_real, alumnos reales: igual con cualquier R
        fijas.append([(asignaturas[a], paralelos[f"{a}-01"]) for a in ("CCC3003", "EEE5005")])
    assert fijas[0] == fijas[1] == [((3, 0, 3, 0), 3), ((1, 0, 1, 0), 1)]


def test_t14_una_asignatura_en_dos_mallas(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c, _dos_mallas(alumnos=2))
    assert predecir(c, url, 1, N_SIMULACIONES=4).status_code == 200
    archivado(c, url, 2)
    assert sql(tmp_path, "SELECT asignatura, sin_homologar, maximo_real FROM prediccion_asignaturas") == [("AAA1001", 4, 4)]
    assert sql(tmp_path, "SELECT malla, semestre_malla, alumnos FROM prediccion_mallas ORDER BY malla") == [
        ("ICI", 1, 2), ("ICI_", 2, 2)]


def test_t15_sin_prediccion_y_con_la_fotografia_desactualizada(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c, con_clases({(3, 0): ANA_1}))
    archivado(c, url)
    for vista in ("prediccion_asignaturas", "prediccion_mallas", "prediccion_paralelos"):
        assert sql(tmp_path, f"SELECT * FROM t_{vista}") == []
    assert sql(tmp_path, "SELECT replicas FROM cargas") == [(None,)]
    assert predecir(c, url, 1).status_code == 200
    c = alterar(tmp_path, url, lambda d: d["fotografia"]["origen"].update(paralelos="otra"))
    version = 2
    r = archivar(c, url, version)
    assert (r.status_code, r.json()["codigo"]) == (409, "fotografia_desactualizada")
    assert sql(tmp_path, "SELECT id, vigente FROM t_cargas") == [(1, 1)]
    assert c.post(f"{url}/fotografia", json={"version": version}).status_code == 200
    archivado(c, url, version + 1)
    assert sql(tmp_path, "SELECT SUM(alumnos) FROM prediccion_paralelos") == [(1,)]


def test_t16_los_parametros_y_la_configuracion(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c)
    assert predecir(c, url, 1).status_code == 200
    archivado(c, url, 2)
    guardados = {(g, k): v for g, k, v in sql(tmp_path, "SELECT grupo, clave, valor FROM parametros")}
    escenario = json.loads(next(tmp_path.glob("*.json")).read_text(encoding="utf-8"))
    parametros = escenario["prediccion"]["parametros"]
    ingresos = parametros.pop("INGRESOS")
    assert set(guardados) == {*(("configuracion", k) for k in escenario["configuracion"]),
                              *(("prediccion", k) for k in parametros),
                              *(("prediccion", f"INGRESOS.{k}") for k in ingresos)}
    assert guardados["prediccion", "SEMILLA"] == str(PARAMETROS_B["SEMILLA"])
    assert guardados["prediccion", "PERIODO_IMPAR"] == "true"
    assert guardados["configuracion", "modoNormalizacion"] == "v09"


def test_t17_las_vistas_solo_muestran_la_carga_vigente(tmp_path) -> None:
    c = cliente(tmp_path)
    url = crear(c)
    assert predecir(c, url, 1).status_code == 200
    archivado(c, url, 2)
    vistas = [t.removeprefix("t_") for t in tablas_de_la_carga(tmp_path) if t != "t_cargas"]
    antes = {v: sql(tmp_path, f"SELECT * FROM {v}") for v in vistas}
    assert all(antes.values())
    archivado(c, url, 2)
    assert {v: sql(tmp_path, f"SELECT * FROM {v}") for v in vistas} == antes
    assert len(sql(tmp_path, "SELECT * FROM t_clases")) == 2 * len(antes["clases"])
    assert sql(tmp_path, "SELECT id FROM cargas") == [(2,)]
    with pytest.raises(sqlite3.IntegrityError), Base(carpeta_bd(tmp_path)).escribir() as con:
        con.execute("UPDATE t_cargas SET vigente = 1")  # dos vigentes del mismo periodo
