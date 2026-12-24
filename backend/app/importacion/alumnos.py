"""Los alumnos de un periodo, con su RUT, para el histórico (Sesión BD2, specs/alumnos-periodo/SPEC.md).

Va aparte de ``hojas.leer_alumnos``, que alimenta el escenario y el motor y no entrega el RUT (V-26). Ningún
aviso, error ni ``repr`` de aquí lleva el valor de una celda: solo la hoja y la celda.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from app.importacion.hojas import a_numero, buscar, encabezados_limpios, filas_de_alumnos, problema_de_tipo
from app.importacion.informe import Informe
from app.importacion.libro import (
    ArchivoDemasiadoGrande, ArchivoIlegible, Matriz, abrir_libro, celda, encabezado_normal, es_vacia, referencia,
)
from app.importacion.listas import elegir_hoja_asignaturas
from motor.catalogo import SIGLAS_CON_GUION, ParaleloInvalido, leer_paralelo
from motor.prediccion.lectura import carrera_de, lista_, texto_

HOJA = "ALUMNOS"
COLUMNA_PROMEDIO = "Prom. Ponderado"  # V-26; sin comprobar en un archivo (Histórico 8)
COLUMNA_INGRESO: str | None = None  # no se conoce (Histórico 8): mientras tanto, se da al cargar

_RUT = re.compile(r"0*([1-9][0-9]{0,7})-?([0-9K])")
_TERMINA_EN_MILES = re.compile(r"[.\s][0-9]{3}\s*$")  # «NN.NNN.NNN»: falta el dígito
_SIN_SEPARAR = re.compile(r"0*[1-9][0-9]{0,7}")  # 8 cifras o menos: con dígito, o con 8 y sin él


@dataclass(frozen=True, repr=False)
class Alumno:
    fila: int  # en la hoja, desde 0
    rut: str | None
    malla: str | None
    anio_ingreso: int | None
    promedio: float | None
    opt_faltantes: float
    cursa: tuple[tuple[str, str | None], ...]  # (asignatura, paralelo), en orden y con repetidos
    no_aprobadas: tuple[str, ...]

    def __repr__(self) -> str:
        return f"<Alumno de la fila {self.fila + 1}>"


@dataclass(repr=False)
class ResultadoAlumnos:
    informe: Informe
    alumnos: list[Alumno]
    planifica: str | None = None  # el periodo de «AsignaturasAAAA-N», si el libro es la planilla
    huella: str | None = None  # la pone la API, que tiene los bytes


def digito_verificador(numero: int) -> str:
    suma, factor = 0, 2
    while numero:
        numero, cifra = divmod(numero, 10)
        suma += cifra * factor
        factor = 2 if factor == 7 else factor + 1
    return "0123456789K0"[11 - suma % 11]


def normalizar_rut(v: Any) -> str | None:
    """«NNNNNNNN-D», o ``None`` si no es un RUT, le falta el dígito o no calza."""
    texto = _texto_de_rut(v)
    limpio = "".join(c for c in texto if c != "." and not c.isspace())
    if "-" not in limpio and _TERMINA_EN_MILES.search(texto):
        return None
    m = _RUT.fullmatch(limpio)
    return f"{m[1]}-{m[2]}" if m and digito_verificador(int(m[1])) == m[2] else None


def es_dudoso(v: Any) -> bool:
    """Un RUT de 8 cifras o menos, todas juntas: si le faltaba el dígito, calza por azar con el de otra persona (1 de 11)."""
    return _SIN_SEPARAR.fullmatch(_texto_de_rut(v).strip()) is not None


def _texto_de_rut(v: Any) -> str:
    """En mayúsculas, con un solo tipo de guion y sin caracteres invisibles; vacío si no puede ser un RUT."""
    if isinstance(v, bool) or not isinstance(v, (str, int, float)):
        return ""
    if isinstance(v, float):
        if not v.is_integer():
            return ""
        v = int(v)
    return "".join("-" if unicodedata.category(c) == "Pd" or c == "\u2212" else c
                   for c in unicodedata.normalize("NFKC", str(v)).upper() if unicodedata.category(c) != "Cf")


def importar_alumnos(contenido: bytes, columna_ingreso: str, columna_promedio: str | None = None,
                     siglas_con_guion: Sequence[str] = SIGLAS_CON_GUION) -> ResultadoAlumnos:
    """Lee el XLSX: la hoja ALUMNOS o, si no está, la única del libro."""
    informe = Informe()
    nada = ResultadoAlumnos(informe, [])
    siglas = tuple(siglas_con_guion)
    try:
        leer_paralelo("", siglas)
    except ValueError:
        informe.error("siglas_con_guion_invalida", "", "", "La lista de siglas con guion está mal escrita.")
        return nada

    def elegir(nombres: list[str]) -> set[str]:
        propias = [n for n in nombres if n.strip().casefold() == HOJA.casefold()]
        return set(propias[:1] or (nombres if len(nombres) == 1 else []))

    try:
        nombres, hojas = abrir_libro(contenido, elegir)
    except ArchivoDemasiadoGrande as e:
        informe.error("archivo_demasiado_grande", str(e), "", "El archivo tiene demasiadas celdas para cargarlo.")
        return nada
    except ArchivoIlegible:
        informe.error("archivo_ilegible", "", "", "El archivo no es un XLSX que se pueda leer.")
        return nada
    if not hojas:
        informe.error("hoja_faltante", HOJA, "", f"Falta la hoja «{HOJA}».")
        return nada
    (hoja, datos), = hojas.items()
    informe.hojas_no_leidas = [n for n in nombres if n != hoja]
    alumnos = _leer(datos, informe, hoja, columna_ingreso, columna_promedio, siglas)
    return ResultadoAlumnos(informe, alumnos if informe.cargada else [],
                            elegir_hoja_asignaturas(nombres)[-6:] or None)


def _leer(datos: Matriz, informe: Informe, hoja: str, columna_ingreso: str, columna_promedio: str | None,
          siglas: tuple[str, ...]) -> list[Alumno]:
    encabezados = encabezados_limpios(datos)
    ingreso = _columna(encabezados, columna_ingreso, informe, hoja, "el año de ingreso")
    promedio = _columna(encabezados, columna_promedio or COLUMNA_PROMEDIO, informe, hoja, "el promedio ponderado")
    leido = filas_de_alumnos(datos, informe, hoja)
    if leido is None or informe.errores:
        return []
    columnas, filas = leido
    conteo = informe.conteo(hoja)

    def avisar(nivel: Any, codigo: str, i: int, c: int, mensaje: str) -> None:
        informe.avisar(nivel, codigo, hoja, referencia(i, c), mensaje)

    for i in range(1, len(datos)):
        propias = [c for c in (0, promedio, ingreso) if not es_vacia(celda(datos[i], c))]
        if propias and all(es_vacia(celda(datos[i], c.indice)) for c in columnas):
            avisar("salto_fila", "dato_faltante", i, propias[0], "La fila no trae la carrera ni las asignaturas del alumno. Se "
                                                                 "saltó la fila.")
            conteo.filasSaltadas += 1

    def codigos(v: Any, i: int, c: int) -> list[str]:
        salida = []
        for cod in lista_(v):
            if not cod[0].isalpha():  # un trozo de otra cosa: toda sigla empieza con una letra
                avisar("advertencia", "paralelo_invalido", i, c, "Un código de la lista no es una asignatura. Se saltó ese código.")
            else:
                salida.append(cod)
        return salida

    alumnos: list[Alumno] = []
    vistos: dict[str, int] = {}
    escritos = 0
    for i, (carrera, codigo, cursando, no_aprobadas, optativos) in filas:
        crudo = celda(datos[i], 0)
        rut = normalizar_rut(crudo)
        escritos += not es_vacia(crudo)
        if rut is not None and rut in vistos:
            avisar("salto_fila", "rut_repetido", i, 0, f"El RUT ya estaba en {referencia(vistos[rut], 0)}; vale la primera "
                                                       "fila. Se saltó la fila.")
            conteo.filasCargadas -= 1
            conteo.filasSaltadas += 1
            continue
        if rut is not None:
            vistos[rut] = i
            if es_dudoso(crudo):
                avisar("advertencia", "rut_dudoso", i, 0, "El RUT es muy corto y viene sin guion: puede que le falte el dígito "
                                                          "verificador y sea el de otra persona. Se cargó; revisa la celda.")
        elif es_vacia(crudo):
            avisar("advertencia", "rut_vacio", i, 0, "Falta el RUT: el alumno se carga, pero no se le puede seguir entre periodos.")
        else:
            avisar("advertencia", "rut_invalido", i, 0, "El RUT está mal escrito o no calza con su dígito verificador: el alumno "
                                                        "se carga sin él y no se le puede seguir entre periodos.")
        malla = carrera_de(texto_(carrera), texto_(codigo))
        if malla is None:
            avisar("advertencia", "carrera_desconocida", i, columnas[0].indice, "No se reconoce la carrera: queda vacía.")
        anio = _numero(datos[i], ingreso, 1900, 2100, "El año de ingreso", avisar, i)
        if anio is not None and not anio.is_integer():
            avisar("advertencia", "tipo_invalido", i, ingreso, "El año de ingreso no es un año: queda vacío.")
            anio = None
        alumnos.append(Alumno(
            i, rut, malla, None if anio is None else int(anio),
            _numero(datos[i], promedio, 0, 100, "El promedio ponderado", avisar, i), a_numero(optativos) or 0.0,
            tuple(_cursa(codigos(cursando, i, columnas[2].indice), siglas,
                         lambda codigo, m, i=i: avisar("advertencia", codigo, i, columnas[2].indice, m))),
            tuple(dict.fromkeys(codigos(no_aprobadas, i, columnas[3].indice)))))
    if not alumnos:
        informe.error("sin_alumnos", hoja, "", "La hoja no tiene ningún alumno que se pueda cargar.")
    elif not vistos or len(vistos) * 2 < escritos:
        informe.error("rut_no_reconocido", hoja, "A1", "La primera columna no parece tener el RUT con su dígito verificador: menos "
                                                       "de la mitad son RUT válidos y distintos. No se cargó nada.")
    return alumnos


def _columna(encabezados: Sequence[Any], nombre: str, informe: Informe, hoja: str, que: str) -> int:
    """Su índice; la primera columna no cuenta, porque es el RUT. El error no repite ``nombre``: lo escribió una persona."""
    buscado = encabezado_normal(nombre)
    c = buscar(encabezados[1:], lambda h: h == buscado)
    if c < 0:
        informe.error("encabezado_faltante", hoja, "", f"La hoja no tiene, en la fila 1, la columna que se indicó para {que}.")
    return c + 1


def _numero(fila: list[Any], c: int, minimo: float, maximo: float, que: str, avisar: Any, i: int) -> float | None:
    """El número de esa celda, o ``None`` con su aviso. Una fecha no salta al alumno [PROP, V-27]."""
    v = celda(fila, c)
    problema = problema_de_tipo(v, "numero")
    n = None if problema else a_numero(v)
    if n is not None and not minimo <= n <= maximo:
        problema, n = "tipo_invalido", None
    if problema:
        que_tiene = "es una fecha" if problema == "fecha_en_celda" else f"no es un número entre {minimo} y {maximo}"
        avisar("advertencia", problema, i, c, f"{que} {que_tiene}: queda vacío.")
    return n


def _cursa(codigos: list[str], siglas: tuple[str, ...], avisar: Any) -> list[tuple[str, str | None]]:
    """El paralelo se lee como en el horario (modo v09), para que calcen."""
    salida: list[tuple[str, str | None]] = []
    for cod in codigos:
        if "-" not in cod or cod in siglas:  # «FIN100-14» es una asignatura (V-09)
            avisar("sin_paralelo", "Una asignatura que cursa no dice el paralelo: se guarda sin él.")
            salida.append((cod, None))
            continue
        try:
            lectura = leer_paralelo(cod, siglas)
        except ParaleloInvalido:
            lectura = None
        if lectura is None or not lectura.numero:
            avisar("paralelo_invalido", "Un paralelo que cursa está mal escrito. Se saltó ese paralelo.")
        else:
            salida.append((lectura.asignatura, lectura.id))
    return salida
