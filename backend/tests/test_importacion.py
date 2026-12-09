"""Importación provisional [PROP]: criterios de aceptación 1 a 6 de specs/importacion/SPEC.md."""

import ast
import csv
import io
from pathlib import Path

from app.contenedor import Contenedor
from app.importacion.formato_prop import COLUMNAS
from app.importacion.fuente import FuenteArchivos
from motor.aplicacion.puertos.archivos import Problema
from motor.dominio.azar import barajar, mulberry32
from motor.dominio.catalogo import config_con_listas
from motor.dominio.config import Config
from motor.dominio.fotografia import codificar
from motor.dominio.modelo import DatosSemestre
from motor.dominio.simulacion import simular
from tests.escenario_neutro import datos_y_config
from tests.paridad import como_js, escenario, esperados

DEMO = Path(__file__).resolve().parents[2] / "fixtures" / "escenario-demo"
RAIZ_BACKEND = Path(__file__).resolve().parents[1]
AVISO_LAB = Problema("salas.csv", 7, "capacidad", "Sala sin capacidad: «Lab D-1» se trata como «cabe siempre» (B-09)",
                     "aviso")


def _archivos_demo() -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted(DEMO.glob("*.csv"))}


def _filas(contenido: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(contenido.decode("utf-8-sig"), newline="")))


def _csv(filas: list[list[str]], separador: str = ",", codificacion: str = "utf-8-sig") -> bytes:
    salida = io.StringIO(newline="")
    csv.writer(salida, delimiter=separador, lineterminator="\r\n").writerows(filas)
    return salida.getvalue().encode(codificacion)


def _leer(archivos: dict[str, bytes]) -> tuple[DatosSemestre | None, list[Problema]]:
    lectura = FuenteArchivos(list(archivos.items())).leer()
    return lectura.datos, lectura.informe


def test_1_demo_en_csv_da_los_datos_del_escenario_y_la_paridad() -> None:
    datos, informe = _leer(_archivos_demo())
    esperado, config = datos_y_config(escenario("escenario-demo/escenario"))
    assert informe == [AVISO_LAB]
    assert datos == esperado

    contenedor = Contenedor.en_memoria()
    resultado = contenedor.importar_datos.ejecutar(FuenteArchivos(list(_archivos_demo().items())), config)
    assert resultado.escenario is not None
    assert como_js(resultado.escenario.simulacion.resumen) == esperados("escenario-demo")["conMejoraLocal"]["resumen"]


def test_2_demo_en_xlsx_da_lo_mismo_que_en_csv() -> None:
    datos_csv, _ = _leer(_archivos_demo())
    datos, informe = _leer({"escenario-demo.xlsx": (DEMO / "escenario-demo.xlsx").read_bytes()})
    assert datos == datos_csv
    assert [(p.archivo, p.fila, p.motivo) for p in informe] == [("escenario-demo.xlsx › salas", 7, AVISO_LAB.motivo)]


def test_3_fila_con_bloque_desconocido_se_rechaza_y_el_resto_se_importa() -> None:
    archivos = _archivos_demo()
    filas = _filas(archivos["clases.csv"])
    filas[6][1] = "Sa 1 - 2"  # la fila 7 de la planilla
    archivos["clases.csv"] = _csv(filas)
    datos, informe = _leer(archivos)
    assert Problema("clases.csv", 7, "bloque", "Bloque desconocido: «Sa 1 - 2»", "rechaza fila") in informe
    assert datos is not None and len(datos.clases) == len(filas) - 2  # sin encabezado ni la fila rechazada


def test_4_semestre_con_el_nombre_de_un_profesor() -> None:
    archivos = _archivos_demo()
    filas = _filas(archivos["asignaturas.csv"])
    filas[4][2] = "ANA PÉREZ"
    archivos["asignaturas.csv"] = _csv(filas)
    datos, informe = _leer(archivos)
    motivo = "semestre no es un número: «ANA PÉREZ»"
    assert Problema("asignaturas.csv", 5, "semestre", motivo, "rechaza fila") in informe
    assert datos is not None


def test_5_falta_una_columna_obligatoria() -> None:
    archivos = _archivos_demo()
    archivos["clases.csv"] = _csv([f[:2] + f[3:] for f in _filas(archivos["clases.csv"])])
    datos, informe = _leer(archivos)
    assert datos is None
    assert Problema("clases.csv", None, "sala", "Falta la columna sala", "bloquea") in informe


def test_5b_falta_una_tabla_obligatoria() -> None:
    archivos = _archivos_demo()
    del archivos["prediccion.csv"]
    datos, informe = _leer(archivos)
    assert datos is None and Problema("prediccion", None, None, "Falta la tabla prediccion", "bloquea") in informe


def test_6_el_orden_de_las_filas_de_clases_no_cambia_el_catalogo_ni_la_fotografia() -> None:
    """Escenario B escrito en el formato de importación, con las clases en orden y desordenadas."""
    esc = escenario("escenario-prueba-B")
    archivos = {
        "bloques.csv": _csv([["bloque", "fila_planilla", "protegido"]]
                            + [[b["bloque"], str(b["fila_planilla"]), str(b["protegido"]).lower()]
                               for b in esc["bloques"]]),
        "salas.csv": _csv([["sala", "columna_planilla", "capacidad"]]
                          + [[s["sala"], str(s["columna_planilla"]), str(s["capacidad"])] for s in esc["salas"]]),
        "prediccion.csv": _csv([["alumno", "asignaturas"]]
                               + [[str(i + 1), t] for i, t in enumerate(esc["prediccion"])]),
    }
    clases = [[c["paralelo"], c["bloque"], c["sala"], c["actividad"]] for c in esc["clases"]]
    datos_b, config = datos_y_config(esc)
    esperado = simular(datos_b, config)
    for orden in (clases, barajar(list(clases), mulberry32(7))):
        archivos["clases.csv"] = _csv([["paralelo", "bloque", "sala", "actividad"], *orden])
        datos, informe = _leer(archivos)
        assert datos is not None and not [p for p in informe if p.gravedad != "aviso"]
        sim = simular(datos, config)
        assert sim.catalogo.paralelos == esperado.catalogo.paralelos
        assert sim.catalogo.asignatura_paralelos == esperado.catalogo.asignatura_paralelos
        assert codificar(sim.fotografia.alumnos) == codificar(esperado.fotografia.alumnos)


def test_csv_con_punto_y_coma_y_en_windows_1252() -> None:
    archivos = _archivos_demo()
    for nombre in ("profesores.csv", "paralelos.csv"):
        archivos[nombre] = _csv(_filas(archivos[nombre]), separador=";", codificacion="cp1252")
    datos, informe = _leer(archivos)
    esperado, _ = datos_y_config(escenario("escenario-demo/escenario"))
    assert datos == esperado
    assert {p.archivo for p in informe if "Windows-1252" in p.motivo} == {"profesores.csv", "paralelos.csv"}


def test_clase_repetida_en_la_misma_sala_y_bloque_conserva_la_primera() -> None:
    archivos = _archivos_demo()
    filas = _filas(archivos["clases.csv"])
    filas.append([filas[3][0] + "X", *filas[3][1:]])
    archivos["clases.csv"] = _csv(filas)
    datos, informe = _leer(archivos)
    rechazos = [p for p in informe if p.gravedad == "rechaza fila"]
    assert [(p.fila, p.columna) for p in rechazos] == [(len(filas), "sala")]
    assert "(fila 4)" in rechazos[0].motivo and datos is not None


def test_paralelo_fuera_de_la_lista_se_avisa_con_su_fila() -> None:
    archivos = _archivos_demo()
    filas = _filas(archivos["paralelos.csv"])
    quitado = filas.pop(1)[0]  # DMO1101-01
    archivos["paralelos.csv"] = _csv(filas)
    datos, informe = _leer(archivos)
    avisos = [p for p in informe if p.archivo == "clases.csv"]
    assert avisos and all(p.gravedad == "aviso" and "no está en la tabla paralelos" in p.motivo for p in avisos)
    filas_clases = _filas(archivos["clases.csv"])
    assert {p.fila for p in avisos} == {i + 1 for i, f in enumerate(filas_clases) if f[0].startswith(quitado[:-2])
                                         and f[0].endswith(("-01", "-1"))}
    assert datos is not None
    assert config_con_listas(datos, Config()).paralelos_cursos is not None


def test_archivos_que_no_se_pueden_leer() -> None:
    archivos = _archivos_demo()
    archivos["notas.txt"] = b"hola"
    _, informe = _leer(archivos)
    assert any(p.archivo == "notas.txt" and p.gravedad == "aviso" for p in informe)
    datos, informe = _leer({"horario.xlsx": b"no es un zip"})
    assert datos is None and informe == [Problema("horario.xlsx", None, None, "No se pudo abrir como XLSX", "bloquea")]


def test_solo_los_adaptadores_nombran_las_columnas_compuestas_del_formato() -> None:
    """Ningún literal de texto fuera de app/importacion y app/exportacion es una columna como «fila_planilla».

    Las columnas de una palabra («sala», «bloque») no se revisan: también son palabras del dominio.
    """
    compuestas = {c for obl, opc in COLUMNAS.values() for c in obl + opc if "_" in c}
    assert compuestas >= {"fila_planilla", "columna_planilla", "replica_de", "pide_a3", "horas_taller"}
    encontrados = []
    for ruta in [*RAIZ_BACKEND.glob("app/**/*.py"), *RAIZ_BACKEND.glob("motor/**/*.py")]:
        relativa = ruta.relative_to(RAIZ_BACKEND).as_posix()
        if relativa.startswith(("app/importacion/", "app/exportacion/")):
            continue
        for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Constant) and nodo.value in compuestas:
                encontrados.append(f"{relativa}:{nodo.lineno} {nodo.value}")
    assert encontrados == []


def test_el_bloque_se_acepta_sin_espacios_y_se_guarda_en_su_forma_canonica() -> None:
    archivos = _archivos_demo()
    filas = _filas(archivos["clases.csv"])
    original = filas[1][1]
    filas[1][1] = original.replace(" - ", "-").lower()  # «lu 1-2»
    archivos["clases.csv"] = _csv(filas)
    datos, _ = _leer(archivos)
    esperado, _ = datos_y_config(escenario("escenario-demo/escenario"))
    assert datos == esperado and datos is not None and datos.clases[0].bloque == original


def test_celdas_de_xlsx_a_texto() -> None:
    """B-22: todo se lee como texto, como se vería escrito en la planilla."""
    from datetime import date

    from app.importacion.lectores import _texto_de_celda

    assert [_texto_de_celda(v) for v in (None, True, False, 3, 3.0, 2.5, "  x ", date(2026, 3, 9))] == [
        "", "true", "false", "3", "3", "2.5", "  x ", "2026-03-09"]
