"""Cargar, listar y quitar los alumnos de un periodo (Sesión BD2, specs/alumnos-periodo/SPEC.md)."""

from __future__ import annotations

import datetime as dt
import hashlib
import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from apoyo_alumnos import ENCABEZADOS, ICI, INGRESO, INF, alumno, archivo, cargado, cargar, rut, rut_malo
from apoyo_escenario import carpeta_bd, cliente, ingresar
from apoyo_historico import archivado, crear, ruta_base, sql
from apoyo_importacion import planilla_minima
from app.historico.base import Base
from app.historico.esquema import VERSIONES
from app.importacion.alumnos import digito_verificador, es_dudoso, normalizar_rut
from app.main import crear_app

TABLAS = ("t_alumnos_cargas", "t_alumnos", "t_alumno_cursa", "t_alumno_no_aprobadas")
FECHA = dt.datetime(2026, 2, 1)


def error(r, estado: int, codigo: str) -> None:
    assert r.status_code == estado, r.text
    cuerpo = r.json()
    assert codigo in ([e["codigo"] for e in cuerpo["informe"]["errores"]] if "informe" in cuerpo else [cuerpo["codigo"]])


def avisos(r: dict) -> list[tuple]:
    assert all(a["texto"] == "" and a["hoja"] == "ALUMNOS" for a in r["informe"]["avisos"])
    return [(a["nivel"], a["codigo"], a["celda"]) for a in r["informe"]["avisos"]]


def todo(carpeta) -> dict[str, list[tuple]]:
    return {t: sql(carpeta, f"SELECT * FROM {t}") for t in TABLAS}


# --- El RUT ---


def test_digito_verificador() -> None:
    # A mano, con 99.999.900: 0·2+0·3+9·4+9·5+9·6+9·7+9·2+9·3 = 243; 243 mod 11 = 1; 11−1 = 10 → K.
    assert digito_verificador(99_999_900) == "K"
    assert {digito_verificador(n) for n in range(99_999_900, 99_999_960)} == set("0123456789K")


def test_las_formas_de_escribirlo_dan_el_mismo() -> None:
    for nn in range(100):
        normal = rut(nn, "normal")
        numero, d = normal.split("-")
        for forma in (rut(nn), rut(nn, "suelto"), normal, normal.lower(), f"00{numero}-{d}", f" {numero} - {d} ",
                      normal.replace("-", "–"), rut(nn).replace(".", ". ")):
            assert normalizar_rut(forma) == normal
        if d != "K":
            assert normalizar_rut(int(numero + d)) == normalizar_rut(float(numero + d)) == normal


@pytest.mark.parametrize("valor", [None, True, 1.5, "", "-", "K", "0-0", FECHA, "ANA PEREZ", "anonimo-12", "1e9", "99999900",
                                   "-".join((rut(0, "normal")[0], rut(0, "suelto")[2:])), "999999900-1", float("inf"), float("nan")])
def test_lo_que_no_es_un_rut(valor) -> None:
    assert normalizar_rut(valor) is None


def test_con_puntos_y_sin_digito_no_es_el_de_otra_persona() -> None:
    """«NN.NNN.NNN»: sin mirar los puntos, 1 de cada 11 se leía como un RUT de 7 cifras con su dígito."""
    numeros = range(99_999_900, 100_000_000)
    assert any(normalizar_rut(n) for n in numeros)
    for n in numeros:
        con_puntos = f"{n:,}".replace(",", ".")
        assert normalizar_rut(con_puntos) is normalizar_rut(con_puntos.replace(".", " ") + " ") is None


def test_un_rut_corto_y_sin_guion_se_carga_con_aviso(tmp_path) -> None:
    corto = next(n for n in range(99_999_900, 100_000_000) if normalizar_rut(n))
    normal = normalizar_rut(corto)
    r = cargado(cliente(tmp_path), archivo(alumno(rut(1, "suelto")), alumno(str(corto)), alumno(2)))
    assert avisos(r) == [("advertencia", "rut_dudoso", "A3")] and r["sinRut"] == 0
    assert (normal,) in sql(tmp_path, "SELECT rut FROM alumnos")
    for forma, dudoso in ((corto, True), (float(corto), True), (f" 0{corto} ", True), (normal, False), (rut(3), False)):
        assert es_dudoso(forma) is dudoso


def test_un_digito_que_no_calza() -> None:
    assert [normalizar_rut(rut_malo(nn)) for nn in range(100)] == [None] * 100


# --- Cargar ---


def test_carga_un_periodo(tmp_path) -> None:
    c = cliente(tmp_path)
    contenido = archivo(alumno(1, "AAA1001-1, MAT1002-X, AAA1001-2", "AAA1001, BBB2002, AAA1001", "1,5", "5,25", "2023"),
                        alumno(2, "", "CCC3003", "", 6, 2024, INF))
    r = cargado(c, contenido)
    assert {k: r[k] for k in r if k != "informe"} == {"periodo": "2026-2", "reemplaza": False, "alumnos": 2, "sinRut": 0}
    assert avisos(r) == [] and r["informe"]["hojas"] == [{"hoja": "ALUMNOS", "filasCargadas": 2, "filasSaltadas": 0}]
    assert sql(tmp_path, "SELECT * FROM alumnos") == [
        ("2026-2", 1, rut(1, "normal"), "ICI", "ICI", 2023, 5.25, 1.5),
        ("2026-2", 2, rut(2, "normal"), "INF", "INF", 2024, 6.0, 0.0)]
    assert sql(tmp_path, "SELECT * FROM alumno_cursa") == [
        ("2026-2", 1, 1, "AAA1001", "AAA1001-01"), ("2026-2", 1, 2, "MAT1002", "MAT1002-01"),
        ("2026-2", 1, 3, "AAA1001", "AAA1001-02")]
    assert sql(tmp_path, "SELECT alumno, asignatura FROM alumno_no_aprobadas") == [(1, "AAA1001"), (1, "BBB2002"), (2, "CCC3003")]
    (huella,), = sql(tmp_path, "SELECT huella_archivo FROM alumnos_cargas")
    assert huella == hashlib.sha256(contenido).hexdigest()
    (carga,) = c.get("/alumnos/cargas").json()["cargas"]
    assert carga.pop("cargada") and carga == {"periodo": "2026-2", "alumnos": 2, "sinRut": 0}
    (a,) = c.get("/acciones").json()["acciones"]
    assert (a["persona"], a["accion"], a["periodo"], a["carga"]) == ("administrador@ejemplo.invalid", "cargar_alumnos", "2026-2", None)


def test_las_celdas_malas_de_la_tabla_del_spec(tmp_path) -> None:
    filas = [
        alumno(1), alumno(2), alumno(3), alumno(4),  # 2 a 5
        alumno("", "AAA1001-1"),  # 6
        alumno(rut_malo(5), "AAA1001-1"),  # 7
        alumno(rut(1, "suelto")),  # 8
        alumno(6, opt=FECHA),  # 9
        alumno(7, promedio=FECHA, ingreso=FECHA),  # 10
        alumno(8, promedio="seis", ingreso="2023-1"),  # 11
        alumno(9, promedio=101, ingreso=2023.5),  # 12
        alumno(10, promedio="", ingreso=1899),  # 13: sin promedio no hay aviso, solo por el año
        alumno(11, carrera=("ARQUITECTURA", "1")),  # 14
        alumno(12, "FIN100-1401, 99, AAA1001, BBB2002-1, X-1", "999, CCC3003"),  # 15: trozos de otra cosa
        [rut(14)],  # 16
        [None] * 8,  # 17: vacía, sin aviso
    ]
    r = cargado(cliente(tmp_path), archivo(*filas))
    assert sorted(avisos(r), key=lambda a: (int(a[2][1:]), a[2], a[1])) == [
        ("advertencia", "rut_vacio", "A6"), ("advertencia", "rut_invalido", "A7"), ("salto_fila", "rut_repetido", "A8"),
        ("salto_fila", "fecha_en_celda", "F9"),
        ("advertencia", "fecha_en_celda", "G10"), ("advertencia", "fecha_en_celda", "H10"),
        ("advertencia", "tipo_invalido", "G11"), ("advertencia", "tipo_invalido", "H11"),
        ("advertencia", "tipo_invalido", "G12"), ("advertencia", "tipo_invalido", "H12"),
        ("advertencia", "tipo_invalido", "H13"), ("advertencia", "carrera_desconocida", "B14"),
        ("advertencia", "paralelo_invalido", "D15"), ("advertencia", "paralelo_invalido", "D15"),
        ("advertencia", "paralelo_invalido", "D15"), ("advertencia", "sin_paralelo", "D15"),
        ("advertencia", "paralelo_invalido", "E15"), ("salto_fila", "dato_faltante", "A16")]
    assert "A2" in next(a["mensaje"] for a in r["informe"]["avisos"] if a["codigo"] == "rut_repetido")
    assert (r["alumnos"], r["sinRut"]) == (12, 2)
    assert r["informe"]["hojas"] == [{"hoja": "ALUMNOS", "filasCargadas": 12, "filasSaltadas": 3}]
    assert sql(tmp_path, "SELECT anio_ingreso, promedio_ponderado FROM alumnos WHERE rut IN (?, ?, ?)",
               *(rut(n, "normal") for n in (7, 8, 9))) == [(None, None)] * 3
    assert sql(tmp_path, "SELECT malla, carrera FROM alumnos WHERE rut = ?", rut(11, "normal")) == [(None, None)]
    consulta = "SELECT x.asignatura{} FROM {} x JOIN alumnos USING (periodo, alumno) WHERE rut = ?"
    assert sql(tmp_path, consulta.format(", x.paralelo", "alumno_cursa"), rut(12, "normal")) == [
        ("AAA1001", None), ("BBB2002", "BBB2002-01")]
    assert sql(tmp_path, consulta.format("", "alumno_no_aprobadas"), rut(12, "normal")) == [("CCC3003",)]


def test_una_sigla_con_guion_sin_paralelo(tmp_path) -> None:
    """«FIN100-14» es una asignatura (V-09): se guarda, como cualquiera que no dice el paralelo."""
    r = cargado(cliente(tmp_path), archivo(alumno(1, "FIN100-14, FIN100-14-02", "FIN100-14")))
    assert avisos(r) == [("advertencia", "sin_paralelo", "D2")]
    assert sql(tmp_path, "SELECT asignatura, paralelo FROM alumno_cursa") == [("FIN100-14", None), ("FIN100-14", "FIN100-14-02")]


def test_una_fila_con_solo_el_promedio_o_el_ingreso_se_avisa(tmp_path) -> None:
    r = cargado(cliente(tmp_path), archivo(alumno(1), [None] * 6 + [5.5], [None] * 7 + [2024]))
    assert avisos(r) == [("salto_fila", "dato_faltante", "G3"), ("salto_fila", "dato_faltante", "H4")] and r["alumnos"] == 1


def test_un_numero_con_decimales_o_una_lista_larga_no_es_un_rut(tmp_path) -> None:
    larga = ", ".join(f"AAA1001-{n}" for n in range(100, 140))
    r = cargado(cliente(tmp_path), archivo(alumno(1, larga, "MAT1002, IER010, FIN100-14", 0.33333333), alumno(2, opt="1,33333333")))
    assert avisos(r) == [] and r["alumnos"] == 2


# --- El archivo ---


def test_encabezados_configurables_y_sin_repetirlos(tmp_path) -> None:
    c = cliente(tmp_path)
    otros = [*ENCABEZADOS[:6], "Nota X", "Cohorte Y"]
    contenido = archivo(alumno(1), encabezados=otros)
    r = cargar(c, contenido, columna_ingreso="Cohorte Z", columna_promedio="Nota Z")
    error(r, 422, "encabezado_faltante")
    assert len(r.json()["informe"]["errores"]) == 2 and " Z" not in r.text
    error(cargar(c, contenido, columna_ingreso="cohorte  y"), 422, "encabezado_faltante")  # el promedio, por defecto
    cargado(c, contenido, columna_ingreso="cohorte  y", columna_promedio="NOTA X")
    assert sql(tmp_path, "SELECT anio_ingreso, promedio_ponderado FROM alumnos") == [(2024, 5.5)]


def test_errores_del_archivo_y_del_pedido(tmp_path) -> None:
    c = cliente(tmp_path)
    bueno = archivo(alumno(1))
    for r, estado, codigo in (
            (cargar(c, b"no es un xlsx"), 422, "archivo_ilegible"),
            (cargar(c, b"0" * (15 * 1024 * 1024 + 1)), 413, "archivo_demasiado_grande"),
            (cargar(c, archivo(alumno(1), hoja="Otra", Mas=[["x"]])), 422, "hoja_faltante"),
            (cargar(c, archivo(alumno(1), encabezados=["r", "x", *ENCABEZADOS[2:]])), 422, "encabezado_faltante"),
            (cargar(c, archivo(alumno(1), encabezados=[INGRESO, *ENCABEZADOS[1:7]])), 422, "encabezado_faltante"),
            (cargar(c, archivo()), 422, "sin_alumnos"),
            (cargar(c, archivo(alumno(""), alumno(""))), 422, "rut_no_reconocido"),
            (cargar(c, archivo(alumno(1), alumno(rut_malo(2)), alumno(rut_malo(3)))), 422, "rut_no_reconocido"),
            (cargar(c, archivo(alumno("anonimo-1"))), 422, "rut_no_reconocido"),
            (cargar(c, archivo(*[alumno(1)] * 3)), 422, "rut_no_reconocido"),  # válidos, pero uno solo distinto
            (cargar(c, bueno, siglas_con_guion="MALA"), 422, "siglas_con_guion_invalida"),
            (cargar(c, bueno, columna_ingreso=None), 422, "falta_columna_ingreso"),
            (cargar(c, bueno, columna_ingreso="  "), 422, "falta_columna_ingreso"),
            (cargar(c, bueno, "2026-3"), 422, "periodo_invalido"), (cargar(c, bueno, "2026-2 "), 422, "periodo_invalido"),
            (c.post("/alumnos/importar", data={"periodo": "2026-2"}), 422, "pedido_mal_formado")):
        error(r, estado, codigo)
    assert not ruta_base(tmp_path).exists() and c.get("/acciones").json()["acciones"] == []


def test_un_libro_de_una_sola_hoja_con_otro_nombre(tmp_path) -> None:
    r = cargado(cliente(tmp_path), archivo(alumno(1), hoja="Hoja 1"))
    assert r["alumnos"] == 1 and r["informe"]["hojas"][0]["hoja"] == "Hoja 1"


def test_la_planilla_dice_que_periodo_no_puede_ser(tmp_path) -> None:
    c = cliente(tmp_path)
    planilla = planilla_minima(ALUMNOS=[ENCABEZADOS, alumno(1)], **{"Asignaturas2027-1": [["x"]], "Asignaturas2026-2": [["x"]]})
    for periodo in ("2027-1", "2027-2"):
        error(cargar(c, planilla, periodo), 422, "periodo_no_calza")
    assert cargado(c, planilla, "2026-2")["alumnos"] == 1


# --- Dos veces el mismo periodo, y quitar ---


def test_cargar_dos_veces_el_mismo_periodo(tmp_path) -> None:
    c = cliente(tmp_path)
    primero = archivo(alumno(1, "AAA1001-1", "AAA1001"), alumno(2))
    cargado(c, primero)
    cargado(c, archivo(alumno(1)), "2027-1")
    antes = todo(tmp_path)
    for contenido in (primero, archivo(alumno(3))):
        error(cargar(c, contenido), 409, "periodo_con_alumnos")
        assert todo(tmp_path) == antes
    assert cargado(c, archivo(alumno(3)), reemplazar="true")["reemplaza"] is True
    assert sql(tmp_path, "SELECT periodo, rut FROM alumnos ORDER BY 1") == [("2026-2", rut(3, "normal")), ("2027-1", rut(1, "normal"))]
    assert sql(tmp_path, "SELECT COUNT(*) FROM alumno_cursa") == [(0,)]
    assert cargado(c, primero, "2025-1", reemplazar="true")["reemplaza"] is False


def test_quitar(tmp_path) -> None:
    c = cliente(tmp_path)
    cargado(c, archivo(alumno(1, "AAA1001-1", "AAA1001")))
    cargado(c, archivo(alumno(2, "AAA1001-1", "AAA1001")), "2027-1")
    error(c.delete("/alumnos/cargas/2026-2"), 422, "falta_confirmar")
    error(c.delete("/alumnos/cargas/2025-1?confirmar=true"), 404, "alumnos_no_encontrados")
    error(c.delete("/alumnos/cargas/x?confirmar=true"), 422, "periodo_invalido")
    r = c.delete("/alumnos/cargas/2026-2?confirmar=true")
    assert (r.status_code, r.json()) == (200, {"periodo": "2026-2", "alumnos": 1})
    assert [{f[0] for f in filas} for filas in todo(tmp_path).values()] == [{"2027-1"}] * 4
    assert [(a["accion"], a["periodo"]) for a in c.get("/acciones").json()["acciones"]] == [
        ("quitar_alumnos", "2026-2"), ("cargar_alumnos", "2027-1"), ("cargar_alumnos", "2026-2")]


def test_lo_quitado_no_queda_en_el_archivo(tmp_path) -> None:
    c = cliente(tmp_path)
    cargado(c, archivo(*(alumno(n) for n in range(60))))
    busca = rut(30, "normal").encode()

    def bytes_de_la_base() -> bytes:
        return b"".join(p.read_bytes() for p in carpeta_bd(tmp_path).glob("datos.db*"))

    assert busca in bytes_de_la_base()
    c.delete("/alumnos/cargas/2026-2?confirmar=true")
    assert busca not in bytes_de_la_base()


@pytest.mark.parametrize("fallo", [sqlite3.OperationalError, MemoryError])
@pytest.mark.parametrize("accion", ["reemplazar", "quitar"])
def test_un_corte_en_cualquier_orden_no_deja_nada(tmp_path, monkeypatch, accion, fallo) -> None:
    c = cliente(tmp_path)
    contenido = archivo(alumno(1, "AAA1001-1", "AAA1001"), alumno(2))
    cargado(c, contenido)
    hechas, corte = 0, 0

    class Cortada(sqlite3.Connection):
        def contar(self) -> None:
            nonlocal hechas
            hechas += 1
            if hechas == corte:
                raise fallo("puesto por la prueba")

        def execute(self, *args):
            self.contar()
            return super().execute(*args)

        def executemany(self, *args):
            self.contar()
            return super().executemany(*args)

    conectar = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda ruta, *a, **o: conectar(
        ruta, *a, **o, **({"factory": Cortada} if "datos.db?mode=rw" in str(ruta) else {})))

    def hacer():
        return (cargar(c, contenido, reemplazar="true") if accion == "reemplazar"
                else c.delete("/alumnos/cargas/2026-2?confirmar=true"))

    corte = -1
    assert hacer().status_code in (200, 201)
    total = hechas
    if accion == "quitar":
        cargado(c, contenido)
    antes = todo(tmp_path)
    assert total >= 9
    for corte in range(1, total + 1):
        hechas = 0
        assert hacer().status_code == 500, corte
        assert todo(tmp_path) == antes, corte
    corte = -1
    assert hacer().status_code in (200, 201)


# --- Con lo archivado ---


def test_archivar_o_quitar_el_horario_no_toca_a_los_alumnos(tmp_path) -> None:
    c = cliente(tmp_path)
    cargado(c, archivo(alumno(1, "AAA1001-1", "AAA1001")), "2027-1")
    antes = todo(tmp_path)
    url = crear(c)
    for _ in range(2):
        archivado(c, url)
        assert todo(tmp_path) == antes
    for carga in (2, 1):
        assert c.delete(f"/historico/cargas/{carga}?confirmar=true").status_code == 200
        assert todo(tmp_path) == antes
    archivado(c, url)
    c.delete("/alumnos/cargas/2027-1?confirmar=true")
    assert sql(tmp_path, "SELECT periodo FROM cargas") == [("2027-1",)]
    assert sql(tmp_path, "PRAGMA foreign_key_check") == []


def test_una_base_de_la_version_1_conserva_lo_archivado(tmp_path) -> None:
    carpeta_bd(tmp_path).mkdir()
    with Base(carpeta_bd(tmp_path), VERSIONES[:1]).escribir() as con:
        con.execute("INSERT INTO t_cargas (periodo, vigente, archivada, escenario, version_escenario, importado) "
                    "VALUES ('2026-1', 1, 'x', 'x', 1, 'x')")
    c = cliente(tmp_path)
    cargado(c, archivo(alumno(1)))
    with closing(sqlite3.connect(ruta_base(tmp_path))) as con:
        assert con.execute("PRAGMA user_version").fetchone()[0] == 2
        assert con.execute("SELECT periodo FROM cargas").fetchall() == [("2026-1",)]


def test_solo_para_administradores(tmp_path) -> None:
    app = crear_app(tmp_path / "e", tmp_path / "bd")
    for c, estado in ((ingresar(app, "lector"), 403), (TestClient(app, base_url="https://testserver"), 401),
                      (TestClient(crear_app(tmp_path / "e")), 503)):
        assert cargar(c, archivo(alumno(1))).status_code == estado
        assert c.get("/alumnos/cargas").status_code == estado
        assert c.delete("/alumnos/cargas/2026-2?confirmar=true").status_code == estado
    assert not (tmp_path / "bd" / "datos.db").exists()


def test_tamano_real(tmp_path) -> None:
    """900 alumnos con 6 ramos y 30 pendientes: lo que trae un periodo (specs/importacion, P2)."""
    cursa, faltan = ", ".join(f"AAA{n}-1" for n in range(1000, 1006)), ", ".join(f"AAA{n}" for n in range(1000, 1030))
    filas = [["", *ICI, cursa, faltan, 1, 5, 2024] for _ in range(900)]
    for n, fila in enumerate(filas):
        fila[0] = f"{99_999_000 + n}-{digito_verificador(99_999_000 + n)}"
    assert cargado(cliente(tmp_path), archivo(*filas))["alumnos"] == 900
    assert sql(tmp_path, "SELECT COUNT(*) FROM alumno_no_aprobadas") == [(27_000,)]
