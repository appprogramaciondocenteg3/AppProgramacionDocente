"""Genera planilla.xlsx: una planilla INVENTADA con la forma de la real (HANDOFF §7.1).

Sirve de caso de prueba de la importación (Sesión 13a, specs/importacion/SPEC.md) y trae
un caso de cada error de la tabla de HANDOFF §9.1. Ningún dato es real: siglas, nombres,
salas, correos y alumnos son inventados.

Uso (desde la raíz del repositorio, con el entorno del backend):
    backend/.venv/Scripts/python fixtures/importacion-a/generar.py
"""

from __future__ import annotations

import datetime as dt
import io
import zipfile
from pathlib import Path

from openpyxl import Workbook

DESTINO = Path(__file__).with_name("planilla.xlsx")
FECHA_FIJA = dt.datetime(2026, 12, 15, 12, 0, 0)

DIAS = ("Lu", "Ma", "Mi", "Ju", "Vi")
BLOQUES = ("1 - 2", "3 - 4", "5 - 6", "7 - 8", "9 - 10", "11 - 12", "13 - 14")
SALAS = 4  # IBC 2-C, IBC 2-B (réplica de IBC 2-C), LAB 1 (sin capacidad) y una del pool
COL_DISP = 3 + 5 * SALAS  # X
DICCIONARIO = [("A", "ANA PEREZ"), ("B", "BRUNO DIAZ"), ("C", "CARLA ROJAS"), ("D", "DANIEL SOTO"), ("E", "EVA LUNA")]


def _sala(k: int) -> int:
    """Columna 0-based de la celda Curso de la sala k (0 = D)."""
    return 3 + 5 * k


def horarios() -> list[list[object]]:
    ancho = COL_DISP + 5
    fila1: list[object] = [""] * ancho
    fila1[_sala(0)], fila1[_sala(0) + 1] = "IBC 2-C", "capac: 40"
    fila1[_sala(1)], fila1[_sala(1) + 1] = "IBC 2-B", "capac:40"
    fila1[_sala(2)] = "LAB 1"  # sin capacidad → sala_sin_capacidad
    fila2: list[object] = ["", "", "Bloque"]
    for k in range(SALAS):
        cuarta = "Tipo Sala" if k == 3 else "Sala"  # la última es del pool
        fila2 += ["Curso", "Actividad", "Profesores", cuarta, "Est." if k == 3 else "Est"]
    fila2 += ["Disponibilidad", "Disponibilidad Agregados", "", "sigla", "profesor"]
    filas = [fila1, fila2]
    for d in DIAS:
        for b in BLOQUES:
            f: list[object] = [f"{d} {b}", "", b] + [""] * (ancho - 3)
            f[COL_DISP] = "A, B, C, D, E"
            filas.append(f)
    for j, (sigla, nombre) in enumerate(DICCIONARIO):
        filas[2 + j][COL_DISP + 3], filas[2 + j][COL_DISP + 4] = sigla, nombre

    def clase(fila_hoja: int, k: int, curso: object, actividad: object = "CATEDRA", profesores: object = "",
              sala: object = None, est: object = 20) -> None:
        f = filas[fila_hoja - 1]
        c = _sala(k)
        nombre_sala = sala if sala is not None else ("Sala grande" if k == 3 else filas[0][c])
        f[c:c + 5] = [curso, actividad, profesores, nombre_sala, est]

    # Fila 3, Lu 1 - 2: clase normal y su réplica; FIN100-14-01 (B-01) y MAT1002-X (B-03) bien escritos.
    clase(3, 0, "AAA1001-1", profesores="ANA PEREZ")
    clase(3, 1, "AAA1001-1", profesores="ANA PEREZ")
    clase(3, 2, "FIN100-14-01", profesores="BRUNO DIAZ")
    clase(3, 3, "MAT1002-X")
    # Fila 4, Lu 3 - 4: paralelo mal escrito (B-01) e IER010-100 (B-02).
    clase(4, 0, "FIN100-1401", profesores="CARLA ROJAS")
    clase(4, 2, "IER010-100", "TALLER", "DANIEL SOTO")
    # Fila 5, Lu 5 - 6: Sheets convirtió «5-6» en fecha → se salta la fila (B-22).
    filas[4][2] = dt.datetime(2026, 5, 6)
    clase(5, 0, "AAA1001-1", profesores="ANA PEREZ")
    # Fila 6, Lu 7 - 8: actividad con tilde → actividad_desconocida.
    clase(6, 0, "AAA1001-1", "Cátedra", "ANA PEREZ")
    clase(6, 2, "BBB2002-1", profesores="BRUNO DIAZ")
    # Fila 7: día en mayúsculas («LU»), que el catálogo no reconoce → bloque_invalido.
    filas[6][0] = "LU 9 - 10"
    clase(7, 0, "BBB2002-1", profesores="BRUNO DIAZ")
    # Fila 8: palabra del prototipo de JS en Bloque → bloque_invalido.
    filas[7][2] = "constructor"
    clase(8, 0, "CCC3003-1", profesores="EVA LUNA")
    # Fila 10, Ma 1 - 2: fecha en Curso y un número en Profesores → se salta solo esa clase.
    clase(10, 0, dt.datetime(2026, 1, 12))
    clase(10, 2, "CCC3003-1", profesores=12345)
    # Fila 11, Ma 3 - 4: asignatura fuera de la lista y profesor sin sigla.
    clase(11, 0, "CCC3003-1", profesores="EVA LUNA")
    clase(11, 2, "ZZZ9999-1", profesores="FANTASMA GOMEZ")
    # Fila 12, Ma 5 - 6: MAT1002-01 sin la marca (mezcla con MAT1002-X) y una reserva (V-21).
    clase(12, 0, "MAT1002-01")
    clase(12, 2, "RESERVADO DECANATO", "")
    # Fila 13, Ma 7 - 8: ANA PEREZ en dos paralelos a la vez → choque_profesor (V-07, no bloquea).
    clase(13, 0, "AAA1001-2", profesores="ANA PEREZ")
    clase(13, 2, "BBB2002-1", "LABORATORIO", "ANA PEREZ")
    # Fila 14, Ma 9 - 10: laboratorio dividido en dos salas (B-07): no es choque.
    clase(14, 0, "CCC3003-1", "LABORATORIO", "EVA LUNA")
    clase(14, 2, "CCC3003-1", "LABORATORIO", "EVA LUNA")
    # Fila 15, Ma 11 - 12: paralelo sin profesor (B-11). Fila 16: ayudantía (no ata al profesor).
    clase(15, 0, "DDD4004-1")
    clase(16, 0, "AAA1001-1", "AYUDANTIA", "(ANA PEREZ)")
    # Fila 17, Mi 1 - 2: paralelo que no está en CursosYProfes.
    clase(17, 0, "AAA1001-3", profesores="BRUNO DIAZ")
    # Fila 18, Mi 3 - 4: celdas que la normalización ignora sin aviso (B-04).
    clase(18, 0, "ABC12")
    clase(18, 2, "CLAVE PROTEGIDA")
    # Fila 19, Mi 5 - 6: EEE5005 con taller; fila 20: fecha en Disponibilidad (fuera de las salas).
    clase(19, 0, "EEE5005-1", "TALLER", "CARLA ROJAS")
    filas[19][COL_DISP] = dt.datetime(2026, 3, 4)
    # Fila 38: Ma 3 - 4 otra vez → bloque_repetido; IBC 2-C ya tenía clase → sala_doble.
    extra: list[object] = ["Ma 3 - 4", "", "3 - 4"] + [""] * (ancho - 3)
    filas.append(extra)
    clase(38, 0, "BBB2002-2", profesores="DANIEL SOTO")
    clase(38, 3, "EEE5005-1", "CATEDRA", "CARLA ROJAS")
    return filas


CURSOS = [
    ["", "Clave", "Par.", "Paralelo", "Nombre asignatura", "Cr.", "Carrera", "Profesores", "Correos",
     "Estimación", "Real", "Sem"],
    ["NORMAL", "AAA1001", 1, "AAA1001-1", "Álgebra Inventada", 4, "ICI", "ANA PEREZ", "", 30, "", 1],
    ["NORMAL", "AAA1001", 2, "AAA1001-2", "Álgebra Inventada", 4, "ICI", "ANA PEREZ", "", 25, "", 1],
    ["NORMAL", "BBB2002", 1, "BBB2002-1", "Base Inventada", 4, "ICI", "BRUNO DIAZ", "", 20, "", 2],
    ["NORMAL", "BBB2002", 2, "BBB2002-2", "Base Inventada", 4, "ICI", "DANIEL SOTO", "", 20, "", 2],
    ["NORMAL", "CCC3003", 1, "CCC3003-1", "Cálculo Inventado", 5, "ICI", "EVA LUNA", "", 20, "", 3],
    ["NORMAL", "DDD4004", 1, "DDD4004-1", "Diseño Inventado", 4, "ICI", "", "", 15, "", 4],
    ["NORMAL", "EEE5005", 1, "EEE5005-1", "Electivo Inventado", 4, "ICI", "CARLA ROJAS", "", 15, "", 5],
    ["NORMAL", "FIN100-14", 1, "FIN100-14-01", "Finanzas Inventadas", 3, "ICI", "BRUNO DIAZ", "", 10, "", 6],
    ["NORMAL", "IER010", 100, "IER010-100", "Inglés Inventado", 2, "ICI", "DANIEL SOTO", "", 10, "", 2],
    ["NORMAL", "MAT1002", "X", "MAT1002-X", "Matemática Inventada", 6, "ICI", "", "", 40, "", 2],
    ["NORMAL", "OTR7007", 1, "OTR7007-1", "Curso De Otra Escuela", 3, "IND, MEC", "BRUNO DIAZ", "", 12, "", 3],
    ["NORMAL", "FIN100", 1401, "FIN100-1401", "Mal escrito", 3, "ICI", "", "", 5, "", 6],
    ["NORMAL", "GGG6006", 1, dt.datetime(2026, 6, 1), "Fecha en Paralelo", 3, "ICI", "", "", 5, "", 6],
]

ASIGNATURAS = [
    ["Clave", "Tipo", "Nombre", "Semestre", "", "Carreras", "Audiencias", "Paralelos 2026"],
    ["AAA1001", "normal", "Álgebra Inventada", 1, "", "ICI, INF", "ICI", 2],
    ["BBB2002", "normal", "Base Inventada", 2, "", "ICI", "ICI", 2],
    ["CCC3003", "normal", "Cálculo Inventado", 3, "", "ICI", "ICI", 1],
    ["DDD4004", "normal", "Diseño Inventado", "ANA PEREZ", "", "ICI", "ICI", 1],  # caso límite (V-03)
    ["EEE5005", "normal", "Electivo Inventado", 5, "", "ICI", "ICI", ""],
    ["FIN100-14", "normal", "Finanzas Inventadas", 6, "", "ICI", "ICI", 1],
    ["IER010", "prestacion", "Inglés Inventado", 2, "", "ICI", "ICI", 1],
    ["MAT1002", "prestacion", "Matemática Inventada", 2, "", "ICI, INF", "ICI, INF", 3],
    ["AAA1001", "normal", "Repetida: vale la primera fila", 9, "", "", "", ""],
]

MALLAS = [
    ["Nombre", "Clave", "Cr.", "Pre-requisitos", "Semestre", "Homologaciones", "SeDicta?",
     "Se Dicta Homologable?", "Carrera", "prob_aprob", "CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"],
    ["Álgebra Inventada", "AAA1001", 4, "", 1, "XAA1001", "SI", "", "ICI", 0.8, 4, 2, 0, 0],
    ["Base Inventada", "BBB2002", 4, "AAA1001", 2, "", "SI", "", "ICI", 0.7, 4, 0, 0, 2],
    ["Cálculo Inventado", "CCC3003", 5, "", 3, "", "SI", "", "ICI", "0,65", 4, 2, 0, 2],
    ["Diseño Inventado", "DDD4004", 4, "BBB2002", 4, "", "SI", "", "ICI", 0.9, 4, 0, 0, 0],
    ["Electivo Inventado", "EEE5005", 4, "", 5, "", "SI", "", "ICI", "", 2, 0, 2, 0],
    ["Matemática Inventada", "MAT1002", 6, "", 2, "", "HOM", "MAT2002", "ICI", 0.5, 4, 2, 0, 0],
    ["Fecha en Semestre", "HHH8008", 4, "", dt.datetime(2026, 2, 3), "", "SI", "", "ICI", 0.5, 4, 0, 0, 0],
    ["Texto en Cr.", "JJJ9009", "cuatro", "", 3, "", "SI", "", "ICI", 0.5, 4, 0, 0, 0],
]

ALUMNOS = [
    ["rut", "carrera", "codigo", "claves_cursando", "claves_no_aprobadas", "opt_faltantes"],
    ["X1", "INGENIERÍA CIVIL INFORMÁTICA", "101-2", "AAA1001-1", "AAA1001, BBB2002, CCC3003", 4],
    ["X2", "INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", "BBB2002, CCC3003, DDD4004", 2],
    ["X3", "INGENIERÍA CIVIL INFORMÁTICA", "101-2", "BBB2002-1", "CCC3003, EEE5005, MAT1002", "1,5"],
    ["X4", "INGENIERÍA CIVIL INFORMÁTICA", "101-2", "", "AAA1001, MAT1002", dt.datetime(2026, 4, 1)],
]

DIRECTORIO = [
    ["Profesores", "Correos", "TIPO"],
    ["ANA PEREZ", "ana@ejemplo.invalid", "planta"],
    ["BRUNO DIAZ", "bruno@ejemplo.invalid", "agregado"],
    ["", "sin-nombre@ejemplo.invalid", "planta"],
]

PROFESORES_POR_ACTIVIDAD = [
    ["Paralelo", "Actividad", "Profesor"],
    ["AAA1001-1", "CATEDRA", "ANA PEREZ"],
    ["CCC3003-1", "Lab", "EVA LUNA"],
    ["GGG6006-1", "CATEDRA", "EVA LUNA"],
]

APROBACION = [
    ["Sigla", "Aprobación", "Secciones", "Paralelos"],
    ["AAA1001", 0.5, 2, 3],
    ["XAA1001", 0.7, 1, ""],
    ["BBB2002", 0.9, 1, 2],
    ["CCC3003", 1.5, 1, 1],
    ["OII", "", "", 1],
]


def libro() -> Workbook:
    wb = Workbook()
    hoja = wb.active
    hoja.title = "HorariosYSalas"
    for fila in horarios():
        hoja.append(fila)
    for nombre, filas in (("CursosYProfes", CURSOS), ("Asignaturas2026-2", ASIGNATURAS[:3]),
                          ("Asignaturas2027-1", ASIGNATURAS), ("MALLAS", MALLAS), ("ALUMNOS", ALUMNOS),
                          ("DIRECTORIO", DIRECTORIO), ("ProfesoresPorActividad", PROFESORES_POR_ACTIVIDAD),
                          ("AprobacionAnterior", APROBACION),
                          ("PREDICCION", [["rut", "asignaturas"], [1, "AAA1001, BBB2002"]]),
                          ("Tabla horarios", [["No se importa (V-18)"]])):
        h = wb.create_sheet(nombre)
        for fila in filas:
            h.append(fila)
    wb.properties.creator = "fixtures/importacion-a/generar.py"
    wb.properties.created = wb.properties.modified = FECHA_FIJA
    return wb


def guardar(destino: Path = DESTINO) -> None:
    """Guarda el libro con fechas fijas dentro del ZIP, para que el archivo sea reproducible."""
    crudo = io.BytesIO()
    libro().save(crudo)
    salida = io.BytesIO()
    with zipfile.ZipFile(crudo) as origen, zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as zip_out:
        for info in origen.infolist():
            datos = origen.read(info.filename)
            if info.filename == "docProps/core.xml":
                # openpyxl escribe la hora de guardado en «modified»: se fija.
                texto = datos.decode("utf-8")
                inicio = texto.find("<dcterms:modified")
                fin = texto.find("</dcterms:modified>")
                if inicio >= 0 and fin > inicio:
                    texto = (texto[:inicio] + '<dcterms:modified xsi:type="dcterms:W3CDTF">'
                             + FECHA_FIJA.strftime("%Y-%m-%dT%H:%M:%SZ") + texto[fin:])
                datos = texto.encode("utf-8")
            nueva = zipfile.ZipInfo(info.filename, date_time=FECHA_FIJA.timetuple()[:6])
            nueva.compress_type = zipfile.ZIP_DEFLATED
            zip_out.writestr(nueva, datos)
    destino.write_bytes(salida.getvalue())


if __name__ == "__main__":
    guardar()
    print(f"Escrito {DESTINO}")
