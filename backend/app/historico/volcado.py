"""Del escenario a las filas de ``datos.db``. Sin SQL y sin escribir nada.

Los dos cambios de unidad se hacen aquí y en ningún otro lugar:

- **las cifras** de la fotografía se dividen por R (las de la predicción ya vienen divididas, salvo ``max_real``,
  que son alumnos reales y no se divide);
- **la columna de una sala** pasa de contar desde 0 (el catálogo) a contar desde 1 (``datos["salas"]``).

No sale el texto de ninguna celda que no sea una clase, ni un correo. specs/historico-base/SPEC.md.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from app.escenarios.consultas import admitido
from app.escenarios.modelo import ErrorEscenario, Escenario, utf8
from app.escenarios.profesores import actividades, horas_por_bloque
from app.escenarios.vistas import campos_interfaz, numero_real
from motor.cambios import id_bloque_de_fila
from motor.catalogo import es_reserva, normalizacion_de, ocupacion_completa, texto
from motor.catalogo.grilla import celda
from motor.constantes import etiqueta_bloque
from motor.diagnosticos import directorio_por_nombre, siglas_por_tipo, tipo_profesor
from motor.formato import colapsar_espacios_js
from motor.recursos import nombre_comparable

Fila = dict[str, Any]
# Los códigos de malla de un plan anterior y la carrera a la que pertenecen (motor/prediccion/parametros.py ›
# CARRERAS) [PROP, SPEC pregunta 4]. Los demás códigos son su propia carrera.
_CARRERA_DE_MALLA = {"ICI_": "ICI", "INF_": "INF"}


def carrera_de_malla(malla: str) -> str:
    return _CARRERA_DE_MALLA.get(malla, malla)


def carga_de(e: Escenario) -> Fila:
    """La fila de ``t_cargas``, sin el periodo ni lo que pone quien archiva."""
    return _limpia({
        "escenario": e.id, "version_escenario": e.version, "importado": e.creado,
        "huella_archivo": e.importacion.get("huella"), "hoja_asignaturas": e.datos["hoja_asignaturas"] or None,
        "replicas": None if e.prediccion is None else e.prediccion["replicas"],
        "horas_por_bloque": horas_por_bloque(e)})


@admitido
def filas_de(e: Escenario) -> dict[str, list[Fila]]:
    """``{tabla: filas}``, sin la columna ``carga``. Una tabla va después de las que nombra en sus claves.

    409 si la fotografía no está al día: sus alumnos por paralelo no serían los de este horario.
    """
    if e.prediccion is not None and not e.vigencia["alDia"]:
        raise ErrorEscenario(409, "fotografia_desactualizada",
                             f"La fotografía no está al día ({e.vigencia['motivo']}). Regenérala y archiva de nuevo.")
    campos = campos_interfaz(e)
    por_actividad = actividades(e)
    filas_grilla = _filas_de_bloques(e)
    asignaturas, paralelos = _asignaturas_y_paralelos(e, campos["asignaturas"], por_actividad)
    mallas = {m for a in campos["asignaturas"] for m in _mallas(a)} | {x["carrera"] for x in _etiquetas(e)}
    tablas: dict[str, Iterable[Fila]] = {
        "t_parametros": _parametros(e),
        "t_bloques": [{"bloque": b, "etiqueta": etiqueta_bloque(b), "dia": etiqueta_bloque(b)[:2],
                       "protegido": b in campos["bloquesProtegidos"]} for b in sorted(set(filas_grilla.values()))],
        "t_salas": [{"columna": s["columna"], "nombre": s["nombre"], "nombre_visible": s["nombreVisible"],
                     "nombre_busqueda": colapsar_espacios_js(s["nombre"].upper()), "capacidad": s["capacidad"],
                     "genesis": s["genesis"], "tipo_de_sala": s["pool"], "replica_de": s["replicaDe"]}
                    for s in campos["salas"]],
        "t_mallas": [{"malla": m, "carrera": carrera_de_malla(m)} for m in sorted(mallas)],
        "t_asignaturas": asignaturas,
        "t_asignatura_mallas": [{"asignatura": a["asignatura"], "malla": m}
                                for a in campos["asignaturas"] for m in _mallas(a)],
        "t_paralelos": paralelos,
        **_profesores(e, campos["entradas"], por_actividad),
        "t_celdas": _celdas(e, filas_grilla),
        "t_clases": [{"bloque": x["bloque"], "columna": x["columna"] + 1, "paralelo": x["paralelo"],
                      "actividad": x["actividad"], "replica": x["replica"], "pide_a3": x["pideA3"]}
                     for x in campos["entradas"]],
        "t_clase_profesores": [{"bloque": x["bloque"], "columna": x["columna"] + 1, "profesor": p}
                               for x in campos["entradas"] for p in _claves(x["profesores"])],
        "t_actividad_profesores": [{"paralelo": x["paralelo"], "actividad": x["actividad"], "profesor": p,
                                    "origen": x["origen"]} for x in por_actividad for p in _claves(x["profesores"])],
        **_prediccion(e),
    }
    return {t: [_limpia(f) for f in filas] for t, filas in tablas.items()}


def _limpia(fila: Fila) -> Fila:
    """SQLite no guarda un sustituto UTF-16 suelto."""
    return {k: utf8(v) if isinstance(v, str) else v for k, v in fila.items()}


def _claves(nombres: Iterable[str]) -> list[str]:
    """Las claves de esos profesores, sin repetir: «PÉREZ» y «PEREZ» son la misma persona."""
    return [k for k in dict.fromkeys(nombre_comparable(n) for n in nombres) if k]


def _mallas(asignatura: Mapping[str, Any]) -> list[str]:
    return list(dict.fromkeys(m.upper() for m in asignatura["carreras"]))


def _etiquetas(e: Escenario) -> list[dict[str, Any]]:
    return [] if e.prediccion is None else e.prediccion["etiquetas"]


def _parametros(e: Escenario) -> Iterator[Fila]:
    grupos: dict[str, Mapping[str, Any]] = {"configuracion": e.configuracion}
    if e.prediccion is not None:
        p = e.prediccion["parametros"]
        grupos["prediccion"] = {**{k: v for k, v in p.items() if k != "INGRESOS"},
                                **{f"INGRESOS.{c}": n for c, n in p["INGRESOS"].items()}}
    for grupo, valores in grupos.items():
        for k, v in valores.items():
            yield {"grupo": grupo, "clave": k, "valor": v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}


def _filas_de_bloques(e: Escenario) -> dict[int, int]:
    """``{fila de la grilla: bloque}`` de las filas que son un bloque."""
    bloques = ((i, id_bloque_de_fila(f)) for i, f in enumerate(e.grilla) if i)
    return {i: b for i, b in bloques if isinstance(b, int) and b >= 0}


def _celdas(e: Escenario, filas_grilla: Mapping[int, int]) -> list[Fila]:
    """Todo lo que ocupa una sala, con el criterio de ``motor.cambios.salas_libres``: la celda Curso no está
    vacía. Solo el tipo, nunca el texto."""
    cat = e.catalogo
    tipos = {(x["fila"], x["columna"]): tipo for tipo, clave in
             (("clase", "entradas"), ("fuera_de_listas", "excluidas"), ("invalida", "invalidas"))
             for x in cat.get(clave) or []}
    salida: dict[tuple[int, int], Fila] = {}
    for i, b in filas_grilla.items():
        for c in cat["columnasDeSala"]:
            t = texto(celda(e.grilla[i], c))
            if not t:
                continue
            if (b, c) in salida:
                raise ErrorEscenario(422, "bloque_repetido", f"El escenario tiene {etiqueta_bloque(b)} en dos filas, con dos "
                                     "clases en la misma sala. Importa la planilla de nuevo para archivarla.")
            tipo = "reserva" if es_reserva(t) else tipos.get((i, c), "otra")
            salida[b, c] = {"bloque": b, "columna": c + 1, "tipo": tipo}
    return list(salida.values())


def _asignaturas_y_paralelos(e: Escenario, conocidas: list[dict[str, Any]], por_actividad: list[dict[str, Any]]
                             ) -> tuple[list[Fila], list[Fila]]:
    """Todas las que nombra la carga: las del horario y las listas, la tabla de profesores y la predicción."""
    norm, listas = normalizacion_de(e.catalogo), e.datos["listas"]
    en_horario = set(e.catalogo["paralelos"])
    ids = sorted({*en_horario, *listas["paralelos"], *(x["paralelo"] for x in por_actividad)})
    paralelos = [{"paralelo": p, "asignatura": norm.curso(p), "numero": numero_real(p, norm),
                  "de_servicio": norm.externo(p), "en_horario": p in en_horario} for p in ids]
    datos = {a["asignatura"]: a for a in conocidas}
    siglas = sorted({*datos, *(p["asignatura"] for p in paralelos), *(x["clave"] for x in _etiquetas(e))})
    en_lista = set(listas["asignaturas"])
    asignaturas = [{"asignatura": s, "nombre": a.get("nombre") or None, "semestre_malla": a.get("semestre") or None,
                    "tipo": a.get("tipo") or None, "en_lista": s in en_lista}
                   for s in siglas for a in (datos.get(s, {}),)]
    return asignaturas, paralelos


def _profesores(e: Escenario, entradas: list[dict[str, Any]], por_actividad: list[dict[str, Any]]) -> dict[str, list[Fila]]:
    """Los del horario, la tabla por actividad y la de siglas. Del DIRECTORIO solo sale el tipo, y a quien solo
    está ahí no se le guarda [PROP, Histórico 3]."""
    siglas = e.recursos["nombrePorSigla"]
    nombres: dict[str, str] = {}
    for n in (*(n for x in entradas for n in x["profesores"]), *(n for x in por_actividad for n in x["profesores"]),
              *siglas.values()):
        if clave := nombre_comparable(n):
            nombres.setdefault(clave, n)
    directorio, por_tipo = directorio_por_nombre(e.datos.get("directorio")), siglas_por_tipo(e.grilla)
    return {"t_profesores": [{"profesor": k, "nombre": n, "tipo": tipo_profesor(n, directorio, e.recursos, por_tipo) or None}
                             for k, n in nombres.items()],
            "t_profesor_siglas": [{"sigla": s, "profesor": k} for s, n in siglas.items() if (k := nombre_comparable(n))]}


def _prediccion(e: Escenario) -> dict[str, list[Fila]]:
    """Vacías sin predicción. Los totales vienen por (malla, asignatura), con los de la asignatura repetidos en
    cada malla: aquí van una vez."""
    asignaturas: dict[str, Fila] = {}
    mallas: list[Fila] = []
    paralelos: list[Fila] = []
    if e.prediccion is not None and e.fotografia is not None:
        for x, t in zip(e.prediccion["etiquetas"], e.prediccion["resumen"]["totales"], strict=True):
            de_malla, sin_hom, hom, max_real, reprueban = t
            asignaturas[x["clave"]] = {"asignatura": x["clave"], "sin_homologar": sin_hom, "homologando": hom,
                                       "reprueban": reprueban, "maximo_real": max_real}
            mallas.append({"asignatura": x["clave"], "malla": x["carrera"], "semestre_malla": x["sem"], "alumnos": de_malla})
        r, norm = e.prediccion["replicas"], normalizacion_de(e.catalogo)
        # Si la asignatura no se predijo no hay cifra: un 0 se leería como «no se esperaba a nadie».
        paralelos = [{"paralelo": p, "alumnos": n / r}
                     for p, n in ocupacion_completa(e.catalogo, e.fotografia["alumnos"]).items()
                     if n or norm.curso(p) in asignaturas]
    return {"t_prediccion_asignaturas": list(asignaturas.values()), "t_prediccion_mallas": mallas,
            "t_prediccion_paralelos": paralelos}
