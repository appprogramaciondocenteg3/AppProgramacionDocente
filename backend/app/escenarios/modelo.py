"""El escenario como datos, su forma en JSON y los errores que la API traduce a HTTP."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from functools import cached_property
from typing import Any

from motor.cambios import contexto_de_trabajo
from motor.cambios.profesores import CLAVE_TABLA
from motor.catalogo import construir_catalogo, normalizacion_de
from motor.config import config_por_defecto
from motor.metricas import estado_desde_fotografia, modo_ventanas_de_config
from motor.movimientos import cambios_desde_foto
from motor.prediccion import matriz_prediccion
from motor.profesor_actividad import Tabla, tabla_desde_hoja
from motor.recursos import construir_recursos
from motor.vigencia import hash_filas, revisar_fotografia

FORMATO = 2  # súbelo si cambia la forma del archivo
LEGIBLES = (1, FORMATO)  # el 1 (Sesión 13b) no tiene ``edicion``


def utf8(texto: str) -> str:
    """``texto`` sin sustitutos sueltos (``\\ud800``), que JSON admite y una respuesta no puede llevar."""
    return texto.encode("utf-8", "replace").decode("utf-8")


class ErrorEscenario(Exception):
    """Error con su estado HTTP, un código para la interfaz y un mensaje para el usuario."""

    def __init__(self, estado: int, codigo: str, mensaje: str, **extra: Any) -> None:
        super().__init__(mensaje)
        self.estado = estado
        self.cuerpo: dict[str, Any] = {"codigo": codigo, "mensaje": mensaje, **extra}


# Lo que la lista de escenarios lee del comienzo del archivo (Sesión BD6, ``lista.py``): no cambies este orden.
_AL_COMIENZO = ("id", "version", "creado", "actualizado", "prediccion")

# Listas del semestre (importación) → clave de la configuración del motor.
_LISTAS = {"nombres": "nombresAsignaturas", "semestres": "semestresAsignaturas", "carreras": "carrerasAsignaturas",
           "horas": "horasMallas", "tipos": "tiposAsignaturas", "audiencias": "audienciasAsignaturas"}


@dataclass(frozen=True)
class Escenario:
    """Inmutable: cada cambio crea otro con ``dataclasses.replace``. Nadie debe modificar sus dicts.

    - ``configuracion``: ``modoNormalizacion``, ``siglasConGuion``, ``usarBusquedaLocal``,
      ``reservasComoBloqueo`` y, desde la Sesión 13g, ``modoVentanas`` (ausente = antiguo).
    - ``importacion``: ``informe``, ``resumen`` y ``datos`` (``DatosImportados`` como dict); desde la
      Sesión BD1, ``huella`` (sha256 del archivo), que falta en los anteriores.
    - ``prediccion``: ``parametros`` y lo que devuelve ``generar_prediccion``; ``None`` si no hay.
    - ``fotografia``: ``alumnos`` (los paralelos de cada alumno simulado), ``bloquesFoto``,
      ``busquedaLocal``, ``origen`` y ``generada`` (su fecha); ``None`` si no hay predicción.
    - ``edicion`` (Sesión 13c): ``horarios`` (la grilla editada), ``pendientes`` (los Cambios) y
      ``pila`` (las entradas de deshacer, como las guarda ``ediciones``); ``None`` si nunca se editó.
      Desde la Sesión 13f, ``profesoresPorActividad`` si se corrigió un profesor (ver ``tabla_profesores``).
    """

    id: str
    version: int
    creado: str
    actualizado: str
    configuracion: dict[str, Any]
    importacion: dict[str, Any]
    prediccion: dict[str, Any] | None = None
    fotografia: dict[str, Any] | None = None
    edicion: dict[str, Any] | None = None

    @property
    def datos(self) -> dict[str, Any]:
        """Lo importado, que no cambia. La grilla de ahora es ``grilla``, no ``datos["horarios"]``."""
        return self.importacion["datos"]

    @property
    def grilla(self) -> list[list[Any]]:
        """La grilla de ahora: la editada o, sin ediciones, la importada. Los nombres de las salas
        salen de la importada (``salasInfo`` de la app antigua)."""
        return self.datos["horarios"] if self.edicion is None else self.edicion["horarios"]

    @cached_property
    def config_motor(self) -> dict[str, Any]:
        """Configuración que recibe el motor: la de por defecto, la del escenario y las listas
        del semestre. Una lista vacía no filtra.

        Origen: PF_Todo.gs › pfLeerConfig_ (sin leer ni guardar propiedades de Sheets)
        """
        listas = self.datos["listas"]
        cfg = {**config_por_defecto(), **self.configuracion}
        if listas["asignaturas"]:
            cfg["asignaturasSemestre"] = listas["asignaturas"]
            cfg["hojaAsignaturasUsada"] = listas["hoja"]
        if listas["paralelos"]:
            cfg["paralelosCursos"] = listas["paralelos"]
        cfg.update({clave: listas[k] for k, clave in _LISTAS.items()})
        return cfg

    @cached_property
    def catalogo(self) -> Mapping[str, Any]:
        return construir_catalogo(self.grilla, self.config_motor)

    @cached_property
    def tabla_profesores(self) -> Tabla | None:
        """La tabla de profesores por actividad (V-10, Sesión 13f): lo que manda sobre lo deducido.

        La de la edición si trae la clave (también ``None``: después de deshacer), y si no, la de la
        hoja «ProfesoresPorActividad» importada; ``None`` sin hoja ni correcciones.
        specs/escenario-profesores/SPEC.md.
        """
        if self.edicion is not None and CLAVE_TABLA in self.edicion:
            tabla: Tabla | None = self.edicion[CLAVE_TABLA]
            return tabla
        filas = self.datos.get("profesores_por_actividad")
        return None if filas is None else tabla_desde_hoja(filas, normalizacion_de(self.catalogo))

    @cached_property
    def recursos(self) -> dict[str, Any]:
        """Profesores, disponibilidad y entradas por paralelo, con la tabla de profesores. No necesita
        la fotografía."""
        return construir_recursos(self.grilla, self.catalogo, self.config_motor.get("horasMallas"),
                                  self.tabla_profesores)

    @cached_property
    def vigencia(self) -> dict[str, Any]:
        """``{alDia, motivo, marca, cambiosDesdeFoto}`` (R-VIG). ``marca``: cuándo se generó la
        fotografía. Se calcula una vez: la huella de la predicción tarda."""
        foto, leida, huella, cambios = self.fotografia, None, "", None
        if foto is not None and self.prediccion is not None:
            # Los archivos anteriores a la Sesión 13b2 no guardan ``generada``.
            leida = {"marca": foto.get("generada") or self.actualizado, "meta": foto.get("origen")}
            huella = hash_filas(matriz_prediccion(self.prediccion["asignaciones"]))
            cambios = cambios_desde_foto(foto["bloquesFoto"], self.catalogo["bloquesPorParalelo"])
        r = revisar_fotografia(leida, huella, self.catalogo, self.config_motor)
        return {"alDia": r["alDia"], "motivo": r["motivo"], "marca": None if leida is None else leida["marca"],
                "cambiosDesdeFoto": None if cambios is None else len(cambios)}

    @cached_property
    def trabajo(self) -> dict[str, Any] | None:
        """El «trabajo» de ``motor.cambios``; ``None`` sin fotografía. Su ``pila`` es la guardada:
        ``ediciones.deshacer`` rearma la entrada antes de usarla."""
        if self.fotografia is None or self.prediccion is None:
            return None
        foto, edicion = self.fotografia, self.edicion or {"pendientes": [], "pila": []}
        tabla = {} if self.tabla_profesores is None else {CLAVE_TABLA: self.tabla_profesores}
        return {**tabla, "grilla": self.grilla, "fotografia": foto["alumnos"],
                # Con los bloques de ahora, no con ``bloquesFoto``, como ``usarFotografia`` de la app antigua.
                "estado": estado_desde_fotografia(foto["alumnos"], self.catalogo["bloquesPorParalelo"],
                                                  self.config_motor["ventanaIdeal"],
                                                  modo_ventanas=modo_ventanas_de_config(self.config_motor)),
                "bloquesFoto": foto["bloquesFoto"], "replicas": self.prediccion["replicas"],
                "busquedaLocal": foto["busquedaLocal"], "pendientes": edicion["pendientes"], "pila": edicion["pila"]}

    @cached_property
    def contexto(self) -> dict[str, Any] | None:
        """El contexto del motor (catálogo, recursos, índice…); ``None`` sin fotografía."""
        return None if self.trabajo is None else contexto_de_trabajo(self.trabajo, self.config_motor)

    def a_json(self) -> str:
        """Texto del archivo. Un número no finito lanza ``ValueError``: no es JSON."""
        d = asdict(self)
        return json.dumps({"formato": FORMATO, **{k: d.pop(k) for k in _AL_COMIENZO}, **d},
                          allow_nan=False, separators=(",", ":"))

    @classmethod
    def de_json(cls, contenido: str) -> Escenario:
        """El inverso de ``a_json``. ``ValueError`` si no es un escenario de este formato."""
        try:
            d = json.loads(contenido)
        except RecursionError as e:  # demasiado anidado: json no lo da como ValueError
            raise ValueError("no es un escenario de este formato") from e
        if not isinstance(d, Mapping) or d.get("formato") not in LEGIBLES:
            raise ValueError("no es un escenario de este formato")
        try:
            esc = cls(**{k: v for k, v in d.items() if k != "formato"})
        except TypeError as e:
            raise ValueError("el escenario no tiene los campos esperados") from e
        if not isinstance(esc.version, int) or not isinstance(esc.importacion, Mapping) or "datos" not in esc.importacion:
            raise ValueError("el escenario no tiene los campos esperados")
        return esc
