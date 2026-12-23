#!/usr/bin/env python3
"""Respalda los escenarios y las bases del servidor, y comprueba o restaura un respaldo.

Lo corre ``deploy/respaldar.sh``, que pone el candado y las variables ``ESCENARIOS_DIR``, ``BD_RUTA``,
``RESPALDOS_DIR`` y ``RESPALDOS_DIAS``. Solo biblioteca estándar y sin importar ``app``: tiene que funcionar
aunque la app no arranque. Los datos son reales: se imprimen nombres, cantidades y fechas, nunca contenido.
Detalle en ``specs/respaldo/SPEC.md``.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tarfile
import tempfile
import zlib
from collections.abc import Iterable, Iterator
from contextlib import closing, contextmanager, suppress
from datetime import datetime
from pathlib import Path
from typing import Any

REPOSITORIO = Path(__file__).resolve().parents[1]
FORMATO = 1
MANIFIESTO = "manifiesto.json"
CABECERA_SQLITE = b"SQLite format 3\0"
_NOMBRE = re.compile(r"respaldo-(\d{4}-\d\d-\d\d-\d{6})(-incompleto)?\.tar\.gz")
_FECHA = "%Y-%m-%d-%H%M%S"
_TEMPORAL = ".en-curso-"
Resultado = tuple[int, int, list[str]]  # cuántos escenarios, cuántas bases y los problemas
_ILEGIBLE = (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError, RecursionError, zlib.error,
             tarfile.TarError, sqlite3.Error)
_HUERFANAS = "tiene claves foráneas sin destino (se copió igual)"


class ErrorRespaldo(Exception):
    """Un mensaje para quien opera el servidor."""


# ---- Crear ----

def crear(escenarios: Path, bases: Path | None, respaldos: Path, dias: int,
          ahora: datetime) -> tuple[Path, Resultado]:
    """El respaldo nuevo, ya comprobado. Se comprueba antes de darle su nombre y de borrar los que cumplieron su
    plazo: uno que no se puede leer no reemplaza a ninguno."""
    respaldos = _preparar(respaldos)
    for resto in respaldos.glob(f"{_TEMPORAL}*"):  # de un proceso que murió: tiene datos reales
        shutil.rmtree(resto, ignore_errors=True)
    fallas: list[str] = []
    archivos: dict[str, dict[str, Any]] = {}
    with _temporal(respaldos) as temporal:
        armado = temporal / "respaldo.tar.gz"
        with armado.open("wb") as f:
            armado.chmod(0o600)
            with tarfile.open(fileobj=f, mode="w:gz") as tar:
                for origen in _escenarios(escenarios, fallas):
                    _agregar_escenario(tar, origen, archivos, fallas)
                for origen in _bases(bases, fallas):
                    _agregar_base(tar, origen, temporal, archivos, fallas)
                _agregar(tar, MANIFIESTO, json.dumps(
                    {"formato": FORMATO, "creado": ahora.isoformat(timespec="seconds"), "archivos": archivos,
                     "fallas": fallas}, indent=1).encode())  # en ASCII: un nombre que no es UTF-8 también cabe
            f.flush()
            os.fsync(f.fileno())
        prueba = temporal / "prueba"
        prueba.mkdir(mode=0o700)
        resultado = _extraer(armado, prueba)
        if resultado[2] != fallas:
            raise ErrorRespaldo("el respaldo recién hecho no se lee igual y se descartó: "
                                + "; ".join(p for p in resultado[2] if p not in fallas))
        final = respaldos / f"respaldo-{ahora.strftime(_FECHA)}{'-incompleto' if fallas else ''}.tar.gz"
        if final.exists():
            raise ErrorRespaldo(f"ya existe {final.name}")
        armado.rename(final)
    borrar_vencidos(respaldos, dias, ahora)
    return final, resultado


def _escenarios(carpeta: Path, fallas: list[str]) -> list[Path]:
    try:
        return _archivos((p for p in carpeta.iterdir() if p.suffix == ".json"), "escenarios", fallas)
    except OSError as e:
        fallas.append(f"escenarios: no se puede leer la carpeta ({e.strerror})")
        return []


def _archivos(rutas: Iterable[Path], grupo: str, fallas: list[str]) -> list[Path]:
    """Los que son archivos. Uno que debería serlo y no lo es (un enlace roto, una carpeta) es una falla."""
    archivos = []
    for p in sorted(rutas):
        if p.is_file():
            archivos.append(p)
        elif p.is_symlink() or p.exists():  # si no, se borró después de listarlo
            fallas.append(f"{grupo}/{p.name}: no es un archivo")
    return archivos


def _bases(carpeta: Path | None, fallas: list[str]) -> list[Path]:
    """Toda base que haya, sin nombrarlas. Que no exista la carpeta no es una falla."""
    if carpeta is None or not carpeta.exists():
        return []
    try:
        candidatos = _archivos((p for p in carpeta.iterdir() if p.suffix == ".db" or (
            p.is_file() and not p.name.endswith(("-wal", "-shm", "-journal")))), "bases", fallas)
    except OSError as e:
        fallas.append(f"bases: no se puede leer la carpeta ({e.strerror})")
        return []
    elegidas = []
    for p in candidatos:
        try:
            if p.suffix == ".db" or _cabecera(p) == CABECERA_SQLITE:
                elegidas.append(p)
        except OSError as e:
            fallas.append(f"bases/{p.name}: no se puede leer ({e.strerror})")
    return elegidas


def _cabecera(ruta: Path) -> bytes:
    with ruta.open("rb") as f:
        return f.read(len(CABECERA_SQLITE))


def _agregar_escenario(tar: tarfile.TarFile, origen: Path, archivos: dict[str, Any], fallas: list[str]) -> None:
    """La app reemplaza el archivo de una vez: lo que se lee es siempre una versión entera."""
    nombre = f"escenarios/{origen.name}"
    try:
        contenido = origen.read_bytes()
    except FileNotFoundError:  # se borró después de listarlo
        return
    except OSError as e:
        fallas.append(f"{nombre}: no se puede leer ({e.strerror})")
        return
    if not _es_json(contenido):
        fallas.append(f"{nombre}: no es un JSON válido (se copió igual)")
    _agregar(tar, nombre, contenido)
    archivos[nombre] = _ficha(contenido)


def _agregar_base(tar: tarfile.TarFile, origen: Path, temporal: Path, archivos: dict[str, Any],
                  fallas: list[str]) -> None:
    nombre = f"bases/{origen.name}"
    copia = temporal / "base"
    try:
        copiar_base(origen, copia)
        problema = revisar_base(copia)
    except sqlite3.Error as e:
        problema = f"no se pudo copiar ({type(e).__name__})"
    if problema:
        fallas.append(f"{nombre}: {problema}")
    if problema in (None, _HUERFANAS):  # con huérfanas se lee entera: mejor tenerla que no
        contenido = copia.read_bytes()
        _agregar(tar, nombre, contenido)
        archivos[nombre] = _ficha(contenido)
    copia.unlink(missing_ok=True)


def copiar_base(origen: Path, destino: Path) -> None:
    """Con la copia de SQLite: copiar el archivo dejaría fuera lo que está en el ``-wal``."""
    with closing(sqlite3.connect(f"{origen.resolve().as_uri()}?mode=rw", uri=True, timeout=30)) as de, \
            closing(sqlite3.connect(destino)) as a:
        de.backup(a)
        a.execute("PRAGMA journal_mode=DELETE")  # un solo archivo; la app vuelve a poner WAL al abrirla


def revisar_base(ruta: Path) -> str | None:
    """Qué tiene de malo la base, sin mostrar valores."""
    with closing(sqlite3.connect(ruta)) as con:
        if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            return "está dañada (integrity_check)"
        if con.execute("PRAGMA foreign_key_check").fetchone() is not None:
            return _HUERFANAS
        if con.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone() is None:
            return "está vacía, sin ninguna tabla"  # un archivo de 0 bytes es una base válida para SQLite
    return None


def _agregar(tar: tarfile.TarFile, nombre: str, contenido: bytes) -> None:
    info = tarfile.TarInfo(nombre)
    info.size, info.mode, info.mtime = len(contenido), 0o600, int(datetime.now().timestamp())
    tar.addfile(info, io.BytesIO(contenido))


def _ficha(contenido: bytes) -> dict[str, Any]:
    return {"bytes": len(contenido), "sha256": hashlib.sha256(contenido).hexdigest()}


def _es_json(contenido: bytes) -> bool:
    try:
        json.loads(contenido)
    except (ValueError, RecursionError):
        return False
    return True


# ---- Los que hay y su plazo ----

def listar(respaldos: Path) -> list[tuple[datetime, bool, Path]]:
    """Del más antiguo al más nuevo: fecha (la del nombre), si está completo y el archivo."""
    lista = []
    for p in respaldos.iterdir() if respaldos.is_dir() else ():
        m = _NOMBRE.fullmatch(p.name)
        with suppress(ValueError):  # una fecha que no existe: no lo hizo este script
            if m and p.is_file():
                lista.append((datetime.strptime(m[1], _FECHA), m[2] is None, p))
    return sorted(lista)


def borrar_vencidos(respaldos: Path, dias: int, ahora: datetime) -> None:
    """Los que cumplieron ``dias``, salvo el último completo: sin él podría no quedar ninguno."""
    lista = listar(respaldos)
    # Uno con fecha futura (el reloj estuvo mal) no cuenta: dejaría sin protección al último de verdad.
    ultimo_completo = next((p for fecha, completo, p in reversed(lista) if completo and fecha <= ahora), None)
    for fecha, _, p in lista:
        if (ahora.date() - fecha.date()).days >= dias and p != ultimo_completo:
            p.unlink()


# ---- Comprobar y restaurar ----

def comprobar(archivo: Path, respaldos: Path) -> Resultado:
    """Lo restaura en una carpeta temporal y lo lee. La temporal va en ``respaldos`` y no junto al archivo:
    ahí es 700, está fuera del repositorio y la corrida siguiente borra lo que deje un proceso que muera."""
    if not archivo.is_file():
        raise ErrorRespaldo(f"no existe {archivo}")
    with _temporal(_preparar(respaldos)) as temporal:
        return _extraer(archivo, temporal)


def restaurar(archivo: Path, destino: Path) -> Resultado:
    """Deja ``escenarios/`` y ``bases/`` en ``destino``, que tiene que ser nueva o estar vacía."""
    destino = fuera_del_repositorio(destino)
    if destino.exists() and (not destino.is_dir() or any(destino.iterdir())):
        raise ErrorRespaldo(f"{destino} ya existe y no está vacía: elige una carpeta nueva")
    if not archivo.is_file():
        raise ErrorRespaldo(f"no existe {archivo}")
    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    destino.chmod(0o700)
    try:
        return _extraer(archivo, destino)
    except BaseException:
        shutil.rmtree(destino, ignore_errors=True)
        raise


def _extraer(archivo: Path, destino: Path) -> Resultado:
    for carpeta in ("escenarios", "bases"):
        (destino / carpeta).mkdir(mode=0o700)
    try:
        with tarfile.open(archivo, "r:gz") as tar:
            tar.extractall(destino, filter="data")
        manifiesto = json.loads((destino / MANIFIESTO).read_bytes())
        if manifiesto["formato"] != FORMATO:
            raise ErrorRespaldo(f"{archivo.name} tiene un formato que este script no conoce")
        archivos, problemas = manifiesto["archivos"], list(manifiesto["fallas"])
        hay = {p.relative_to(destino).as_posix() for p in destino.rglob("*") if p.is_file()} - {MANIFIESTO}
        problemas += [f"{n}: no está en el manifiesto" for n in sorted(hay - archivos.keys())]
        for nombre, ficha in archivos.items():
            problema = _revisar(destino / nombre, ficha) if nombre in hay else "falta"
            if problema and f"{nombre}: {problema}" not in problemas:  # las huérfanas ya están en las fallas
                problemas.append(f"{nombre}: {problema}")
    except _ILEGIBLE as e:
        raise ErrorRespaldo(f"{archivo.name} no se puede leer ({type(e).__name__})") from e
    return sum(n.startswith("escenarios/") for n in hay), sum(n.startswith("bases/") for n in hay), problemas


def _revisar(ruta: Path, ficha: dict[str, Any]) -> str | None:
    contenido = ruta.read_bytes()
    if _ficha(contenido) != ficha:
        return "no es igual al que se respaldó"
    if ruta.parent.name == "bases":
        try:
            return revisar_base(ruta)
        except sqlite3.Error as e:
            return f"no se puede abrir ({type(e).__name__})"
    return None  # un JSON inválido ya está en las fallas del manifiesto


# ---- Comunes ----

def fuera_del_repositorio(carpeta: Path) -> Path:
    ruta = carpeta.expanduser().resolve()
    if ruta.is_relative_to(REPOSITORIO):
        raise ErrorRespaldo(f"{ruta} está dentro del repositorio: los respaldos tienen datos reales y nunca se suben")
    return ruta


def _preparar(respaldos: Path) -> Path:
    respaldos = fuera_del_repositorio(respaldos)
    respaldos.mkdir(parents=True, exist_ok=True, mode=0o700)
    respaldos.chmod(0o700)
    return respaldos


@contextmanager
def _temporal(carpeta: Path) -> Iterator[Path]:
    with tempfile.TemporaryDirectory(dir=carpeta, prefix=_TEMPORAL) as t:  # 700
        yield Path(t)


def _tamano(ruta: Path) -> str:
    n = ruta.stat().st_size
    return f"{n / 1e6:.1f} MB".replace(".", ",") if n >= 1e6 else f"{n / 1e3:.0f} KB"


def _informar(verbo: str, archivo: Path, resultado: Resultado) -> int:
    escenarios, bases, problemas = resultado
    print(f"{verbo} {archivo.name} ({_tamano(archivo)}): {escenarios} escenario(s) y {bases} base(s).")
    for p in problemas:
        print(f"ERROR: {p}")
    return 1 if problemas else 0


def _ultimo(respaldos: Path) -> Path:
    lista = listar(respaldos)
    if not lista:
        raise ErrorRespaldo("todavía no hay respaldos")
    return lista[-1][2]


def _estado(respaldos: Path, ahora: datetime) -> str:
    lista = listar(respaldos)
    if not lista:
        return "NINGUNO (corre deploy/respaldar.sh)"
    fecha, completo, p = lista[-1]
    texto = f"{fecha:%Y-%m-%d %H:%M}, {_tamano(p)}; hay {len(lista)}"
    if not completo:
        ultimo = next((f"es del {f:%Y-%m-%d}" for f, c, _ in reversed(lista) if c), "NO HAY")
        texto += f" · INCOMPLETO (mira respaldo.log); el último completo: {ultimo}"
    if (ahora - fecha).days >= 2:
        texto += " · ATRASADO: debería haber uno por día"
    if fecha > ahora:
        texto += " · FECHA FUTURA: revisa el reloj del servidor; no se sabe si hay uno de hoy"
    return texto


def main(argumentos: list[str]) -> int:
    orden, resto = (argumentos[0], argumentos[1:]) if argumentos else ("", [])
    ahora = datetime.now()
    try:
        if not os.environ.get("RESPALDOS_DIR"):  # Path("") sería la carpeta desde donde se corre
            raise ErrorRespaldo("falta RESPALDOS_DIR (deploy/config.env)")
        respaldos = Path(os.environ["RESPALDOS_DIR"])
        if orden == "crear" and not resto:
            dias = int(os.environ.get("RESPALDOS_DIAS", "30"))
            if dias < 1:
                raise ErrorRespaldo("RESPALDOS_DIAS tiene que ser 1 o más")
            bd = os.environ.get("BD_RUTA")
            return _informar("Creado y comprobado", *crear(
                Path(os.environ["ESCENARIOS_DIR"]), Path(bd) if bd else None, respaldos, dias, ahora))
        if orden == "comprobar" and len(resto) <= 1:
            archivo = Path(resto[0]) if resto else _ultimo(respaldos)
            return _informar("Comprobado", archivo, comprobar(archivo, respaldos))
        if orden == "restaurar" and len(resto) == 2:
            archivo, destino = Path(resto[0]), Path(resto[1])
            resultado = restaurar(archivo, destino)
            print(f"Restaurado en {destino.expanduser().resolve()}. La app sigue con sus datos de siempre: "
                  "para usar estos, sigue deploy/README.md, «Restaurar un respaldo».")
            if not resultado[1]:
                print("OJO: este respaldo no trae ninguna base. No pongas en uso la carpeta bases: "
                      "la app quedaría sin cuentas.")
            return _informar("Venía de", archivo, resultado)
        if orden == "estado" and not resto:
            print(_estado(respaldos, ahora))
            return 0
    except (ErrorRespaldo, OSError, ValueError) as e:
        print(f"ERROR: {e}")
        return 1
    print("Uso: deploy/respaldar.sh [--comprobar [archivo] | --restaurar <archivo> <carpeta nueva>]")
    return 2


if __name__ == "__main__":
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="backslashreplace")  # un nombre de archivo que no es UTF-8
    sys.exit(main(sys.argv[1:]))
