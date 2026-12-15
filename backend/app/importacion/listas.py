"""Listas del semestre: Asignaturas⟨año⟩-⟨n⟩ y CursosYProfes, por encabezado y en modo ``"v09"``.

Reproduce las reglas [OBS] de ``pfListasSemestre_`` (sin su caché): primera fila de cada
clave, claves en el orden de ``sort()`` de JS, cursos de otras escuelas con tipo
«OTRAS ESCUELAS». Lo que el código antiguo se tragaba con ``try/catch`` va al informe (V-03).
specs/importacion/SPEC.md.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from app.importacion.hojas import Columna, Problema, buscar, encabezados_limpios, exigir, filtrar_filas
from app.importacion.informe import Informe
from app.importacion.libro import Matriz
from motor.catalogo import LecturaParalelo, ParaleloInvalido, leer_paralelo, texto
from motor.formato import ESPACIO_JS, orden_utf16_js

# \d y $ como en JS: solo dígitos ASCII y fin del texto (no antes de un salto de línea final).
_HOJA_ASIGNATURAS = re.compile(r"^Asignaturas" + ESPACIO_JS + r"*[0-9]{4}-[0-9]\Z")
_ESPACIOS = re.compile(ESPACIO_JS)
PARALELOS_ANIO = re.compile(r"^PARALELOS \d{4}$")


def elegir_hoja_asignaturas(nombres: Sequence[str]) -> str:
    """Con «auto»: entre las hojas que calzan con ``^Asignaturas\\s*\\d{4}-\\d$``, la de nombre
    mayor sin espacios (orden UTF-16); con empate, la primera. ``""`` si no hay.

    Origen: PF_Todo.gs › pfNombreHojaAsignaturas_
    """
    mejor = ""
    for n in nombres:
        if _HOJA_ASIGNATURAS.match(n) and orden_utf16_js(_ESPACIOS.sub("", n)) > orden_utf16_js(_ESPACIOS.sub("", mejor)):
            mejor = n
    return mejor


def _lista(v: Any) -> list[str]:
    """«ICD, ICI, INF» → ``["ICD", "ICI", "INF"]``: por comas, recortado y sin vacíos."""
    return [x for x in (texto(p) for p in texto(v).split(",")) if x]


def listas_vacias() -> dict[str, Any]:
    return {"hoja": "", "asignaturas": [], "nombres": {}, "semestres": {}, "carreras": {}, "tipos": {},
            "audiencias": {}, "horas": {}, "paralelos": [], "profesoresCursos": {}}


def leer_asignaturas(datos: Matriz, informe: Informe, hoja: str) -> tuple[Matriz, dict[str, Any]] | None:
    """Hoja de asignaturas → matriz limpia (solo las columnas leídas) y sus listas.

    Origen: PF_Todo.gs › pfLeerAsignaturasSemestre_ (por encabezado en vez de por letra)
    """
    enc = encabezados_limpios(datos)
    idx = exigir(hoja, enc, ("Clave",), informe)
    if idx is None:
        return None
    opcionales = (
        ("Tipo", lambda h: h == "TIPO", "libre"),
        ("Nombre", lambda h: h.startswith("NOMBRE"), "libre"),
        ("Semestre", lambda h: h.startswith("SEM"), "numero"),
        ("Carreras", lambda h: h.startswith("CARRERA"), "libre"),
        ("Audiencias", lambda h: h.startswith("AUDIENCIA"), "libre"),
        ("Paralelos", lambda h: PARALELOS_ANIO.match(h) is not None, "numero"),
    )
    columnas = [Columna("Clave", idx["Clave"], "texto")]
    for nombre, prueba, tipo in opcionales:
        c = buscar(enc, prueba)
        if c >= 0:
            # La columna de paralelos conserva su encabezado («Paralelos 2026»): G la busca por él.
            columnas.append(Columna(texto(enc[c]) if nombre == "Paralelos" else nombre, c, tipo))  # type: ignore[arg-type]
    filas = filtrar_filas(hoja, datos, columnas, informe)
    pos = {col.nombre: k for k, col in enumerate(columnas)}
    listas = listas_vacias()
    listas["hoja"] = hoja
    vistos: set[str] = set()
    for _, vals in filas:
        k = texto(vals[0])
        if not k or k in vistos:
            continue
        vistos.add(k)
        listas["asignaturas"].append(k)
        if "Nombre" in pos:
            listas["nombres"][k] = texto(vals[pos["Nombre"]])
        if "Semestre" in pos:
            listas["semestres"][k] = texto(vals[pos["Semestre"]])
        if "Carreras" in pos:
            listas["carreras"][k] = _lista(vals[pos["Carreras"]])
        if "Tipo" in pos:
            listas["tipos"][k] = texto(vals[pos["Tipo"]]).upper()
        if "Audiencias" in pos:
            listas["audiencias"][k] = _lista(vals[pos["Audiencias"]])
    listas["asignaturas"].sort(key=orden_utf16_js)
    return [[col.nombre for col in columnas]] + [vals for _, vals in filas], listas


def leer_cursos(datos: Matriz, informe: Informe, siglas_con_guion: Sequence[str],
                hoja: str = "CursosYProfes") -> tuple[Matriz, list[tuple[LecturaParalelo | None, list[Any]]]] | None:
    """CursosYProfes → matriz limpia y, por fila válida, su lectura ``"v09"`` y sus valores.

    Columnas: ``Clave``, ``Paralelo`` (obligatorias); el primer encabezado con NOMBRE, el
    primero que empieza con CARRERA y con SEM, y ``Profesores``.
    """
    enc = encabezados_limpios(datos)
    idx = exigir(hoja, enc, ("Clave", "Paralelo"), informe)
    if idx is None:
        return None
    columnas = [Columna("Clave", idx["Clave"], "libre"), Columna("Paralelo", idx["Paralelo"], "texto")]
    for nombre, prueba in (("Nombre", lambda h: "NOMBRE" in h), ("Carrera", lambda h: h.startswith("CARRERA")),
                           ("Sem", lambda h: h.startswith("SEM")), ("Profesores", lambda h: h == "PROFESORES")):
        c = buscar(enc, prueba)
        if c >= 0:
            columnas.append(Columna(nombre, c, "libre"))
    lecturas: dict[int, LecturaParalelo | None] = {}

    def revisar(i: int, vals: list[Any]) -> Problema | None:
        try:
            lecturas[i] = leer_paralelo(vals[1], siglas_con_guion)
        except ParaleloInvalido as e:
            return "paralelo_invalido", 1, f"Paralelo mal escrito: {e.motivo}."
        return None

    filas = filtrar_filas(hoja, datos, columnas, informe, revisar)
    pos = {col.nombre: k for k, col in enumerate(columnas)}
    leidas = [(lecturas[i], {n: vals[k] for n, k in pos.items()}) for i, vals in filas]
    return [[col.nombre for col in columnas]] + [vals for _, vals in filas], leidas  # type: ignore[return-value]


def completar_con_cursos(listas: dict[str, Any], cursos: list[tuple[LecturaParalelo | None, dict[str, Any]]],
                         con_hoja_asignaturas: bool) -> None:
    """Paralelos y profesores de CursosYProfes y, si hay hoja de asignaturas, los cursos que no
    están en ella (de otras escuelas), con su nombre, semestre y carreras.

    Origen: PF_Todo.gs › pfLeerParalelosCursos_, pfProfesoresDeCursos_ y pfSumarCursosFueraDeLista_
    """
    paralelos: list[str] = []
    for lectura, fila in cursos:
        if lectura is not None and lectura.id not in paralelos:
            paralelos.append(lectura.id)
        t = texto(fila.get("Profesores"))
        if lectura is not None and t:
            listas["profesoresCursos"][lectura.id] = t
    listas["paralelos"] = sorted(paralelos, key=orden_utf16_js)
    if not con_hoja_asignaturas:
        return
    ya = set(listas["asignaturas"])
    for lectura, fila in cursos:
        k = lectura.asignatura if lectura is not None else texto(fila.get("Clave")).upper()
        if not k or k in ya:
            continue
        ya.add(k)
        listas["asignaturas"].append(k)
        if "Nombre" in fila:
            listas["nombres"][k] = texto(fila["Nombre"])
        if "Sem" in fila and texto(fila["Sem"]):
            listas["semestres"][k] = texto(fila["Sem"])
        if "Carrera" in fila:
            listas["carreras"][k] = _lista(fila["Carrera"])
        listas["tipos"][k] = "OTRAS ESCUELAS"
    listas["asignaturas"].sort(key=orden_utf16_js)
