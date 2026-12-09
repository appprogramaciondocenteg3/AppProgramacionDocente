"""Aplicar un cambio al horario: mover una clase a otro bloque y sala (R-MOV-08, R-MOV-10).

Devuelve un ``DatosSemestre`` nuevo; después se reparte de nuevo a todos los alumnos (R-MOV-09,
supuesto de V-08 [PROP]: ver ``simulacion.simular``).
"""

from dataclasses import dataclass, replace

from motor.dominio.catalogo import construir_catalogo, salas_reales
from motor.dominio.config import Config
from motor.dominio.modelo import Clase, DatosSemestre
from motor.dominio.normalizacion import normalizar_paralelo, texto
from motor.dominio.salas import etiqueta_de_id
from motor.dominio.semana import etiqueta_bloque


class MovimientoInvalido(ValueError):
    """Falló una validación dura de R-MOV-10: no se aplicó nada. El mensaje es para mostrar."""


@dataclass(frozen=True)
class ClaseMovida:
    datos: DatosSemestre
    nota_replica: str  # «», « + su réplica» o « · se quita su réplica»


def _clase_en(datos: DatosSemestre, etiqueta: str | None, sala: str) -> Clase | None:
    for c in datos.clases:
        if c.bloque == etiqueta and c.sala == sala:
            return c
    return None


def mover_clase(datos: DatosSemestre, config: Config, paralelo: str, desde: int, sala_origen: str, hasta: int,
                sala_destino: str) -> ClaseMovida:
    """Mueve la clase de ``paralelo`` en (``desde``, ``sala_origen``) a (``hasta``, ``sala_destino``).

    Viajan el curso, la actividad, los profesores, la Est. y la marca A3. La réplica acompaña a la
    clase si va a su misma sala real y la réplica está libre ahí; si no, se quita.

    Origen: PF_Todo.gs › pfMoverParalelo (validaciones) y PF_App.html › moverEnGrilla (el cambio)
    """
    nombres = {s.nombre for s in datos.salas}
    reales = salas_reales(datos.salas)  # réplica → sala real
    replica_de_real = {real: rep for rep, real in reales.items()}
    origen = etiqueta_de_id(datos, desde)

    if sala_origen not in nombres:
        raise MovimientoInvalido("Esa columna no es de una sala.")
    clase = _clase_en(datos, origen, sala_origen)
    if clase is None or normalizar_paralelo(clase.paralelo) != paralelo:
        raise MovimientoInvalido(f"La hoja cambió desde el análisis: vuelve a seleccionar {paralelo}.")
    destino = etiqueta_de_id(datos, hasta)
    if destino is None:
        raise MovimientoInvalido("No encontré el bloque de destino en la hoja.")
    if sala_destino not in nombres:
        raise MovimientoInvalido("La sala de destino no es válida.")
    if sala_destino in reales:
        raise MovimientoInvalido("Esa sala es una réplica de otra: elige una sala de verdad.")
    # Si se eligió la clase anotada en la réplica, se trabaja con la de la sala real.
    if sala_origen in reales:
        en_real = _clase_en(datos, origen, reales[sala_origen])
        if en_real is not None and normalizar_paralelo(en_real.paralelo) == paralelo:
            sala_origen, clase = reales[sala_origen], en_real
    sala_replica = replica_de_real.get(sala_origen)
    clase_replica = _clase_en(datos, origen, sala_replica) if sala_replica is not None else None
    if clase_replica is not None and normalizar_paralelo(clase_replica.paralelo) != paralelo:
        clase_replica = None
    ocupante = _clase_en(datos, destino, sala_destino)
    if ocupante is not None and texto(ocupante.paralelo):
        raise MovimientoInvalido(f"Esa sala se ocupó en {etiqueta_bloque(hasta)} mientras elegías. Elige otra.")
    solo_sala = hasta == desde
    if not solo_sala and hasta in construir_catalogo(datos, config).bloques_por_paralelo.get(paralelo, []):
        raise MovimientoInvalido(f"{paralelo} ya tiene clases en {etiqueta_bloque(hasta)}.")

    quitar = {id(clase)}
    agregar = [replace(clase, bloque=destino, sala=sala_destino)]
    nota = ""
    if clase_replica is not None:
        quitar.add(id(clase_replica))
        libre = _clase_en(datos, destino, clase_replica.sala)
        if replica_de_real.get(sala_destino) == clase_replica.sala and (libre is None or not texto(libre.paralelo)):
            agregar.append(replace(clase_replica, bloque=destino))
            nota = " + su réplica"
        else:
            nota = " · se quita su réplica"
    # Una celda vacía en el destino (sin paralelo) se reemplaza, como al escribir sobre ella.
    vacias = {id(c) for c in datos.clases if c.bloque == destino and not texto(c.paralelo)
              and c.sala in {a.sala for a in agregar}}
    clases = tuple(c for c in datos.clases if id(c) not in quitar | vacias) + tuple(agregar)
    return ClaseMovida(replace(datos, clases=clases), nota)
