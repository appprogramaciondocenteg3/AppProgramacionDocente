"""Otras ediciones (R-EDI): tipo, A3, eliminar, intercambiar salas, cambiar sala y profesores.

Sesión 11b. Como ``cambios/pendientes.py``: cada edición recibe el «trabajo» y devuelve uno
nuevo con su Cambio en ``pendientes`` y su entrada de deshacer en ``pila`` (R-GUA-01), sin
mutar lo que recibe [PROP]. ``entrada`` es la entrada del catálogo de la clase elegida
(``mov.entrada``: ``fila``, ``columna`` base 0, ``bloque``, ``sala``) y ``nombres_sala`` el
``salasInfo`` de la grilla cargada. Ver specs/otras-ediciones/SPEC.md.

Los diagnósticos se importan dentro de las funciones: ``motor.diagnosticos`` importa
``motor.cambios.grilla`` y un import al cargar el módulo sería circular.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from motor.cambios.grilla import escribir_en_copia, estudiantes_de_celda, fila_js, leer_celda, salas_libres
from motor.cambios.mover import columna_replica, mover_en_grilla
from motor.cambios.pendientes import Trabajo, aplicar_cambio, celdas_de
from motor.cambios.simulacion import repartir_de_nuevo, replicas_o_uno
from motor.catalogo import columnas_replica, construir_catalogo, normalizacion_de_config, texto
from motor.catalogo.grilla import Grilla
from motor.constantes import etiqueta_bloque
from motor.formato import recortar_js, texto_js
from motor.fotografia import codificar_fotografia
from motor.movimientos.analisis import NOMBRE_ACTIVIDAD
from motor.objeto_js import PROTOTIPO, indice_js, ordenar_claves, verdadero
from motor.recursos import profesor_del_paralelo

LIMPIAR = (0, 1, 2, 4)  # Curso, Actividad, Profesores y Est. (la Sala, 3, se queda)


def _nombre(nombres_sala: Mapping[int, str] | None, columna: int, respaldo: object = "") -> str:
    """``(salasInfo[c] || {}).nombre || respaldo`` para concatenar en un texto."""
    n = (nombres_sala or {}).get(columna)
    return texto_js(n if verdadero(n) else respaldo)


def _columnas_con_replica(grilla: Grilla, config: Mapping[str, Any], entrada: Mapping[str, Any],
                          paralelo: object) -> tuple[list[int], int]:
    """``[e.columna]`` y la columna de su réplica si tiene el mismo paralelo; y esa columna (o −1)."""
    rep = columna_replica(grilla, columnas_replica(grilla, config), entrada["fila"], entrada["columna"], paralelo,
                          normalizacion=normalizacion_de_config(config))
    return [entrada["columna"]] + ([rep] if rep >= 0 else []), rep


def _escribir(grilla: Grilla, escrituras: Iterable[tuple[int, int, Any]]) -> list[Any]:
    """Copia superficial de la grilla con las escrituras ``(fila, columna, valor)`` en orden."""
    g: list[Any] = list(grilla)
    copiadas: set[int] = set()
    for f, c, v in escrituras:
        escribir_en_copia(g, copiadas, f, c, v)
    return g


def cambiar_tipo(trabajo: Mapping[str, Any], config: Mapping[str, Any], entrada: Mapping[str, Any],
                 paralelo: str, tipo: str) -> Trabajo:
    """Cambia el tipo (Actividad) de la clase y el de su réplica; la fotografía no cambia (R-EDI-02).

    ``ValueError`` si ``tipo`` no es uno de los 4 [PROP]: JS escribe la grilla y después lanza
    ``TypeError`` al armar el texto; la interfaz nunca lo ofrece.

    Origen: PF_App.html › cambiarTipo
    """
    if not isinstance(tipo, str) or tipo not in NOMBRE_ACTIVIDAD:
        raise ValueError(f"tipo desconocido: {tipo!r} (se espera uno de {tuple(NOMBRE_ACTIVIDAD)})")
    grilla = trabajo["grilla"]
    ef, ec = entrada["fila"], entrada["columna"]
    cols, _ = _columnas_con_replica(grilla, config, entrada, paralelo)
    undo = {"celdas": celdas_de(grilla, [[ef, c] for c in cols]), "estado": trabajo["estado"]}
    antes = texto(leer_celda(grilla, ef, ec + 1)).upper()
    g = _escribir(grilla, [(ef, c + 1, tipo) for c in cols])
    nombre_antes = NOMBRE_ACTIVIDAD.get(antes) or antes or "sin tipo"
    cambio = {"tipo": "actividad", "paralelo": paralelo, "fila": ef + 1, "columna": ec + 1, "actividad": tipo,
              "verificado": 0,
              "texto": paralelo + " en " + etiqueta_bloque(entrada["bloque"]) + ": " + nombre_antes.lower()
              + " → " + NOMBRE_ACTIVIDAD[tipo].lower()}
    return aplicar_cambio(trabajo, [cambio], undo, grilla=g)


def alternar_a3(trabajo: Mapping[str, Any], entrada: Mapping[str, Any], paralelo: str,
                nombres_sala: Mapping[int, str] | None = None) -> Trabajo:
    """Pide la sala A3 (``A3*`` en la celda Sala) o la quita (el nombre de la sala, o ``''``).
    Solo la clase: la réplica conserva su marca [OBS] (R-EDI-04).

    Origen: PF_App.html › alternarA3
    """
    from motor.diagnosticos.comun import es_a3_celda

    grilla = trabajo["grilla"]
    f, c = entrada["fila"], entrada["columna"]
    marcada = es_a3_celda(grilla, f, c)
    undo = {"celdas": celdas_de(grilla, [[f, c]]), "estado": trabajo["estado"]}
    n = (nombres_sala or {}).get(c)
    g = _escribir(grilla, [(f, c + 3, (n if verdadero(n) else "") if marcada else "A3*")])
    cambio = {"tipo": "a3", "paralelo": paralelo, "verificado": 0,
              "texto": paralelo + " en " + etiqueta_bloque(entrada["bloque"]) + ": "
              + ("ya no pide la sala A3" if marcada else "pide la sala A3")}
    return aplicar_cambio(trabajo, [cambio], undo, grilla=g)


def eliminar_clase(trabajo: Mapping[str, Any], config: Mapping[str, Any], prediccion: Sequence[Any],
                   entrada: Mapping[str, Any], paralelo: str) -> Trabajo:
    """Elimina la clase y su réplica (Curso, Actividad, Profesores y Est.) y reparte de nuevo a
    todos con el catálogo rearmado (R-EDI-03). Si el paralelo ya no tiene clases agrega el
    cambio ``foto`` y la entrada de deshacer quita 2 pendientes. [OBS] Las dos ramas dejan la
    misma fotografía (las dos reparten igual); ``verificado`` es ``None``.

    Origen: PF_App.html › eliminarClase
    """
    grilla = trabajo["grilla"]
    ef = entrada["fila"]
    cols, rep = _columnas_con_replica(grilla, config, entrada, paralelo)
    undo: dict[str, Any] = {"nPendientes": 1, "celdas": celdas_de(grilla, [[ef, c] for c in cols]),
                            "estado": trabajo["estado"], "fotografia": list(trabajo["fotografia"]),
                            "bloquesFoto": trabajo["bloquesFoto"]}
    act = texto(leer_celda(grilla, ef, entrada["columna"] + 1)).upper()
    g = _escribir(grilla, [(ef, c + o, "") for c in cols for o in LIMPIAR])
    cambios: list[dict[str, Any]] = [{
        "tipo": "eliminar", "paralelo": paralelo, "fila": ef + 1, "columna": entrada["columna"] + 1,
        "verificado": None, "limpiar": [[ef + 1, c + 1] for c in cols],
        "texto": "Se elimina " + (NOMBRE_ACTIVIDAD.get(act) or "la clase").lower() + " de " + paralelo + " en "
        + etiqueta_bloque(entrada["bloque"]) + (" (y su réplica)" if rep >= 0 else "")}]
    cat = construir_catalogo(g, config)
    r = repartir_de_nuevo(cat, prediccion, config, trabajo["busquedaLocal"], trabajo["fotografia"])
    if paralelo not in cat["bloquesPorParalelo"] and paralelo in PROTOTIPO:
        raise NotImplementedError(f"paralelo {paralelo!r}: clave de Object.prototype")
    if not verdadero(cat["bloquesPorParalelo"].get(paralelo)):
        # era su última clase: sale del horario y sus alumnos se reparten (fotografía regenerada)
        cambios.append({"tipo": "foto", "codificada": codificar_fotografia(r["fotografia"]),
                        "replicas": replicas_o_uno(trabajo["replicas"]), "busquedaLocal": trabajo["busquedaLocal"],
                        "texto": "Fotografía regenerada: " + paralelo + " ya no tiene clases"})
        undo["nPendientes"] = 2
    return aplicar_cambio(trabajo, cambios, undo, grilla=g, fotografia=r["fotografia"], estado=r["estado"],
                          bloquesFoto=r["bloquesFoto"])


def _contar(n: int, uno: str, varios: str) -> str:
    return str(n) + " " + (uno if n == 1 else varios)


def _hasta_cuatro(ks: Sequence[str]) -> str:
    """«(A, B, C, D…)»."""
    return "(" + ", ".join(ks[:4]) + ("…" if len(ks) > 4 else "") + ")"


def eliminar_varios(trabajo: Mapping[str, Any], grupos: Mapping[str, Any], marcados: Iterable[str]) -> Trabajo:
    """Saca de la grilla las celdas de los grupos marcados (cambio ``eliminarVarios``); la
    fotografía no cambia: no estaban en la simulación (R-DIA-07). ``grupos`` es la salida de
    ``diagnosticos.fuera_de_planilla`` (en el modo de quien llama); las claves marcadas que
    ya no están se ignoran y las demás van en el orden de ``Object.keys``. Sin ninguna, no
    hace nada. ``"__proto__"`` se ignora: en JS, ``marcadosFuera["__proto__"] = true`` no
    crea una clave propia (revisión 11b, H1). Las reservas de ``grupos_de_bloqueos`` (V-21,
    Sesión RC4) se nombran aparte en el texto, contando celdas: no son cursos.

    Origen: PF_App.html › eliminarFuera
    """
    from motor.diagnosticos.fuera import MOTIVO_RESERVA

    ks = []
    for k in ordenar_claves({k: True for k in marcados if k != "__proto__"}):
        if k not in grupos and k in PROTOTIPO:
            raise NotImplementedError(f"clave {k!r}: clave de Object.prototype")  # JS: grupos[k].celdas falla
        if verdadero(grupos.get(k)):
            ks.append(k)
    if not ks:
        return dict(trabajo)
    grilla = trabajo["grilla"]
    celdas = [c for k in ks for c in grupos[k]["celdas"]]
    undo = {"nPendientes": 1, "celdas": celdas_de(grilla, [[c["fila"], c["columna"]] for c in celdas]),
            "estado": trabajo["estado"]}
    g = _escribir(grilla, [(c["fila"], c["columna"] + o, "") for c in celdas for o in LIMPIAR])

    def paralelo_de(c: Mapping[str, Any]) -> str:
        u = next(u for u in undo["celdas"] if u["fila"] == c["fila"] and u["columna"] == c["columna"])
        return texto(indice_js(u["valores"], 0))

    reservas = [k for k in ks if grupos[k].get("motivo") == MOTIVO_RESERVA]
    cursos = [k for k in ks if k not in reservas]
    partes = []
    if cursos:
        partes.append(_contar(len(cursos), "curso", "cursos") + " que no están en la planilla " + _hasta_cuatro(cursos))
    if reservas:
        n = sum(len(grupos[k]["celdas"]) for k in reservas)
        partes.append(_contar(n, "reserva", "reservas") + " de sala " + _hasta_cuatro(reservas))
    cambio = {"tipo": "eliminarVarios", "verificado": None,
              "celdas": [{"fila": c["fila"] + 1, "columna": c["columna"] + 1, "paralelo": paralelo_de(c)}
                         for c in celdas],
              "limpiar": [[c["fila"] + 1, c["columna"] + 1] for c in celdas],
              "texto": "Se eliminan de la grilla " + " y ".join(partes)}
    return aplicar_cambio(trabajo, [cambio], undo, grilla=g)


def eliminar_fuera(trabajo: Mapping[str, Any], config: Mapping[str, Any], marcados: Iterable[str]) -> Trabajo:
    """``eliminar_varios`` con los grupos de ``fuera_de_planilla`` (modo ``"antiguo"``) de la
    grilla del trabajo.

    Origen: PF_App.html › eliminarFuera
    """
    from motor.diagnosticos.fuera import fuera_de_planilla

    grilla = trabajo["grilla"]
    return eliminar_varios(trabajo, fuera_de_planilla(construir_catalogo(grilla, config), grilla), marcados)


def eliminar_reservas(trabajo: Mapping[str, Any], marcados: Iterable[str]) -> Trabajo:
    """Borra en lote las reservas marcadas (por el texto de su celda) y libera sus salas: V-21
    [CONF Ignacio 2026-12-14], Sesión RC4. Es ``eliminar_varios`` con los grupos de
    ``grupos_de_bloqueos`` de la grilla del trabajo. Sin equivalente en el código antiguo,
    que las borra con los cursos fuera de la planilla (``eliminar_fuera``)."""
    from motor.diagnosticos.fuera import grupos_de_bloqueos

    return eliminar_varios(trabajo, grupos_de_bloqueos(trabajo["grilla"]), marcados)


def intercambiar_salas(trabajo: Mapping[str, Any], op: Mapping[str, Any],
                       nombres_sala: Mapping[int, str] | None = None) -> Trabajo:
    """Intercambia Curso, Actividad, Profesores y Est. de dos salas del mismo bloque (la Sala y
    su marca A3 se quedan); la fotografía no cambia. ``op``: ``{id, a: {e, de}, b: {e, de}}``
    (una operación ``intercambio`` de ``diagnosticos.sugerencias_distribucion``).

    Origen: PF_App.html › intercambiarSalas
    """
    grilla = trabajo["grilla"]
    f, c1, c2 = op["a"]["e"]["fila"], op["a"]["de"], op["b"]["de"]
    undo = {"celdas": celdas_de(grilla, [[f, c1], [f, c2]]), "estado": trabajo["estado"]}
    escrituras = []
    for k in LIMPIAR:
        a, b = leer_celda(grilla, f, c1 + k), leer_celda(grilla, f, c2 + k)
        escrituras += [(f, c1 + k, b), (f, c2 + k, a)]
    g = _escribir(grilla, escrituras)
    cambio = {"tipo": "intercambio", "verificado": 0, "formatos": [[f + 1, c1 + 1, f + 1, c2 + 1]],
              "texto": etiqueta_bloque(op["id"]) + ": " + texto_js(op["a"]["e"]["paralelo"]) + " y "
              + texto_js(op["b"]["e"]["paralelo"]) + " intercambian sala (" + _nombre(nombres_sala, c1) + " ↔ "
              + _nombre(nombres_sala, c2) + ")"}
    return aplicar_cambio(trabajo, [cambio], undo, grilla=g)


def aplicar_cambio_sala(trabajo: Mapping[str, Any], config: Mapping[str, Any], entrada: Mapping[str, Any],
                        paralelo: str, columna: int, nombres_sala: Mapping[int, str] | None = None) -> Trabajo:
    """Cambia la clase a la sala de la columna ``columna`` (base 0) del mismo bloque, con
    ``mover_en_grilla`` (la A3 viaja; la réplica acompaña o se quita). No reparte alumnos:
    el Cambio es un movimiento sin ``tipo`` con ``reubicar: false`` (R-EDI-01).

    Origen: PF_App.html › aplicarCambioSala
    """
    grilla = trabajo["grilla"]
    ef, ec = entrada["fila"], entrada["columna"]
    _, rep = _columnas_con_replica(grilla, config, entrada, paralelo)
    tocadas = [[ef, ec], [ef, columna]] + ([[ef, rep]] if rep >= 0 else [])
    undo = {"celdas": celdas_de(grilla, tocadas), "estado": trabajo["estado"]}
    g, nota, formatos = mover_en_grilla(grilla, entrada, ef, columna, paralelo, config, nombres_sala)
    cambio = {"paralelo": paralelo, "fila": ef + 1, "columna": ec + 1, "destino": entrada["bloque"],
              "columnaDestino": columna + 1, "reubicar": False, "formatos": formatos, "reubicados": 0,
              "verificado": 0,
              "texto": paralelo + ": " + etiqueta_bloque(entrada["bloque"]) + ", sala "
              + _nombre(nombres_sala, ec, entrada.get("sala")) + " → " + _nombre(nombres_sala, columna) + nota}
    return aplicar_cambio(trabajo, [cambio], undo, grilla=g)


def salas_mismo_bloque(grilla: Grilla, entrada: Mapping[str, Any], config: Mapping[str, Any] | None) -> list[Any]:
    """Las salas libres del bloque de la clase, para cambiarla de sala (R-MOV-07 con su Est.).

    Origen: PF_App.html › abrirCambioSala
    """
    f = entrada["fila"]
    est = estudiantes_de_celda(fila_js(grilla, f), entrada["columna"])
    return salas_libres(grilla, f, -1, est, config)


def cambiar_sala(trabajo: Mapping[str, Any], config: Mapping[str, Any], entrada: Mapping[str, Any], paralelo: str,
                 sala: Mapping[str, Any], nombres_sala: Mapping[int, str] | None = None) -> Trabajo:
    """``aplicar_cambio_sala`` con una sala de ``salas_mismo_bloque`` (``columna`` en base 1).
    El rearme (``reconstruir``) lo hace quien llama con ``contexto_de_trabajo``.

    Origen: PF_App.html › cambiarSala
    """
    return aplicar_cambio_sala(trabajo, config, entrada, paralelo, sala["columna"] - 1, nombres_sala)


def invertir_profesores(trabajo: Mapping[str, Any], config: Mapping[str, Any], paralelo: str) -> Trabajo:
    """Invierte «A, B» → «B, A» (cátedra ↔ taller) en Profesores de todas las clases del
    paralelo; en las ayudantías, «(B, A)» (R-EDI-05). Los nombres salen de la primera clase
    que no es ayudantía y tiene profesor; con menos de 2, no hace nada. [OBS] No mira la
    condición del botón (``se_puede_invertir``): con «A, B, C» da «B, A, C».

    Origen: PF_App.html › invertirProfesores
    """
    from motor.diagnosticos.comun import texto_paralelo

    grilla = trabajo["grilla"]
    es = [e for e in construir_catalogo(grilla, config)["entradas"] if e["paralelo"] == paralelo]
    e0 = next((e for e in es if e["actividad"] != "AYUDANTIA" and texto(e["profesor"])), None)
    if e0 is None:
        return dict(trabajo)
    nombres = [n for n in (recortar_js(x) for x in texto(e0["profesor"]).split(",")) if n]
    if len(nombres) < 2:
        return dict(trabajo)
    nuevo = ", ".join([nombres[1], nombres[0]] + nombres[2:])
    undo = {"celdas": celdas_de(grilla, [[e["fila"], e["columna"]] for e in es]), "estado": trabajo["estado"]}
    g = _escribir(grilla, [(e["fila"], e["columna"] + 2, "(" + nuevo + ")" if e["actividad"] == "AYUDANTIA" else nuevo)
                           for e in es])
    texto_p = texto_paralelo(paralelo, normalizacion=normalizacion_de_config(config))
    cambio = {"tipo": "profesores", "paralelo": texto_p, "texto": nuevo, "verificado": 0,
              "descripcion": paralelo + ": profesores «" + texto_js(e0["profesor"]) + "» → «" + nuevo + "» (cátedra "
              + nombres[1] + ", taller " + nombres[0] + ")"}
    return aplicar_cambio(trabajo, [cambio], undo, grilla=g)


def se_puede_invertir(recursos: Mapping[str, Any] | None, paralelo: str) -> bool:
    """¿La app ofrece «invertir cátedra ↔ taller»? El paralelo tiene profesores, cátedra y
    taller, y algún tipo con otra lista de profesores que el primero [OBS].

    Origen: PF_App.html › pintarDetalleClase (la condición del botón)
    """
    prof = profesor_del_paralelo(recursos, paralelo)
    if not prof["profesores"]:
        return False
    pa = prof["porActividad"] or {}
    tipos = [t for t in pa if pa[t]]
    distintos = any(",".join(pa[t]) != ",".join(pa[tipos[0]]) for t in tipos)
    return "CATEDRA" in pa and "TALLER" in pa and distintos


__all__ = ["alternar_a3", "aplicar_cambio_sala", "cambiar_sala", "cambiar_tipo", "eliminar_clase", "eliminar_fuera",
           "eliminar_reservas", "eliminar_varios", "intercambiar_salas", "invertir_profesores", "salas_mismo_bloque",
           "se_puede_invertir"]
