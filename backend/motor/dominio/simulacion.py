"""Simulación completa de un horario: todo lo que la app calcula al cargar o al repartir de nuevo.

Origen: PF_App.html › simularCompleto y repartirDeNuevo (R-MOV-06, R-MOV-09).
"""

from collections.abc import Sequence
from dataclasses import dataclass

from motor.dominio.catalogo import Catalogo, construir_catalogo, cursos_por_alumno
from motor.dominio.config import Config
from motor.dominio.fotografia import Fotografia, Ocupacion, construir_fotografia, ocupacion_completa
from motor.dominio.metricas import Estado, Razones, estado_desde_fotografia, razones
from motor.dominio.modelo import DatosSemestre
from motor.dominio.movimientos import Contexto, construir_contexto
from motor.dominio.recursos import Recursos, construir_recursos
from motor.dominio.resumen import Resumen, armar_resumen
from motor.dominio.semana import id_bloque


@dataclass(frozen=True)
class Simulacion:
    catalogo: Catalogo
    cursos: list[list[str]]
    fotografia: Fotografia
    ocupacion: Ocupacion  # con 0 para los paralelos sin alumnos
    estado: Estado
    resumen: Resumen
    razones: Razones
    recursos: Recursos
    contexto: Contexto


def bloques_protegidos(datos: DatosSemestre) -> frozenset[int]:
    """Origen: PF_Todo.gs › pfIdsBloques_ sobre config.bloquesProtegidos, ahora marcados en los datos."""
    return frozenset(i for b in datos.bloques if b.protegido and (i := id_bloque(b.etiqueta)) is not None)


def simular(datos: DatosSemestre, config: Config) -> Simulacion:
    """Catálogo, fotografía con la semilla, estado, resumen por semestre, razones, recursos y contexto."""
    catalogo = construir_catalogo(datos, config)
    cursos = cursos_por_alumno(datos.prediccion, catalogo, config)
    foto = construir_fotografia(cursos, catalogo, config)
    ocupacion = ocupacion_completa(catalogo, foto.alumnos)
    estado = estado_desde_fotografia(foto.alumnos, catalogo.bloques_por_paralelo, config.ventana_ideal)
    resumen = armar_resumen(catalogo, ocupacion, estado, config.replicas, config.usar_busqueda_local, 8, foto.alumnos)
    recursos = construir_recursos(datos, catalogo)
    contexto = construir_contexto(catalogo, foto.alumnos, config, recursos, bloques_protegidos(datos))
    return Simulacion(catalogo, cursos, foto, ocupacion, estado, resumen, razones(catalogo, ocupacion, estado, config),
                      recursos, contexto)


def alumnos_que_cambian(antes: Sequence[Sequence[str]], despues: Sequence[Sequence[str]]) -> int:
    """Cuántos alumnos simulados tienen otros paralelos tras repartir de nuevo. Origen: repartirDeNuevo"""
    return sum(1 for i, ps in enumerate(despues) if list(ps) != list(antes[i] if i < len(antes) else []))
