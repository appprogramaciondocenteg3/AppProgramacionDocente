"""Configuración del motor, tipada.

Los valores por defecto son los del código antiguo (PF_Todo.gs › pfConfigPorDefecto) y los
supuestos de V-11 [PROP]: semilla 12345, R = 20, V = 4 y mejora local activada. Lo que en el código
antiguo era configuración de la planilla (bloques protegidos, salas réplica) viene ahora en los
datos importados (``Bloque.protegido``, ``Sala.replica_de``).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    semilla: int = 12345
    replicas: int = 20  # R: réplicas del semestre en PREDICCION (V-11)
    ventana_ideal: int = 4  # V: umbral de penalización de ventanas (R-MET-02)
    cv_ideal: float = 0.1
    alfa: float = 1
    usar_busqueda_local: bool = True  # mejora local de la fotografía (R-FOT)
    corregir_siglas_con_guion: bool = False  # B-01 tal cual mientras no se decida V-09
    reubicar_afectados: bool = True
    exigir_paralelo_en_cursos: bool = True
    # Filtros de R-CAT-02: solo se aplican si la lista existe y no está vacía.
    asignaturas_semestre: tuple[str, ...] | None = None
    paralelos_cursos: tuple[str, ...] | None = None
