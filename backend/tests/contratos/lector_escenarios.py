"""Suite de contrato del puerto ``LectorEscenarios``.

Todo adaptador que implemente el puerto debe pasarla (principio de sustitución de Liskov). Para
usarla, se hereda en un archivo ``test_*.py`` y se implementa ``crear_vacio``.
"""

from motor.aplicacion.puertos.escenarios import LectorEscenarios


class ContratoLectorEscenarios:
    def crear_vacio(self) -> LectorEscenarios:
        raise NotImplementedError

    def test_un_repositorio_nuevo_no_tiene_escenarios(self) -> None:
        assert self.crear_vacio().cantidad() == 0

    def test_la_cantidad_es_un_entero_no_negativo(self) -> None:
        cantidad = self.crear_vacio().cantidad()
        assert isinstance(cantidad, int)
        assert cantidad >= 0

    def test_obtener_un_id_que_no_existe_da_none(self) -> None:
        assert self.crear_vacio().obtener("no-existe") is None
