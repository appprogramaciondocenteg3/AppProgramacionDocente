"""Operaciones del escenario sobre el motor, y lo que la API muestra de él.

Sin reglas de negocio: junta las piezas de ``motor`` en el orden importar → predicción →
fotografía con su resumen. specs/escenario/SPEC.md.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from dataclasses import asdict, replace
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from app.escenarios.almacen import Almacen
from app.escenarios.modelo import ErrorEscenario, Escenario, utf8
from app.escenarios.profesores import CLAVE_HORAS, avisos_importacion
from app.escenarios.vistas import campos_interfaz, resumen_visible
from app.importacion import ResultadoImportacion
from app.importacion.libro import referencia
from motor.cambios import resumen_de_trabajo, trabajo_inicial
from motor.catalogo import normalizacion_de
from motor.config import config_por_defecto
from motor.formato import redondear_js
from motor.fotografia import siglas_invalidas
from motor.metricas import VENTANAS_V23
from motor.objeto_js import PROTOTIPO
from motor.prediccion import (
    EDITABLES, cargar_parametros, editables, generar_prediccion, matriz_prediccion, validar_parametros,
)
from motor.vigencia import hash_filas, huella_config_foto, huella_paralelos

# Del texto del motor: el tiempo (se genera con 0 segundos y aquí se pone el medido) y la frase
# final, que no vale en la API porque regenera la fotografía sola.
_INICIO_TEXTO = "Predicción lista en 0 s"
_RECORDATORIO = "Recuerda regenerar la Fotografía"
_ROL_QUE_AUTORIZA = "Administrador"  # lo que ve de ``autorizadoPor`` quien no es administrador (V-15)
# Lo que la API entrega del catálogo (el resto es de uso interno del motor).
_CATALOGO = ("asignaturas", "paralelos", "bloquesPorParalelo", "cursoParalelos", "entradas", "excluidas", "invalidas")
_DE_LA_FOTO = ("bloquesFoto", "busquedaLocal", "origen", "generada")  # la fotografía, sin sus alumnos
# La predicción sin lo interno: las asignaciones de cada alumno no salen por la API.
_PREDICCION = ("replicas", "semilla", "etiquetas", "resumen", "texto", "registro")


def ahora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def guardar_cambio(almacen: Almacen, escenario: Escenario, **cambios: Any) -> Escenario:
    return almacen.guardar(replace(escenario, version=escenario.version + 1, actualizado=ahora(), **cambios))


def _celda_con_palabra_de_js(datos: Mapping[str, Any]) -> tuple[str, str] | None:
    """``(referencia, texto)`` de la primera celda con una palabra de ``Object.prototype`` («constructor-01»).
    La referencia es la del archivo, también si la clase venía en una fila repetida (A14)."""
    grilla: Sequence[Sequence[Any]] = datos["horarios"]
    celdas = {(x["fila"] - 1, x["columna"] - 1): x["celda"] for x in datos["clases"]}
    return next(((celdas.get((i, c)) or referencia(i, c), v) for i, fila in enumerate(grilla) for c, v in enumerate(fila)
                 if isinstance(v, str) and any(p in v for p in PROTOTIPO)), None)


def crear(almacen: Almacen, resultado: ResultadoImportacion) -> Escenario:
    """Escenario nuevo con lo importado (``resultado.datos`` no es ``None``), con la normalización
    ``"v09"`` y las ventanas ``"v23"``. Un escenario guardado antes de la Sesión 13g no tiene
    ``modoVentanas`` y sigue en el modo antiguo (specs/escenario-ventanas).

    Los casos dudosos de los profesores (V-10) se agregan al informe como advertencias (Sesión 13f).

    Antes de guardarlo se comprueba que se pueda leer: si no, quedaría en la carpeta un archivo con
    datos reales que nadie puede abrir. Un paralelo llamado como una palabra de JS es un 422.
    """
    assert resultado.datos is not None
    datos = asdict(resultado.datos)
    creado = ahora()
    nuevo = Escenario(
        id=uuid4().hex, version=1, creado=creado, actualizado=creado,
        configuracion={"modoNormalizacion": "v09", "siglasConGuion": list(datos["siglas_con_guion"]),
                       "usarBusquedaLocal": config_por_defecto()["usarBusquedaLocal"],
                       "reservasComoBloqueo": True,  # V-21: una reserva no es una clase (equipo, 2026-12-17)
                       # V-23: dos clases en el mismo bloque son un choque, no 7 ventanas (Sesión 13g)
                       "modoVentanas": VENTANAS_V23},
        importacion={"informe": resultado.informe.a_dict(), "resumen": resultado.resumen, "datos": datos,
                     **({"huella": resultado.huella} if resultado.huella else {})})
    try:
        informe = nuevo.importacion["informe"]
        nuevo = replace(nuevo, importacion={**nuevo.importacion, "informe": {
            **informe, "avisos": [*informe["avisos"], *avisos_importacion(nuevo)]}})
        vista_escenario(nuevo)
    except (NotImplementedError, TypeError) as e:
        mala = _celda_con_palabra_de_js(datos)
        if mala is None:
            raise  # no es por un nombre de la planilla: que se vea el error
        raise ErrorEscenario(422, "dato_no_admitido", f"La celda {mala[0]} de HorariosYSalas dice «{utf8(mala[1])}», un "
                             "nombre que no se puede analizar. Corrígela e importa de nuevo.") from e
    return almacen.guardar(nuevo)


def fotografiar(escenario: Escenario, prediccion: Mapping[str, Any]) -> dict[str, Any]:
    """La fotografía de ``prediccion`` con la configuración de ``escenario``, y su origen.

    Origen: PF_Todo.gs › pfRegenerarFotografia_ (el cálculo y el origen; sin hoja, candado ni caché)
    """
    cfg = escenario.config_motor
    matriz = matriz_prediccion(prediccion["asignaciones"])
    t = trabajo_inicial(escenario.grilla, matriz, cfg, prediccion["replicas"], cfg["usarBusquedaLocal"])
    return {"alumnos": t["fotografia"], "bloquesFoto": t["bloquesFoto"], "busquedaLocal": t["busquedaLocal"],
            "origen": {"pred": hash_filas(matriz), "paralelos": huella_paralelos(escenario.catalogo),
                       "config": huella_config_foto(cfg)},
            "generada": ahora()}


def foto_antes(foto: Mapping[str, Any], alumnos: Sequence[Any]) -> dict[str, Any]:
    """Lo que guarda la pila para volver de la fotografía ``alumnos`` a ``foto``: solo los alumnos que
    cambiaron. Entera, cada entrada pesaría como la fotografía."""
    salida = {k: foto.get(k) for k in _DE_LA_FOTO}
    if len(alumnos) != len(foto["alumnos"]):  # solo si la predicción del archivo es otra
        return {**salida, "alumnos": foto["alumnos"]}
    return {**salida, "cambios": [[i, a] for i, (a, b) in enumerate(zip(foto["alumnos"], alumnos, strict=True)) if a != b]}


def volver_a(antes: Mapping[str, Any], alumnos: Sequence[Any]) -> dict[str, Any]:
    """El inverso de ``foto_antes``: la fotografía guardada, a partir de los ``alumnos`` de ahora."""
    if "alumnos" in antes:
        lista = antes["alumnos"]
    else:
        lista = list(alumnos)
        for i, a in antes["cambios"]:
            lista[i] = a
    return {"alumnos": lista, **{k: antes[k] for k in _DE_LA_FOTO}}


def con_entrada(escenario: Escenario, entrada: Mapping[str, Any], horarios: list[list[Any]] | None = None,
                cambios: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """La ``edicion`` de ``escenario`` con una entrada de deshacer más y, si vienen, otra grilla y más pendientes.
    Conserva lo demás que tenga la edición (la tabla de profesores, Sesión 13f)."""
    antes = escenario.edicion or {"pendientes": [], "pila": []}
    return {**antes, "horarios": escenario.grilla if horarios is None else horarios,
            "pendientes": [*antes["pendientes"], *cambios], "pila": [*antes["pila"], entrada]}


def regenerar(escenario: Escenario, usar_busqueda_local: bool) -> Escenario:
    """Reparte de nuevo a todos sobre la grilla de ahora. Es un paso que se puede deshacer y no
    agrega un pendiente (R-GUA-01). No guarda.

    Origen: PF_App.html › generarFotografia (sin la codificación, la planilla ni la interfaz)
    """
    antes = escenario.fotografia
    assert antes is not None and escenario.prediccion is not None
    nuevo = replace(escenario, configuracion={**escenario.configuracion, "usarBusquedaLocal": usar_busqueda_local})
    foto = fotografiar(nuevo, escenario.prediccion)
    entrada = {"nPendientes": 0, "celdas": [], "regeneracion": True, "replicas": escenario.prediccion["replicas"],
               "fotoAntes": foto_antes(antes, foto["alumnos"])}
    return replace(nuevo, fotografia=foto, edicion=con_entrada(escenario, entrada))


def configurar(almacen: Almacen, id_escenario: str, version: int, usar_busqueda_local: bool | None,
               horas_por_bloque: float | None = None, quitar_horas: bool = False) -> Escenario:
    """Guarda ``usarBusquedaLocal`` y, si cambia y hay predicción, regenera la fotografía, que se
    puede deshacer. Conserva los cambios pendientes. Guarda también ``horasPorBloque`` (Sesión 13f),
    que no pide regenerar. ``None``: no se cambia. Con los mismos valores no cambia nada.
    ``quitar_horas`` (Sesión 13h) borra ``horasPorBloque``; si no estaba, no cambia nada.

    Origen: PF_Todo.gs › pfFijarMejoraLocal_ (``usarBusquedaLocal``)
    """
    with almacen.cambio(id_escenario, version) as actual:
        nuevo = actual
        if horas_por_bloque is not None and horas_por_bloque != actual.configuracion.get(CLAVE_HORAS):
            nuevo = replace(nuevo, configuracion={**nuevo.configuracion, CLAVE_HORAS: horas_por_bloque})
        if quitar_horas and CLAVE_HORAS in actual.configuracion:
            nuevo = replace(nuevo, configuracion={k: v for k, v in nuevo.configuracion.items() if k != CLAVE_HORAS})
        if usar_busqueda_local is not None and usar_busqueda_local != actual.configuracion["usarBusquedaLocal"]:
            if actual.fotografia is not None:
                nuevo = regenerar(nuevo, usar_busqueda_local)
            else:
                nuevo = replace(nuevo, configuracion={**nuevo.configuracion, "usarBusquedaLocal": usar_busqueda_local})
        return actual if nuevo is actual else guardar_cambio(almacen, nuevo)


def parametros_por_defecto() -> dict[str, Any]:
    """Los valores por defecto de los parámetros editables de la predicción."""
    return editables(cargar_parametros({}))


def parametros_de(escenario: Escenario) -> dict[str, Any]:
    """Los parámetros de la última predicción o, si no hay, los valores por defecto."""
    if escenario.prediccion is not None:
        return escenario.prediccion["parametros"]
    return parametros_por_defecto()


def _exigir_completos(parametros: Mapping[str, Any]) -> None:
    """``ValueError`` si falta un parámetro o sobra uno. ``validar_parametros``, como el original,
    toma por falso o 0 los interruptores e ingresos que faltan: se simularía otro semestre sin avisar."""
    faltan = [k for k in EDITABLES if k not in parametros]
    if faltan:
        raise ValueError(f"Faltan parámetros: {', '.join(faltan)}.")
    sobran = [utf8(k) for k in parametros if k not in EDITABLES]
    if sobran:
        raise ValueError(f"Parámetros desconocidos: {', '.join(sobran)}.")


def _texto(texto: str, segundos: float) -> str:
    """El texto del motor con los segundos medidos y sin el recordatorio final (equipo, 2026-12-15)."""
    con_tiempo = texto.replace(_INICIO_TEXTO, f"Predicción lista en {int(redondear_js(segundos))} s", 1)
    antes, frase, _ = con_tiempo.rpartition(_RECORDATORIO)
    return antes.rstrip() if frase else con_tiempo


def _sin_fotografias(edicion: dict[str, Any] | None) -> dict[str, Any] | None:
    """La edición cuando cambia la predicción: las fotografías de la pila son de otros alumnos.

    Deshacer una edición que repartía (``repartir``) reparte de nuevo sobre la grilla restaurada; una
    regeneración anterior ya no tiene a qué volver y sale de la pila [PROP, Sesión 13c].
    """
    if edicion is None:
        return None
    pila = [{**{k: v for k, v in u.items() if k != "fotoAntes"}, "repartir": True} if "fotoAntes" in u else u
            for u in edicion["pila"] if not u.get("regeneracion")]
    return {**edicion, "pila": pila}


def predecir(almacen: Almacen, id_escenario: str, version: int, parametros: Mapping[str, Any] | None) -> Escenario:
    """Genera la predicción y su fotografía sobre la grilla de ahora, y las guarda juntas. Conserva los
    cambios pendientes. Un error no cambia nada."""
    with almacen.cambio(id_escenario, version) as actual:
        try:
            elegidos = parametros_de(actual) if parametros is None else parametros
            _exigir_completos(elegidos)
            p = validar_parametros(elegidos)
        except ValueError as e:
            raise ErrorEscenario(422, "parametros_invalidos", str(e)) from e
        datos = actual.datos
        inicio = time.perf_counter()
        try:
            r = generar_prediccion(datos["mallas"], datos["alumnos"], actual.grilla, p)
        except ValueError as e:
            raise ErrorEscenario(422, "prediccion_imposible", str(e)) from e
        prediccion = {**r, "parametros": p, "texto": _texto(r["texto"], time.perf_counter() - inicio)}
        return guardar_cambio(almacen, actual, prediccion=prediccion, fotografia=fotografiar(actual, prediccion),
                              edicion=_sin_fotografias(actual.edicion))


# --- Lo que muestra la API ---


def avisos(escenario: Escenario) -> list[dict[str, Any]]:
    """Celdas y siglas que el motor salta por estar mal escritas (V-03), como avisos del informe.

    Una sigla repetida da un aviso, con cuántos alumnos simulados la piden.
    """
    catalogo = escenario.catalogo
    salida = [{"nivel": "salto_clase", "codigo": "paralelo_invalido", "hoja": "HorariosYSalas",
               "celda": referencia(x["fila"], x["columna"]), "texto": x["texto"],
               "mensaje": f"Paralelo mal escrito: {x['motivo']}. Esa clase no cuenta."}
              for x in catalogo["invalidas"]]
    if escenario.prediccion is None:
        return salida
    piden: dict[str, int] = {}  # sigla → alumnos simulados
    for _, siglas in escenario.prediccion["asignaciones"]:
        for s in dict.fromkeys(siglas.split(", ")):
            piden[s] = piden.get(s, 0) + 1
    for x in siglas_invalidas(matriz_prediccion([[1, ", ".join(piden)]]), catalogo):
        salida.append({"nivel": "advertencia", "codigo": "sigla_invalida", "hoja": "MALLAS", "celda": "",
                       "texto": x["texto"],
                       "mensaje": f"Sigla mal escrita: {x['motivo']}. La piden {piden[x['texto']]} alumnos simulados "
                                  "y no entra en la fotografía."})
    return salida


def vista_fotografia(escenario: Escenario) -> dict[str, Any] | None:
    """Resumen de la fotografía (cifras ya divididas por R) y su origen; ``None`` si no hay.

    ``choquesTop`` va sin ``servicio``, que siempre es ``False``, y ``peores`` con el número real
    del paralelo (equipo, 2026-12-15).

    Origen: PF_Todo.gs › pfResumenFotografia y pfResumenDeContexto_ (sin la caché de Sheets)
    """
    trabajo, ctx = escenario.trabajo, escenario.contexto
    if trabajo is None or ctx is None or escenario.fotografia is None:
        return None
    resumen = resumen_visible(resumen_de_trabajo(trabajo, ctx), normalizacion_de(escenario.catalogo))
    return {"resumen": resumen, "replicas": trabajo["replicas"], "busquedaLocal": trabajo["busquedaLocal"],
            "origen": escenario.fotografia["origen"]}


def vista_prediccion(escenario: Escenario) -> dict[str, Any] | None:
    p = escenario.prediccion
    if p is None:
        return None
    return {**{k: p[k] for k in _PREDICCION}, "alumnosSimulados": len(p["asignaciones"])}


def cambio_visible(cambio: dict[str, Any], con_personas: bool) -> dict[str, Any]:
    """El Cambio como lo ve quien lo pide: sin ``con_personas``, su excepción dice el rol de quien la
    autorizó (siempre un administrador) y no quién fue (V-15, 2026-12-22)."""
    x = cambio.get("excepcion")
    if con_personas or not isinstance(x, Mapping):
        return cambio
    return {**cambio, "excepcion": {**x, "autorizadoPor": _ROL_QUE_AUTORIZA}}


def vista_edicion(escenario: Escenario, con_personas: bool = False) -> dict[str, Any]:
    """Los Cambios aplicados, en orden, y cuántas veces se puede deshacer. Quién autorizó una excepción
    solo va con ``con_personas``: por defecto se oculta."""
    edicion = escenario.edicion or {"pendientes": [], "pila": []}
    return {"pendientes": [cambio_visible(c, con_personas) for c in edicion["pendientes"]],
            "porDeshacer": len(edicion["pila"])}


def vista_escenario(escenario: Escenario, con_personas: bool = False) -> dict[str, Any]:
    catalogo, campos = escenario.catalogo, campos_interfaz(escenario)
    return {
        "escenarioId": escenario.id, "version": escenario.version, "creado": escenario.creado,
        "actualizado": escenario.actualizado, "configuracion": escenario.configuracion,
        "cargada": True, "informe": escenario.importacion["informe"], "resumen": escenario.importacion["resumen"],
        "catalogo": {**{k: catalogo[k] for k in _CATALOGO}, "entradas": campos["entradas"]},
        **{k: campos[k] for k in ("salas", "asignaturas", "profesores", "bloquesProtegidos")},
        "profesoresSinSigla": campos["profesoresSinSigla"],  # Sesión 13h
        "avisos": avisos(escenario), "fotografia": vista_fotografia(escenario),
        "edicion": vista_edicion(escenario, con_personas),
    }
