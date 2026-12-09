"""Métricas de una fotografía: estado agregado, desbalance entre paralelos y razones de la FO (R-MET).

Todas las cifras van en alumnos simulados; el resumen y la interfaz dividen por las réplicas (R).
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from motor.dominio.catalogo import Catalogo
from motor.dominio.config import Config
from motor.dominio.formato import redondear_js
from motor.dominio.ventanas import choques, ventana, ventana_cruda


@dataclass
class MetricasAlumno:
    ventana: float
    ventana_cruda: int
    choques: int


@dataclass
class Estado:
    """Totales más histogramas. Un movimiento se aplica restando de una casilla y sumando en otra."""

    tot_ventana: float = 0
    tot_ventana_cruda: int = 0
    tot_choques: int = 0
    con_carga: int = 0
    hist_ventana_cruda: dict[int, int] = field(default_factory=dict)
    hist_choques: dict[int, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Desbalance:
    sigma: float
    media: float
    cv: float
    total: int
    ideal: float
    paralelos: int


@dataclass(frozen=True)
class Razones:
    """Los dos factores de la FO, para compararse con lo que reporta la planilla."""

    ratio_desbalance: float
    ratio_ventana: float
    fo_total: float
    choques: int
    con_carga: int


@dataclass(frozen=True)
class FilaDistribucion:
    valor: int
    alumnos: int
    acumulado: int
    porcentaje: float


def bloques_de_alumno(paralelos: Sequence[str], bloques_por_paralelo: Mapping[str, Sequence[int]]) -> list[int]:
    """Origen: PF_Todo.gs › pfBloquesDeAlumno_"""
    return [b for p in paralelos for b in bloques_por_paralelo.get(p, ())]


def metricas_alumno(paralelos: Sequence[str], bloques_por_paralelo: Mapping[str, Sequence[int]],
                    ventana_ideal: float | None) -> MetricasAlumno:
    """Las tres cifras que definen a un alumno dentro de un horario. Origen: PF_Todo.gs › pfMetricasAlumno_"""
    bloques = bloques_de_alumno(paralelos, bloques_por_paralelo)
    return MetricasAlumno(ventana(bloques, ventana_ideal), ventana_cruda(bloques), choques(bloques))


def sumar_alumno(estado: Estado, m: MetricasAlumno, signo: int) -> None:
    """Suma (signo 1) o resta (signo −1) un alumno con carga del estado."""
    estado.con_carga += signo
    estado.tot_ventana += signo * m.ventana
    estado.tot_ventana_cruda += signo * m.ventana_cruda
    estado.tot_choques += signo * m.choques
    estado.hist_ventana_cruda[m.ventana_cruda] = estado.hist_ventana_cruda.get(m.ventana_cruda, 0) + signo
    estado.hist_choques[m.choques] = estado.hist_choques.get(m.choques, 0) + signo


def estado_desde_fotografia(alumnos: Sequence[Sequence[str]], bloques_por_paralelo: Mapping[str, Sequence[int]],
                            ventana_ideal: float | None) -> Estado:
    """Origen: PF_Todo.gs › pfEstadoDesdeFotografia_"""
    estado = Estado()
    for paralelos in alumnos:
        if paralelos:
            sumar_alumno(estado, metricas_alumno(paralelos, bloques_por_paralelo, ventana_ideal), 1)
    return estado


def desbalance_asignatura(paralelos: Sequence[str], ocupacion: Mapping[str, int], cv_ideal: float) -> Desbalance:
    """Desviación estándar (poblacional) de los inscritos entre los paralelos de una asignatura.

    Origen: PF_Todo.gs › pfDesbalanceAsignatura_
    """
    n = len(paralelos)
    if n <= 1:
        return Desbalance(sigma=0, media=0, cv=0, total=0, ideal=0, paralelos=n)
    inscritos = [ocupacion.get(p, 0) for p in paralelos]
    total = 0
    for v in inscritos:
        total += v
    media = total / n
    varianza = 0.0
    for v in inscritos:
        d = v - media
        varianza += d * d  # Math.pow(x, 2) da exactamente x · x
    sigma = math.sqrt(varianza / n)
    return Desbalance(sigma=sigma, media=media, total=total, paralelos=n,
                      cv=sigma / media if media > 0 else 0, ideal=media * cv_ideal)


def desbalance_promedio(catalogo: Catalogo, ocupacion: Mapping[str, int]) -> float:
    """Desviación promedio entre paralelos, solo de las asignaturas con dos o más.

    Origen: PF_Todo.gs › pfDesbalancePromedio_
    """
    suma, n = 0.0, 0
    for a in catalogo.asignaturas:
        ps = catalogo.asignatura_paralelos.get(a, [])
        if len(ps) < 2:
            continue
        suma += desbalance_asignatura(ps, ocupacion, 0).sigma
        n += 1
    return suma / n if n else 0


def razones(catalogo: Catalogo, ocupacion: Mapping[str, int], estado: Estado, config: Config) -> Razones:
    """Origen: PF_Todo.gs › pfRazones_"""
    suma_real, suma_ideal = 0.0, 0.0
    for a in catalogo.asignaturas:
        d = desbalance_asignatura(catalogo.asignatura_paralelos.get(a, []), ocupacion, config.cv_ideal)
        suma_real += d.sigma
        suma_ideal += d.ideal
    n = len(catalogo.asignaturas) or 1
    desbalance_real = suma_real / n
    desbalance_ideal = suma_ideal / n
    ratio_desbalance = (desbalance_real / max(desbalance_ideal, 1e-6)) ** config.alfa
    ratio_ventana = estado.tot_ventana / max(estado.con_carga * config.ventana_ideal, 1e-6)
    return Razones(ratio_desbalance, ratio_ventana, ratio_desbalance * ratio_ventana, estado.tot_choques,
                   estado.con_carga)


def distribucion(histograma: Mapping[int, int], total: int) -> list[FilaDistribucion]:
    """Distribución acumulada: «cuántos alumnos con 5 ventanas o menos».

    Origen: PF_Todo.gs › pfDistribucion_
    """
    acumulado, filas = 0, []
    for valor in sorted(histograma):
        acumulado += histograma[valor]
        porcentaje = redondear_js(acumulado / total * 1000) / 10 if total > 0 else 0
        filas.append(FilaDistribucion(valor, histograma[valor], acumulado, porcentaje))
    return filas
