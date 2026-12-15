"""Importación de la planilla como XLSX (Sesión 13a, specs/importacion/SPEC.md).

``importar_xlsx(contenido, siglas_con_guion)`` → ``ResultadoImportacion`` con el informe de
validación y los datos limpios. Solo lee y valida: no construye el catálogo.
"""

from app.importacion.importar import DatosImportados, ResultadoImportacion, importar_xlsx
from app.importacion.informe import Aviso, Informe

__all__ = ["Aviso", "DatosImportados", "Informe", "ResultadoImportacion", "importar_xlsx"]
