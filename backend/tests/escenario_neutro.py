"""Escenario en formato neutro (fixtures/*.json, el que lee tools/paridad/) → entidades del dominio.

Solo para las pruebas: el formato neutro no es el de importación.
"""

from typing import Any

from motor.dominio.config import Config
from motor.dominio.modelo import Asignatura, Bloque, Clase, DatosSemestre, ParaleloCurso, Profesor, Sala


def _entero(valor: Any) -> int | None:
    return None if valor in (None, "") else int(valor)


def datos_y_config(esc: dict[str, Any], mejora_local: bool = True) -> tuple[DatosSemestre, Config]:
    cfg = esc["config"]
    datos = DatosSemestre(
        bloques=tuple(Bloque(b["bloque"], b["fila_planilla"], b.get("protegido", False)) for b in esc["bloques"]),
        salas=tuple(Sala(s["sala"], s["columna_planilla"], _entero(s.get("capacidad")), bool(s.get("genesis")),
                         s.get("tipo", ""), s.get("replica_de")) for s in esc["salas"]),
        clases=tuple(Clase(c["paralelo"], c["bloque"], c["sala"], c.get("actividad", ""), c.get("profesores", ""),
                           bool(c.get("pide_a3")), _entero(c.get("est"))) for c in esc["clases"]),
        prediccion=tuple(esc["prediccion"]),
        profesores=tuple(Profesor(p["sigla"], p["nombre"], p.get("tipo", "")) for p in esc.get("profesores", [])),
        disponibilidad=(None if esc.get("disponibilidad") is None
                        else {b: tuple(s) for b, s in esc["disponibilidad"].items()}),
        horas_taller=dict(esc.get("horas_taller", {})),
        asignaturas=(None if esc.get("asignaturas") is None
                     else tuple(Asignatura(a["clave"], a.get("nombre", ""), a.get("semestre"), a.get("tipo", ""),
                                           a.get("carreras", "")) for a in esc["asignaturas"])),
        paralelos=(None if esc.get("paralelos") is None
                   else tuple(ParaleloCurso(p["paralelo"], p.get("profesores", "")) for p in esc["paralelos"])),
    )
    config = Config(
        semilla=cfg["semilla"],
        replicas=cfg["replicas"],
        ventana_ideal=cfg["ventanaIdeal"],
        usar_busqueda_local=mejora_local,
        asignaturas_semestre=None if cfg.get("asignaturasSemestre") is None else tuple(cfg["asignaturasSemestre"]),
        paralelos_cursos=None if cfg.get("paralelosCursos") is None else tuple(cfg["paralelosCursos"]),
    )
    return datos, config
