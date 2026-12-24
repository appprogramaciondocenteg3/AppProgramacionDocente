"""Hojas con encabezado en la fila 1: MALLAS, ALUMNOS, DIRECTORIO, ProfesoresPorActividad y
AprobacionAnterior. Se leen por encabezado (A3); una fila con un dato del tipo equivocado se
salta con aviso (V-03). specs/importacion/SPEC.md.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from app.importacion.informe import Informe
from app.importacion.libro import (
    Matriz, celda, encabezado_normal, es_fecha, es_numero_o_vacio, es_vacia, referencia, texto_de_celda,
    tipo_permitido,
)
from app.rut import trae_rut
from motor.catalogo import ParaleloInvalido, leer_paralelo, texto
from motor.diagnosticos import TIPOS_HORAS
from motor.prediccion.lectura import ALUMNOS_COLUMNAS, MALLAS_COLUMNAS, texto_

Tipo = Literal["texto", "numero", "libre"]
# (código, desplazamiento en la lista de columnas, mensaje) de una fila que no sirve
Problema = tuple[str, int, str]


@dataclass(frozen=True)
class Columna:
    nombre: str  # como se muestra en el informe y en la matriz limpia
    indice: int  # 0-based en la hoja
    tipo: Tipo = "libre"


def a_numero(v: Any) -> float | None:
    """Valor de una celda ya validada con ``es_numero_o_vacio`` → número; ``None`` si está vacía."""
    if es_vacia(v):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    return float(str(v).strip().replace(",", ".", 1))


def problema_de_tipo(v: Any, tipo: Tipo) -> str | None:
    """Código del problema de una celda con ese tipo de columna, o ``None`` si sirve."""
    if es_vacia(v):
        return None
    if es_fecha(v):
        return "fecha_en_celda"
    if not tipo_permitido(v) or isinstance(v, bool):
        return "tipo_invalido"
    if tipo == "texto" and not isinstance(v, str):
        return "tipo_invalido"
    if tipo == "numero" and not es_numero_o_vacio(v):
        return "tipo_invalido"
    return None


_ESPERA = {"texto": "un texto", "numero": "un número", "libre": "un texto o un número"}


def filtrar_filas(hoja: str, datos: Matriz, columnas: Sequence[Columna], informe: Informe,
                  extra: Callable[[int, list[Any]], Problema | None] | None = None,
                  con_texto: bool = True) -> list[tuple[int, list[Any]]]:
    """Filas desde la 2 con los valores de ``columnas``; salta con aviso las que no sirven.

    Las filas vacías en esas columnas no cuentan. ``extra`` revisa reglas propias de la hoja.
    Sin ``con_texto``, el aviso no copia el valor de la celda.
    """
    conteo = informe.conteo(hoja)
    filas: list[tuple[int, list[Any]]] = []
    for i in range(1, len(datos)):
        vals = [celda(datos[i], col.indice) for col in columnas]
        if all(es_vacia(v) for v in vals):
            continue
        problema: Problema | None = None
        for k, (col, v) in enumerate(zip(columnas, vals)):
            codigo = problema_de_tipo(v, col.tipo)
            if codigo:
                que = "una fecha" if codigo == "fecha_en_celda" else "un dato de otro tipo"
                problema = (codigo, k, f"La columna «{col.nombre}» tiene {que}; se espera {_ESPERA[col.tipo]}.")
                break
        if problema is None and extra is not None:
            problema = extra(i, vals)
        if problema:
            codigo, k, mensaje = problema
            informe.avisar("salto_fila", codigo, hoja, referencia(i, columnas[k].indice),
                           mensaje + " Se saltó la fila.", texto_de_celda(vals[k]) if con_texto else "")
            conteo.filasSaltadas += 1
            continue
        conteo.filasCargadas += 1
        filas.append((i, vals))
    return filas


def encabezados_limpios(datos: Matriz) -> list[Any]:
    """Fila 1 con las celdas de otro tipo vacías (no se pueden comparar)."""
    return [v if tipo_permitido(v) else "" for v in (datos[0] if datos else [])]


def buscar(encabezados: Sequence[Any], prueba: Callable[[str], bool]) -> int:
    """Primera columna cuyo encabezado normalizado cumple ``prueba``; −1 si no hay."""
    for c, v in enumerate(encabezados):
        if prueba(encabezado_normal(v)):
            return c
    return -1


def exigir(hoja: str, encabezados: Sequence[Any], nombres: Sequence[str], informe: Informe,
           exacto: bool = False) -> dict[str, int] | None:
    """Índice de cada encabezado obligatorio; si falta alguno, un error por cada uno y ``None``.

    ``exacto``: recortado y tal cual (como ``indice_columnas`` de la predicción); si no,
    sin tildes ni mayúsculas.
    """
    if exacto:
        limpios = [texto_(e) for e in encabezados]
        idx = {n: limpios.index(n) for n in nombres if n in limpios}
    else:
        normales = [encabezado_normal(e) for e in encabezados]
        idx = {n: normales.index(encabezado_normal(n)) for n in nombres if encabezado_normal(n) in normales}
    faltan = [n for n in nombres if n not in idx]
    for n in faltan:
        informe.error("encabezado_faltante", hoja, "",
                      f"La hoja «{hoja}» no tiene la columna «{n}» en la fila 1.")
    return None if faltan else idx


def _matriz(columnas: Sequence[Columna], filas: list[tuple[int, list[Any]]]) -> Matriz:
    return [[col.nombre for col in columnas]] + [vals for _, vals in filas]


# --- MALLAS y ALUMNOS (entradas de la predicción) ---

_TIPOS_MALLAS: dict[str, Tipo] = {"Clave": "texto", "Cr.": "numero", "Semestre": "numero", "prob_aprob": "numero"}
_TIPOS_ALUMNOS: dict[str, Tipo] = {"carrera": "texto", "claves_cursando": "texto",
                                   "claves_no_aprobadas": "texto", "opt_faltantes": "numero"}


def leer_mallas(datos: Matriz, informe: Informe, hoja: str = "MALLAS") -> Matriz | None:
    """MALLAS con las columnas de la predicción y las horas por tipo, si están."""
    enc = encabezados_limpios(datos)
    idx = exigir(hoja, enc, MALLAS_COLUMNAS, informe, exacto=True)
    if idx is None:
        return None
    columnas = [Columna(n, idx[n], _TIPOS_MALLAS.get(n, "libre")) for n in MALLAS_COLUMNAS]
    for t in TIPOS_HORAS:
        c = buscar(enc, lambda h, t=t: h == t)
        if c >= 0:
            columnas.append(Columna(t, c, "numero"))
    return _matriz(columnas, filtrar_filas(hoja, datos, columnas, informe))


def filas_de_alumnos(datos: Matriz, informe: Informe, hoja: str = "ALUMNOS"
                     ) -> tuple[list[Columna], list[tuple[int, list[Any]]]] | None:
    """Las 5 columnas de ALUMNOS y sus filas, cada una con su índice en la hoja. Los avisos no copian la
    celda: con las columnas corridas podría ser un RUT (V-26; specs/alumnos-periodo, sección 2). Por lo mismo
    se salta la fila que trae uno en estas columnas: la predicción mostraba la carrera, también al lector."""
    idx = exigir(hoja, encabezados_limpios(datos), ALUMNOS_COLUMNAS, informe, exacto=True)
    if idx is None:
        return None
    columnas = [Columna(n, idx[n], _TIPOS_ALUMNOS.get(n, "libre")) for n in ALUMNOS_COLUMNAS]
    return columnas, filtrar_filas(hoja, datos, columnas, informe, _rut_fuera_de_lugar, con_texto=False)


def _rut_fuera_de_lugar(i: int, vals: list[Any]) -> Problema | None:
    """V-03: un dato en la columna equivocada. Un número solo puede ser un RUT si es así de grande: «0,3333333» no lo es."""
    for k, (nombre, v) in enumerate(zip(ALUMNOS_COLUMNAS, vals, strict=True)):
        if isinstance(v, str) and _TIPOS_ALUMNOS.get(nombre) != "numero":
            es_rut = trae_rut(v)
        else:
            es_rut = abs(a_numero(v) or 0) >= 1_000_000
        if es_rut:
            return "tipo_invalido", k, f"La columna «{nombre}» tiene un dato que parece un RUT."
    return None


def leer_alumnos(datos: Matriz, informe: Informe, hoja: str = "ALUMNOS") -> Matriz | None:
    """ALUMNOS con sus 5 columnas: el RUT y lo demás no se leen. El RUT lo lee ``alumnos.py``, para el
    histórico; de aquí no sale, porque esto llega al escenario y al motor."""
    leido = filas_de_alumnos(datos, informe, hoja)
    return None if leido is None else _matriz(*leido)


# --- Hojas opcionales ---

def leer_directorio(datos: Matriz, informe: Informe, hoja: str = "DIRECTORIO") -> list[dict[str, str]]:
    """Nombre, correo y tipo de cada profesor, como ``pfLeerDirectorio_`` (por encabezado; sin nombre, se salta).

    Origen: PF_Todo.gs › pfLeerDirectorio_
    """
    enc = encabezados_limpios(datos)
    i_n = buscar(enc, lambda h: re.search("PROFESOR|NOMBRE", h) is not None)
    i_c = buscar(enc, lambda h: re.search("CORREO|MAIL", h) is not None)
    i_t = buscar(enc, lambda h: h == "TIPO")
    columnas = [Columna("Nombre", i_n if i_n >= 0 else 0)]
    if i_c >= 0:
        columnas.append(Columna("Correo", i_c))
    if i_t >= 0:
        columnas.append(Columna("Tipo", i_t))
    def revisar(i: int, vals: list[Any]) -> Problema | None:
        return None if texto(vals[0]) else ("dato_faltante", 0, "Falta el nombre del profesor.")

    salida = []
    for _, vals in filtrar_filas(hoja, datos, columnas, informe, revisar):
        nombre = texto(vals[0])
        salida.append({"nombre": nombre, "correo": texto(vals[1]) if i_c >= 0 else "",
                       "tipo": texto(vals[-1]).upper() if i_t >= 0 else ""})
    return salida


def leer_profesores_por_actividad(datos: Matriz, informe: Informe, siglas_con_guion: Sequence[str],
                                  hoja: str = "ProfesoresPorActividad") -> list[dict[str, Any]] | None:
    """V-10: una fila por (paralelo, actividad, profesor). El paralelo se lee en ``"v09"``."""
    idx = exigir(hoja, encabezados_limpios(datos), ("Paralelo", "Actividad", "Profesor"), informe)
    if idx is None:
        return None
    columnas = [Columna(n, idx[n], "texto") for n in ("Paralelo", "Actividad", "Profesor")]
    lecturas: dict[int, str] = {}

    def revisar(i: int, vals: list[Any]) -> Problema | None:
        try:
            lectura = leer_paralelo(vals[0], siglas_con_guion)
        except ParaleloInvalido as e:
            return "paralelo_invalido", 0, f"Paralelo mal escrito: {e.motivo}."
        if lectura is None:
            return "dato_faltante", 0, "Falta el paralelo o no se puede leer."
        if texto(vals[1]).upper() not in TIPOS_HORAS:
            return "actividad_desconocida", 1, "Actividad desconocida (se espera CATEDRA, AYUDANTIA, TALLER o LABORATORIO)."
        if not texto(vals[2]):
            return "dato_faltante", 2, "Falta el profesor."
        lecturas[i] = lectura.id
        return None

    return [{"paralelo": lecturas[i], "actividad": texto(vals[1]).upper(), "profesor": texto(vals[2]),
             "celda": referencia(i, columnas[0].indice)}
            for i, vals in filtrar_filas(hoja, datos, columnas, informe, revisar)]


def leer_aprobacion(datos: Matriz, informe: Informe,
                    hoja: str = "AprobacionAnterior") -> tuple[dict[str, list[float]], dict[str, int]] | None:
    """Componente G [PROP]: ``({sigla: [aprobación, secciones]}, {sigla: paralelos})``.

    Reemplaza a las constantes ``APROBACION_2026_1`` y ``PARALELOS_2026_1`` de ``test.gs``. Si
    una sigla se repite, vale la primera fila, con aviso.
    """
    enc = encabezados_limpios(datos)
    idx = exigir(hoja, enc, ("Sigla",), informe)
    if idx is None:
        return None
    columnas = [Columna("Sigla", idx["Sigla"], "texto")]
    for nombre in ("Aprobación", "Secciones", "Paralelos"):
        c = buscar(enc, lambda h, n=encabezado_normal(nombre): h == n)
        columnas.append(Columna(nombre, c if c >= 0 else -1, "numero"))
    vistas: set[str] = set()

    def revisar(i: int, vals: list[Any]) -> Problema | None:
        a, s, p = (a_numero(v) for v in vals[1:])
        if a is not None and not 0 <= a <= 1:
            return "tipo_invalido", 1, "La aprobación debe estar entre 0 y 1."
        for k, n in ((2, s), (3, p)):
            if n is not None and (n < 0 or not float(n).is_integer()):
                return "tipo_invalido", k, f"«{columnas[k].nombre}» debe ser un entero mayor o igual que 0."
        sigla = texto(vals[0])
        if sigla in vistas:
            return "sigla_repetida", 0, f"La sigla {sigla} ya estaba en una fila anterior; vale la primera."
        vistas.add(sigla)
        return None

    aprob: dict[str, list[float]] = {}
    paralelos: dict[str, int] = {}
    for _, vals in filtrar_filas(hoja, datos, columnas, informe, revisar):
        sigla = texto(vals[0])
        a, s, p = (a_numero(v) for v in vals[1:])
        if a is not None:
            aprob[sigla] = [a, int(s) if s is not None else 0]
        if p is not None:
            paralelos[sigla] = int(p)
    return aprob, paralelos
