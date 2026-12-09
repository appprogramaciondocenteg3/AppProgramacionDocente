"""Casos de uso de un escenario: importar, consultar, evaluar, sugerir, aplicar y exportar.

Uno por clase, con sus dependencias (puertos) por constructor. Las cifras de alumnos van en alumnos
simulados; la interfaz divide por R.
"""

from dataclasses import dataclass

from motor.aplicacion.errores import ClaseNoEncontrada, ConflictoDeVersion, EscenarioNoEncontrado
from motor.aplicacion.escenario import Escenario
from motor.aplicacion.puertos.archivos import FormatoExportacion, FuenteDatosSemestre, Problema
from motor.aplicacion.puertos.escenarios import EscritorEscenarios, LectorEscenarios
from motor.dominio.cambios import mover_clase
from motor.dominio.catalogo import Entrada, config_con_listas
from motor.dominio.config import Config
from motor.dominio.fotografia import estimacion
from motor.dominio.movimientos import ResumenMovimiento, evaluar_destino, sugerencias
from motor.dominio.normalizacion import es_externo, normalizar_paralelo
from motor.dominio.salas import SalaLibre, etiqueta_de_id, salas_libres
from motor.dominio.simulacion import alumnos_que_cambian, simular


def _obtener(lector: LectorEscenarios, id_escenario: str) -> Escenario:
    escenario = lector.obtener(id_escenario)
    if escenario is None:
        raise EscenarioNoEncontrado(id_escenario)
    return escenario


def _entrada(escenario: Escenario, paralelo: str, bloque: int) -> Entrada:
    """La clase del paralelo en ese bloque (la de la sala real, no la réplica)."""
    for e in escenario.simulacion.catalogo.entradas:
        if e.paralelo == paralelo and e.bloque == bloque and not e.replica:
            return e
    raise ClaseNoEncontrada(f"{paralelo} no tiene clase en ese bloque.")


def _estudiantes(escenario: Escenario, entrada: Entrada) -> int | None:
    """Est. de la clase, si es un número positivo. Origen: PF_Todo.gs › pfEstudiantesDeCelda_

    Si la clase no trae Est. (la importación no la trae: se calcula, ver specs/importacion), se usa
    la estimación de la fotografía vigente, que es lo que la planilla muestra tras guardar (R-GUA-04).
    """
    etiqueta = etiqueta_de_id(escenario.datos, entrada.bloque)
    est = next((c.est for c in escenario.datos.clases if c.bloque == etiqueta and c.sala == entrada.sala_columna), None)
    if est is None:
        est = estimacion(escenario.simulacion.ocupacion, entrada.paralelo, escenario.config.replicas)
    return est if est is not None and est > 0 else None


@dataclass(frozen=True)
class ResultadoImportacion:
    escenario: Escenario | None  # None si algún problema bloquea
    informe: list[Problema]


class ImportarDatos:
    """Lee una importación y, si nada bloquea, crea el escenario con su fotografía."""

    def __init__(self, escritor: EscritorEscenarios) -> None:
        self._escritor = escritor

    def ejecutar(self, fuente: FuenteDatosSemestre, config: Config) -> ResultadoImportacion:
        lectura = fuente.leer()
        if lectura.bloquea or lectura.datos is None:
            return ResultadoImportacion(None, lectura.informe)
        config = config_con_listas(lectura.datos, config)
        escenario = self._escritor.agregar(lectura.datos, config, simular(lectura.datos, config))
        return ResultadoImportacion(escenario, lectura.informe)


class ConsultarEscenario:
    def __init__(self, lector: LectorEscenarios) -> None:
        self._lector = lector

    def ejecutar(self, id_escenario: str) -> Escenario:
        return _obtener(self._lector, id_escenario)


@dataclass(frozen=True)
class Evaluacion:
    """Vista previa de un movimiento: deltas, avisos y salas libres en el destino."""

    resumen: ResumenMovimiento
    salas: list[SalaLibre]
    estudiantes: int | None


class EvaluarMovimiento:
    def __init__(self, lector: LectorEscenarios) -> None:
        self._lector = lector

    def ejecutar(self, id_escenario: str, paralelo: str, desde: int, hasta: int, reubicar: bool = True) -> Evaluacion:
        escenario = _obtener(self._lector, id_escenario)
        entrada = _entrada(escenario, paralelo, desde)
        sim = escenario.simulacion
        resumen = evaluar_destino(sim.estado, sim.contexto, paralelo, desde, hasta, reubicar)
        estudiantes = _estudiantes(escenario, entrada)
        return Evaluacion(resumen, salas_libres(escenario.datos, hasta, entrada.sala_columna, estudiantes), estudiantes)


class SugerirDestinos:
    """Los destinos de una clase, ordenados (R-MOV-05). Los cursos de servicio no reciben (R-MOV-01)."""

    def __init__(self, lector: LectorEscenarios) -> None:
        self._lector = lector

    def ejecutar(self, id_escenario: str, paralelo: str, desde: int, reubicar: bool = True,
                 limite: int = 35) -> list[ResumenMovimiento]:
        escenario = _obtener(self._lector, id_escenario)
        _entrada(escenario, paralelo, desde)
        if es_externo(paralelo):
            return []
        sim = escenario.simulacion
        return sugerencias(sim.estado, sim.contexto, paralelo, desde, limite, reubicar)


@dataclass(frozen=True)
class ResultadoAplicacion:
    escenario: Escenario
    alumnos_que_cambian: int  # alumnos simulados con otros paralelos tras repartir de nuevo
    delta_alumnos_con_choque: float  # por semestre (ya dividido por R), contra la simulación anterior
    nota_replica: str


class AplicarMovimiento:
    """Mueve la clase y reparte de nuevo a todos los alumnos (R-MOV-09; supuesto de V-08 [PROP]).

    Los conflictos no impiden aplicar (supuesto de V-07 [PROP]); las validaciones de R-MOV-10 sí.
    """

    def __init__(self, lector: LectorEscenarios, escritor: EscritorEscenarios) -> None:
        self._lector = lector
        self._escritor = escritor

    def ejecutar(self, id_escenario: str, version: int, paralelo: str, desde: int, hasta: int,
                 sala_destino: str) -> ResultadoAplicacion:
        escenario = _obtener(self._lector, id_escenario)
        if escenario.version != version:  # se revisa de nuevo al guardar, por si otro cambio llega mientras
            raise ConflictoDeVersion(f"El horario va en la versión {escenario.version}, no en la {version}.")
        id_paralelo = normalizar_paralelo(paralelo) or paralelo
        entrada = _entrada(escenario, id_paralelo, desde)
        movida = mover_clase(escenario.datos, escenario.config, id_paralelo, desde, entrada.sala_columna, hasta,
                             sala_destino)
        nueva = simular(movida.datos, escenario.config)
        guardado = self._escritor.reemplazar(id_escenario, version, movida.datos, nueva)
        antes = escenario.simulacion
        return ResultadoAplicacion(
            escenario=guardado,
            alumnos_que_cambian=alumnos_que_cambian(antes.fotografia.alumnos, nueva.fotografia.alumnos),
            delta_alumnos_con_choque=nueva.resumen.alumnos_con_choque - antes.resumen.alumnos_con_choque,
            nota_replica=movida.nota_replica,
        )


@dataclass(frozen=True)
class ArchivoExportado:
    nombre: str
    tipo_mime: str
    contenido: bytes


class Exportar:
    """El horario vigente en un formato de archivo. Así se conserva el trabajo (v1 no tiene base de datos)."""

    def __init__(self, lector: LectorEscenarios) -> None:
        self._lector = lector

    def ejecutar(self, id_escenario: str, formato: FormatoExportacion) -> ArchivoExportado:
        escenario = _obtener(self._lector, id_escenario)
        return ArchivoExportado(f"horario-v{escenario.version}.{formato.extension}", formato.tipo_mime,
                                formato.escribir(escenario.datos))
