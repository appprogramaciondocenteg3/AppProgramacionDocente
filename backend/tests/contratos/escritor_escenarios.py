"""Suite de contrato del puerto ``EscritorEscenarios`` (junto con su lector).

Para usarla, se hereda en un archivo ``test_*.py`` y se implementa ``crear_vacio``, que devuelve el
lector y el escritor de un mismo almacenamiento vacío.
"""

from functools import cache

import pytest

from motor.aplicacion.errores import ConflictoDeVersion, EscenarioNoEncontrado
from motor.aplicacion.puertos.escenarios import EscritorEscenarios, LectorEscenarios
from motor.dominio.config import Config
from motor.dominio.modelo import DatosSemestre
from motor.dominio.simulacion import Simulacion, simular
from tests.escenario_neutro import datos_y_config
from tests.paridad import escenario


@cache
def _datos_b() -> tuple[DatosSemestre, Config, Simulacion]:
    datos, config = datos_y_config(escenario("escenario-prueba-B"))
    return datos, config, simular(datos, config)


class ContratoEscritorEscenarios:
    def crear_vacio(self) -> tuple[LectorEscenarios, EscritorEscenarios]:
        raise NotImplementedError

    def test_agregar_da_un_id_nuevo_y_la_version_1(self) -> None:
        lector, escritor = self.crear_vacio()
        datos, config, sim = _datos_b()
        a = escritor.agregar(datos, config, sim)
        b = escritor.agregar(datos, config, sim)
        assert a.id != b.id
        assert (a.version, b.version) == (1, 1)
        assert lector.cantidad() == 2
        assert lector.obtener(a.id) == a

    def test_reemplazar_sube_la_version(self) -> None:
        lector, escritor = self.crear_vacio()
        datos, config, sim = _datos_b()
        e = escritor.agregar(datos, config, sim)
        otros = DatosSemestre(datos.bloques, datos.salas, datos.clases[1:], datos.prediccion)
        nuevo = escritor.reemplazar(e.id, 1, otros, sim)
        assert nuevo.version == 2
        assert lector.obtener(e.id) == nuevo
        assert nuevo.datos == otros and nuevo.config == config

    def test_reemplazar_con_version_vieja_no_cambia_nada(self) -> None:
        lector, escritor = self.crear_vacio()
        datos, config, sim = _datos_b()
        e = escritor.agregar(datos, config, sim)
        escritor.reemplazar(e.id, 1, datos, sim)
        vigente = lector.obtener(e.id)
        with pytest.raises(ConflictoDeVersion):
            escritor.reemplazar(e.id, 1, datos, sim)
        assert lector.obtener(e.id) == vigente

    def test_reemplazar_un_id_que_no_existe(self) -> None:
        _, escritor = self.crear_vacio()
        datos, _, sim = _datos_b()
        with pytest.raises(EscenarioNoEncontrado):
            escritor.reemplazar("no-existe", 1, datos, sim)
