"""Persistencia (D3/V-14): un archivo JSON por escenario, con autoguardado y versión.

Los escenarios tienen datos reales: la carpeta va fuera del repositorio. Supone **un solo
proceso** del servidor: la memoria y los candados no se comparten entre procesos.
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
import threading
from collections import OrderedDict
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from app.carpetas import carpeta_de_datos
from app.escenarios.lista import LARGO, Resumen, del_archivo, del_comienzo
from app.escenarios.modelo import ErrorEscenario, Escenario

EN_MEMORIA = 8  # escenarios abiertos a la vez; el resto se lee del disco
_ID = re.compile(r"[0-9a-f]{32}")
_TEMPORAL = re.compile(r"[0-9a-f]{32}-\w+\.tmp")
_registro = logging.getLogger(__name__)


class Almacen:
    def __init__(self, carpeta: str | Path) -> None:
        self.carpeta = carpeta_de_datos(carpeta, "ESCENARIOS_DIR", "los escenarios tienen datos reales y")
        # Los temporales que dejó un proceso que murió a media escritura: tienen datos reales.
        for p in self.carpeta.glob("*.tmp"):
            if _TEMPORAL.fullmatch(p.name):
                _borrar(p)
        self._memoria: OrderedDict[str, Escenario] = OrderedDict()
        self._cerrojo = threading.Lock()  # la memoria, los candados y el archivo que se lee o reemplaza
        self._candados: dict[str, threading.Lock] = {}
        # Los que hubo que leer enteros para la lista, con la fecha y el tamaño del archivo; ``None``, ilegible.
        self._leidos: dict[str, tuple[tuple[int, int], Resumen | None]] = {}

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

    def listar(self) -> tuple[list[Resumen], int]:
        """Los escenarios, del importado más reciente al más antiguo, y cuántos archivos no se pueden leer.
        specs/escenarios-lista/SPEC.md, sección 1."""
        salida, ilegibles = [], 0
        for ruta in self.carpeta.glob("*.json"):
            if not _ID.fullmatch(ruta.stem):
                continue
            try:
                resumen = self._resumen(ruta)
            except FileNotFoundError:
                continue  # lo borraron mientras se listaba
            except OSError as e:
                _registro.error("escenario_ilegible en la lista: %s: %s", ruta.name, type(e).__name__)
                resumen = None
            if resumen is None:
                ilegibles += 1
            else:
                salida.append(resumen)
        return sorted(salida, key=lambda r: (r.creado, r.id), reverse=True), ilegibles

    def _resumen(self, ruta: Path) -> Resumen | None:
        """Del comienzo del archivo o, si es de antes de la Sesión BD6, leyéndolo entero una vez."""
        with self._cerrojo:  # Windows no deja reemplazar ni borrar un archivo abierto
            with ruta.open("rb") as f:
                resumen, estado = del_comienzo(f.read(LARGO)), os.fstat(f.fileno())
                if resumen is not None and resumen.id == ruta.stem:
                    return resumen
                marca = (estado.st_mtime_ns, estado.st_size)
                leido = self._leidos.get(ruta.stem)
                if leido is not None and leido[0] == marca:
                    return leido[1]
                f.seek(0)
                contenido = f.read()
        try:
            resumen = del_archivo(contenido)
            if resumen.id != ruta.stem:
                raise ValueError("el id no es el del archivo")
        except ValueError as e:  # sin su texto: el de un error de lectura puede traer el contenido
            _registro.error("escenario_ilegible en la lista: %s: %s", ruta.name, type(e).__name__)
            resumen = None
        with self._cerrojo:
            self._leidos[ruta.stem] = (marca, resumen)
        return resumen

    def borrar(self, id_escenario: str, version: int) -> None:
        """Borra el archivo, si ``version`` es la actual y nadie lo está cambiando. Lo archivado en
        ``datos.db`` no se toca."""
        with self.cambio(id_escenario, version), self._cerrojo:
            try:
                self._ruta(id_escenario).unlink(missing_ok=True)
            except OSError as e:
                raise ErrorEscenario(500, "no_se_pudo_borrar",
                                     "El servidor no pudo borrar el escenario: quedó como estaba.") from e
            self._memoria.pop(id_escenario, None)
            self._leidos.pop(id_escenario, None)
            # Quien ya tenía este candado recibe un 409 o, al leer el archivo, el 404.
            self._candados.pop(id_escenario, None)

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
    return ErrorEscenario(404, "escenario_no_encontrado",
                          "No existe ese escenario. Puede que alguien lo haya borrado.")
