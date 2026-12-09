"""Implementación del puerto ``FuenteDatosSemestre`` con archivos ya recibidos (CSV o XLSX)."""

from collections.abc import Sequence

from app.importacion.formato_prop import convertir
from app.importacion.lectores import leer_archivo
from motor.aplicacion.puertos.archivos import LecturaSemestre


class FuenteArchivos:
    """Archivos subidos: ``(nombre, contenido)``. Un CSV por tabla, o un XLSX con una hoja por tabla."""

    def __init__(self, archivos: Sequence[tuple[str, bytes]]) -> None:
        self._archivos = list(archivos)

    def leer(self) -> LecturaSemestre:
        tablas, problemas = [], []
        for nombre, contenido in self._archivos:
            leido = leer_archivo(nombre, contenido)
            tablas.extend(leido.tablas)
            problemas.extend(leido.problemas)
        if any(p.gravedad == "bloquea" for p in problemas):
            return LecturaSemestre(None, problemas)
        lectura = convertir(tablas)
        return LecturaSemestre(lectura.datos, problemas + lectura.informe)
