"""El repositorio en memoria cumple el contrato de sus dos puertos."""

from app.sesion.memoria import RepositorioEscenariosEnMemoria
from motor.aplicacion.puertos.escenarios import EscritorEscenarios, LectorEscenarios
from tests.contratos.escritor_escenarios import ContratoEscritorEscenarios
from tests.contratos.lector_escenarios import ContratoLectorEscenarios


class TestRepositorioEnMemoriaComoLector(ContratoLectorEscenarios):
    def crear_vacio(self) -> LectorEscenarios:
        return RepositorioEscenariosEnMemoria()


class TestRepositorioEnMemoriaComoEscritor(ContratoEscritorEscenarios):
    def crear_vacio(self) -> tuple[LectorEscenarios, EscritorEscenarios]:
        repositorio = RepositorioEscenariosEnMemoria()
        return repositorio, repositorio
