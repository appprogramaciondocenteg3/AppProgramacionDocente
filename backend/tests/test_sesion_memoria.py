"""El repositorio en memoria cumple el contrato de sus puertos."""

from app.sesion.memoria import RepositorioEscenariosEnMemoria
from motor.aplicacion.puertos.escenarios import LectorEscenarios
from tests.contratos.lector_escenarios import ContratoLectorEscenarios


class TestRepositorioEnMemoriaComoLector(ContratoLectorEscenarios):
    def crear_vacio(self) -> LectorEscenarios:
        return RepositorioEscenariosEnMemoria()
