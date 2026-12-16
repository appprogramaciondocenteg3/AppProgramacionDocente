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
from app.escenarios.vistas import campos_interfaz, resumen_visible
from app.importacion import ResultadoImportacion
from app.importacion.libro import referencia
from motor.cambios import resumen_de_trabajo, trabajo_inicial
from motor.catalogo import normalizacion_de
from motor.config import config_por_defecto
from motor.formato import redondear_js
from motor.fotografia import siglas_invalidas
from motor.objeto_js import PROTOTIPO
from motor.prediccion import (
    EDITABLES, cargar_parametros, editables, generar_prediccion, matriz_prediccion, validar_parametros,
)
from motor.vigencia import hash_filas, huella_config_foto, huella_paralelos

# Del texto del motor: el tiempo (se genera con 0 segundos y aquí se pone el medido) y la frase
# final, que no vale en la API porque regenera la fotografía sola.
_INICIO_TEXTO = "Predicción lista en 0 s"
_RECORDATORIO = "Recuerda regenerar la Fotografía"
# Lo que la API entrega del catálogo (el resto es de uso interno del motor).
_CATALOGO = ("asignaturas", "paralelos", "bloquesPorParalelo", "cursoParalelos", "entradas", "excluidas", "invalidas")
# La predicción sin lo interno: las asignaciones de cada alumno no salen por la API.
_PREDICCION = ("replicas", "semilla", "etiquetas", "resumen", "texto", "registro")


def _ahora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _guardar_cambio(almacen: Almacen, escenario: Escenario, **cambios: Any) -> Escenario:
    return almacen.guardar(replace(escenario, version=escenario.version + 1, actualizado=_ahora(), **cambios))


def _celda_con_palabra_de_js(grilla: Sequence[Sequence[Any]]) -> tuple[str, str] | None:
    """``(referencia, texto)`` de la primera celda con una palabra de ``Object.prototype`` («constructor-01»)."""
    return next(((referencia(i, c), v) for i, fila in enumerate(grilla) for c, v in enumerate(fila)
                 if isinstance(v, str) and any(p in v for p in PROTOTIPO)), None)


def crear(almacen: Almacen, resultado: ResultadoImportacion) -> Escenario:
    """Escenario nuevo con lo importado (``resultado.datos`` no es ``None``), en modo ``"v09"``.

    Antes de guardarlo se comprueba que se pueda leer: si no, quedaría en la carpeta un archivo con
    datos reales que nadie puede abrir. Un paralelo llamado como una palabra de JS es un 422.
    """
    assert resultado.datos is not None
    datos = asdict(resultado.datos)
    ahora = _ahora()
    nuevo = Escenario(
        id=uuid4().hex, version=1, creado=ahora, actualizado=ahora,
        configuracion={"modoNormalizacion": "v09", "siglasConGuion": list(datos["siglas_con_guion"]),
                       "usarBusquedaLocal": config_por_defecto()["usarBusquedaLocal"]},
        importacion={"informe": resultado.informe.a_dict(), "resumen": resultado.resumen, "datos": datos})
    try:
        vista_escenario(nuevo)
    except (NotImplementedError, TypeError) as e:
        mala = _celda_con_palabra_de_js(datos["horarios"])
        if mala is None:
            raise  # no es por un nombre de la planilla: que se vea el error
        raise ErrorEscenario(422, "dato_no_admitido", f"La celda {mala[0]} de HorariosYSalas dice «{utf8(mala[1])}», un "
                             "nombre que no se puede analizar. Corrígela e importa de nuevo.") from e
    return almacen.guardar(nuevo)


def _fotografiar(escenario: Escenario, prediccion: Mapping[str, Any]) -> dict[str, Any]:
    """La fotografía de ``prediccion`` con la configuración de ``escenario``, y su origen.

    Origen: PF_Todo.gs › pfRegenerarFotografia_ (el cálculo y el origen; sin hoja, candado ni caché)
    """
    cfg = escenario.config_motor
    matriz = matriz_prediccion(prediccion["asignaciones"])
    t = trabajo_inicial(escenario.datos["horarios"], matriz, cfg, prediccion["replicas"], cfg["usarBusquedaLocal"])
    return {"alumnos": t["fotografia"], "bloquesFoto": t["bloquesFoto"], "busquedaLocal": t["busquedaLocal"],
            "origen": {"pred": hash_filas(matriz), "paralelos": huella_paralelos(escenario.catalogo),
                       "config": huella_config_foto(cfg)},
            "generada": _ahora()}


def configurar(almacen: Almacen, id_escenario: str, version: int, usar_busqueda_local: bool) -> Escenario:
    """Guarda ``usarBusquedaLocal`` y, si hay predicción, regenera la fotografía. Con el mismo
    valor no cambia nada.

    Origen: PF_Todo.gs › pfFijarMejoraLocal_
    """
    with almacen.cambio(id_escenario, version) as actual:
        if usar_busqueda_local == actual.configuracion["usarBusquedaLocal"]:
            return actual
        nuevo = replace(actual, configuracion={**actual.configuracion, "usarBusquedaLocal": usar_busqueda_local})
        foto = None if actual.prediccion is None else _fotografiar(nuevo, actual.prediccion)
        return _guardar_cambio(almacen, nuevo, fotografia=foto)


def parametros_de(escenario: Escenario) -> dict[str, Any]:
    """Los parámetros de la última predicción o, si no hay, los valores por defecto."""
    if escenario.prediccion is not None:
        return escenario.prediccion["parametros"]
    return editables(cargar_parametros({}))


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


def predecir(almacen: Almacen, id_escenario: str, version: int, parametros: Mapping[str, Any] | None) -> Escenario:
    """Genera la predicción y su fotografía, y las guarda juntas. Un error no cambia nada."""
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
            r = generar_prediccion(datos["mallas"], datos["alumnos"], datos["horarios"], p)
        except ValueError as e:
            raise ErrorEscenario(422, "prediccion_imposible", str(e)) from e
        prediccion = {**r, "parametros": p, "texto": _texto(r["texto"], time.perf_counter() - inicio)}
        return _guardar_cambio(almacen, actual, prediccion=prediccion, fotografia=_fotografiar(actual, prediccion))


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


def vista_escenario(escenario: Escenario) -> dict[str, Any]:
    catalogo, campos = escenario.catalogo, campos_interfaz(escenario)
    return {
        "escenarioId": escenario.id, "version": escenario.version, "creado": escenario.creado,
        "actualizado": escenario.actualizado, "configuracion": escenario.configuracion,
        "cargada": True, "informe": escenario.importacion["informe"], "resumen": escenario.importacion["resumen"],
        "catalogo": {**{k: catalogo[k] for k in _CATALOGO}, "entradas": campos["entradas"]},
        **{k: campos[k] for k in ("salas", "asignaturas", "profesores", "bloquesProtegidos")},
        "avisos": avisos(escenario), "fotografia": vista_fotografia(escenario),
    }
