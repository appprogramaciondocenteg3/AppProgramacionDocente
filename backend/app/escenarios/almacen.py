"""Persistencia (D3/V-14): un archivo JSON por escenario, con autoguardado y versión.

Los escenarios tienen datos reales: la carpeta va fuera del repositorio. Supone **un solo
proceso** del servidor: la memoria y los candados no se comparten entre procesos.
"""

from __future__ import annotations

import os
import re
import tempfile
import threading
from collections import OrderedDict
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from app.escenarios.modelo import ErrorEscenario, Escenario

REPOSITORIO = Path(__file__).resolve().parents[3]
EN_MEMORIA = 8  # escenarios abiertos a la vez; el resto se lee del disco
_ID = re.compile(r"[0-9a-f]{32}")
_TEMPORAL = re.compile(r"[0-9a-f]{32}-\w+\.tmp")


class Almacen:
    def __init__(self, carpeta: str | Path) -> None:
        self.carpeta = Path(carpeta).expanduser().resolve()
        if self.carpeta.is_relative_to(REPOSITORIO):
            raise ValueError(f"ESCENARIOS_DIR ({self.carpeta}) está dentro del repositorio: los escenarios tienen "
                             "datos reales y nunca se suben. Usa una carpeta fuera de él.")
        self.carpeta.mkdir(parents=True, exist_ok=True)
        # Los temporales que dejó un proceso que murió a media escritura: tienen datos reales.
        for p in self.carpeta.glob("*.tmp"):
            if _TEMPORAL.fullmatch(p.name):
                _borrar(p)
        self._memoria: OrderedDict[str, Escenario] = OrderedDict()
        self._cerrojo = threading.Lock()  # la memoria, los candados y el archivo que se lee o reemplaza
        self._candados: dict[str, threading.Lock] = {}

    def _ruta(self, id_escenario: str) -> Path:
        """El id llega de la URL: se valida antes de armar la ruta."""
        if not _ID.fullmatch(id_escenario):
            raise _no_encontrado()
        return self.carpeta / f"{id_escenario}.json"

    def _recordar(self, escenario: Escenario) -> None:
        self._memoria[escenario.id] = escenario
        self._memoria.move_to_end(escenario.id)
        while len(self._memoria) > EN_MEMORIA:
            self._memoria.popitem(last=False)

    def obtener(self, id_escenario: str) -> Escenario:
        ruta = self._ruta(id_escenario)
        with self._cerrojo:
            escenario = self._memoria.get(id_escenario)
            if escenario is None:
                try:
                    escenario = Escenario.de_json(ruta.read_text(encoding="utf-8"))
                    if escenario.id != id_escenario:
                        raise ValueError("el id no es el del archivo")
                except FileNotFoundError:
                    raise _no_encontrado() from None
                except (OSError, ValueError) as e:
                    raise ErrorEscenario(500, "escenario_ilegible",
                                         "El archivo guardado de este escenario no se puede leer.") from e
            self._recordar(escenario)
            return escenario

    def guardar(self, escenario: Escenario) -> Escenario:
        """Escribe el archivo y después actualiza la memoria. Si el disco falla, no cambia nada.

        Devuelve el escenario releído de su JSON: en memoria queda lo mismo que tras reiniciar.
        """
        ruta = self._ruta(escenario.id)
        contenido = escenario.a_json()
        guardado = Escenario.de_json(contenido)
        temporal = None
        try:
            fd, temporal = tempfile.mkstemp(dir=self.carpeta, prefix=f"{escenario.id}-", suffix=".tmp")
            try:
                f = os.fdopen(fd, "w", encoding="utf-8")
            except BaseException:
                with suppress(OSError):
                    os.close(fd)  # abierto, Windows no deja borrarlo
                raise
            with f:
                f.write(contenido)
                f.flush()
                os.fsync(f.fileno())
            with self._cerrojo:
                os.replace(temporal, ruta)
                self._recordar(guardado)
        except BaseException as e:
            if temporal is not None:
                _borrar(temporal)
            if not isinstance(e, OSError):
                raise
            raise ErrorEscenario(500, "no_se_pudo_guardar",
                                 "El servidor no pudo guardar el escenario: quedó como estaba.") from e
        return guardado

    @contextmanager
    def cambio(self, id_escenario: str, version: int) -> Iterator[Escenario]:
        """El escenario para cambiarlo, si ``version`` es la actual y nadie más lo está cambiando.

        Reemplaza al ``LockService`` del original, sin esperar: 409 si está ocupado.
        """
        self.obtener(id_escenario)  # 404 antes de crear un candado
        with self._cerrojo:
            candado = self._candados.setdefault(id_escenario, threading.Lock())
        if not candado.acquire(blocking=False):
            raise ErrorEscenario(409, "escenario_ocupado",
                                 "Ya hay un cambio en curso en este escenario. Intenta de nuevo en un momento.")
        try:
            escenario = self.obtener(id_escenario)
            if version != escenario.version:
                raise ErrorEscenario(409, "version_desactualizada",
                                     "El escenario cambió desde que lo abriste: vuelve a cargarlo.",
                                     version=escenario.version)
            yield escenario
        finally:
            candado.release()


def _borrar(ruta: str | Path) -> None:
    with suppress(OSError):
        os.unlink(ruta)


def _no_encontrado() -> ErrorEscenario:
    return ErrorEscenario(404, "escenario_no_encontrado", "No existe ese escenario.")
