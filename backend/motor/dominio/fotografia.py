"""Fotografía del semestre: qué paralelo toma cada alumno simulado (R-FOT-01 a R-FOT-03).

Variable más restringida primero, valor menos cargado primero, branch and bound sobre choques y,
si está activada, mejora local sobre ventanas que nunca agrega choques. Determinista con la semilla.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from motor.dominio.azar import barajar, mulberry32
from motor.dominio.catalogo import Catalogo
from motor.dominio.config import Config
from motor.dominio.formato import redondear_js
from motor.dominio.semana import TOTAL_BLOQUES
from motor.dominio.ventanas import ceros, sumar_bloques, ventana_de_conteos

Ocupacion = dict[str, int]  # paralelo → alumnos simulados inscritos


@dataclass(frozen=True)
class Fotografia:
    alumnos: list[list[str]]  # paralelos de cada alumno, en el orden en que se asignaron
    ocupacion: Ocupacion


@dataclass
class _Mejor:
    choques: float
    camino: dict[str, str] | None


def _backtrack(pos: int, mascara: int, choques: int, camino: dict[str, str], cursos: Sequence[str],
               asignatura_paralelos: Mapping[str, Sequence[str]], bloques_por_paralelo: Mapping[str, Sequence[int]],
               ocupacion: Mapping[str, int], mejor: _Mejor) -> None:
    """Branch and bound sobre choques: guarda el primer camino con menos choques que el mejor.

    El código antiguo usa dos máscaras de 32 bits porque JS trunca a 32 bits; aquí un ``int`` de
    Python guarda los 35 bloques en una sola máscara, con el mismo resultado.

    Origen: PF_Todo.gs › pfBacktrack_
    """
    if pos >= len(cursos):
        mejor.choques = choques
        mejor.camino = camino
        return
    curso = cursos[pos]
    paralelos = sorted(asignatura_paralelos[curso], key=lambda p: ocupacion.get(p, 0))
    for idp in paralelos:
        cp, nueva = 0, mascara
        for b in bloques_por_paralelo.get(idp, ()):
            if not 0 <= b < TOTAL_BLOQUES:
                continue
            if (nueva >> b) & 1:
                cp += 1
            nueva |= 1 << b
        if choques + cp >= mejor.choques:
            continue
        _backtrack(pos + 1, nueva, choques + cp, {**camino, curso: idp}, cursos, asignatura_paralelos,
                   bloques_por_paralelo, ocupacion, mejor)


def _busqueda_local(cursos: Sequence[str], asignacion: dict[str, str], conteos: list[int], ocupacion: Ocupacion,
                    asignatura_paralelos: Mapping[str, Sequence[str]],
                    bloques_por_paralelo: Mapping[str, Sequence[int]], ventana_ideal: float,
                    rnd: Callable[[], float]) -> None:
    """Hill climbing sobre la ventana penalizada que nunca acepta un choque nuevo (R-FOT-03).

    Origen: PF_Todo.gs › pfBusquedaLocal_
    """
    orden = barajar(list(cursos), rnd)
    mejora = True
    while mejora:
        mejora = False
        for curso in orden:
            actual = asignacion.get(curso)
            if not actual:
                continue
            v_actual = ventana_de_conteos(conteos, ventana_ideal)
            bloques_actuales = bloques_por_paralelo.get(actual, [])
            sumar_bloques(conteos, bloques_actuales, -1)
            aceptado = False
            for nuevo in asignatura_paralelos.get(curso, []):
                if nuevo == actual:
                    continue
                bn = bloques_por_paralelo.get(nuevo, [])
                if any(0 <= b < len(conteos) and conteos[b] > 0 for b in bn):
                    continue
                sumar_bloques(conteos, bn, 1)
                if ventana_de_conteos(conteos, ventana_ideal) < v_actual:
                    asignacion[curso] = nuevo
                    ocupacion[actual] = ocupacion.get(actual, 0) - 1
                    ocupacion[nuevo] = ocupacion.get(nuevo, 0) + 1
                    mejora = aceptado = True
                    break
                sumar_bloques(conteos, bn, -1)
            if not aceptado:
                sumar_bloques(conteos, bloques_actuales, 1)


def asignar_alumno(asignaturas: Sequence[str], asignatura_paralelos: Mapping[str, Sequence[str]],
                   bloques_por_paralelo: Mapping[str, Sequence[int]], ocupacion: Ocupacion, config: Config,
                   rnd: Callable[[], float]) -> list[str]:
    """Elige paralelo para cada asignatura de un alumno y lo suma en ``ocupacion``.

    Sirve para la fotografía entera y para reubicar a un alumno tras mover una clase.

    Origen: PF_Todo.gs › pfAsignarAlumno_
    """
    cursos = [a for a in asignaturas if asignatura_paralelos.get(a)]
    if not cursos:
        return []
    cursos.sort(key=lambda a: len(asignatura_paralelos[a]))  # estable, como Array.prototype.sort

    mejor = _Mejor(choques=float("inf"), camino=None)
    _backtrack(0, 0, 0, {}, cursos, asignatura_paralelos, bloques_por_paralelo, ocupacion, mejor)
    camino = mejor.camino or {}

    asignacion: dict[str, str] = {}
    conteos = ceros()
    for curso in cursos:
        idp = camino.get(curso)
        if not idp:
            continue
        asignacion[curso] = idp
        ocupacion[idp] = ocupacion.get(idp, 0) + 1
        sumar_bloques(conteos, bloques_por_paralelo.get(idp), 1)

    if config.usar_busqueda_local:
        _busqueda_local(cursos, asignacion, conteos, ocupacion, asignatura_paralelos, bloques_por_paralelo,
                        config.ventana_ideal, rnd)

    return [asignacion[c] for c in cursos if asignacion.get(c)]


def construir_fotografia(cursos: Sequence[Sequence[str]], catalogo: Catalogo, config: Config) -> Fotografia:
    """Origen: PF_Todo.gs › pfConstruirFotografia_"""
    ocupacion: Ocupacion = dict.fromkeys(catalogo.paralelos, 0)
    rnd = mulberry32(config.semilla)
    alumnos = [asignar_alumno(c or [], catalogo.asignatura_paralelos, catalogo.bloques_por_paralelo, ocupacion,
                              config, rnd) for c in cursos]
    return Fotografia(alumnos, ocupacion)


def ocupacion_desde_fotografia(alumnos: Sequence[Sequence[str]]) -> Ocupacion:
    """Origen: PF_Todo.gs › pfOcupacionDesdeFotografia_"""
    ocupacion: Ocupacion = {}
    for paralelos in alumnos:
        for p in paralelos:
            ocupacion[p] = ocupacion.get(p, 0) + 1
    return ocupacion


def ocupacion_completa(catalogo: Catalogo, alumnos: Sequence[Sequence[str]]) -> Ocupacion:
    """Inscritos por paralelo, con 0 para los del catálogo sin alumnos.

    Origen: PF_Todo.gs › pfOcupacionCompleta_
    """
    return {**dict.fromkeys(catalogo.paralelos, 0), **ocupacion_desde_fotografia(alumnos)}


def estimacion(ocupacion: Mapping[str, int], paralelo: str, replicas: int) -> int | None:
    """Alumnos estimados de un paralelo (la Est. de la grilla): ``Math.round(ocupación / R)``.

    ``None`` si la fotografía no conoce el paralelo. Origen: PF_Todo.gs › pfEstimacionesPorFila_ (R-GUA-04)
    """
    if paralelo not in ocupacion:
        return None
    return redondear_js(ocupacion[paralelo] / (replicas or 1))


def cambiar_ocupacion(ocupacion: Ocupacion, paralelos: Sequence[str], signo: int) -> None:
    """Origen: PF_Todo.gs › pfCambiarOcupacion_"""
    for p in paralelos:
        ocupacion[p] = ocupacion.get(p, 0) + signo


_DIGITOS_36 = "0123456789abcdefghijklmnopqrstuvwxyz"


def _base36(n: int) -> str:
    """``n.toString(36)`` de JS para un entero no negativo."""
    salida = ""
    while True:
        n, r = divmod(n, 36)
        salida = _DIGITOS_36[r] + salida
        if n == 0:
            return salida


def codificar(alumnos: Sequence[Sequence[str]]) -> str:
    """Texto PF1 de la fotografía: lista de paralelos y, por alumno, el código de cada uno en base 36.

    Es la huella que compara la paridad (G-04, G-05).

    Origen: PF_Todo.gs › pfCodificarFotografia_
    """
    ids: dict[str, int] = {}
    for paralelos in alumnos:
        for p in paralelos:
            ids.setdefault(p, len(ids))
    ancho = 2 if len(ids) <= 1296 else 3
    filas = ["".join(_base36(ids[p]).rjust(ancho, "0") for p in paralelos) for paralelos in alumnos]
    return f"PF1;{ancho};{len(alumnos)};{','.join(ids)}\n{','.join(filas)}"
