"""GET /salud recorre las tres capas: router → caso de uso → puerto de sesión y dominio."""

from fastapi.testclient import TestClient

from app.contenedor import Contenedor
from app.main import crear_app
from app.sesion.memoria import RepositorioEscenariosEnMemoria
from motor.aplicacion.escenario import Escenario


class LectorFalso:
    """Adaptador falso del puerto LectorEscenarios: prueba que /salud lo usa de verdad."""

    def __init__(self, cantidad: int) -> None:
        self._cantidad = cantidad

    def cantidad(self) -> int:
        return self._cantidad

    def obtener(self, id_escenario: str) -> Escenario | None:
        return None


def test_salud_con_la_sesion_vacia() -> None:
    respuesta = TestClient(crear_app()).get("/salud")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok", "escenariosEnMemoria": 0, "bloquesPorSemana": 35}


def test_salud_lee_el_puerto_de_sesion_inyectado() -> None:
    contenedor = Contenedor(lector=LectorFalso(3), escritor=RepositorioEscenariosEnMemoria())
    respuesta = TestClient(crear_app(contenedor)).get("/salud")
    assert respuesta.json()["escenariosEnMemoria"] == 3
