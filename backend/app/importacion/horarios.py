"""HorariosYSalas: la grilla bloque × sala, validada con la regla mixta de V-03.

Error en el bloque horario (columnas Día o Bloque) → se salta la fila completa,
que queda también sin Día ni Bloque; error en una celda de la clase → se salta solo esa
clase (las 5 columnas de la sala). Los paralelos
se leen en modo ``"v09"`` con ``leer_paralelo`` (decisión del equipo, V-09). La grilla
limpia que se devuelve solo tiene ``str``, números, ``bool`` y ``None``, y una sola fila por
bloque: las de un bloque repetido se unen en la primera (ARQUITECTURA A14, Sesión 13c).
specs/importacion/SPEC.md.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.importacion.informe import Informe
from app.importacion.libro import (
    Matriz, celda, encabezado_normal, es_fecha, es_vacia, referencia, texto_de_celda, tipo_permitido,
)
from motor.catalogo import (
    ParaleloInvalido, columnas_de_sala, columnas_replica, es_externo, leer_paralelo, normalizar_dia, salas,
    es_reserva, texto, validar_columnas,
)
from motor.constantes import BLOQUES, BLOQUES_POR_DIA, DIAS, TOTAL_BLOQUES, etiqueta_bloque
from motor.diagnosticos import TIPOS_HORAS
from motor.formato import colapsar_espacios_js
from motor.recursos import buscar_columna, nombre_comparable, paralelos_con_taller, profesores_de_clase, separar_iniciales

HOJA = "HorariosYSalas"
ANCHO_SALA = 5


@dataclass
class ResultadoHorarios:
    grilla: Matriz
    clases: list[dict[str, Any]] = field(default_factory=list)
    servicio: list[str] = field(default_factory=list)
    reservas: int = 0
    bloques: list[int] = field(default_factory=list)
    salas: list[dict[str, Any]] = field(default_factory=list)


def _codigo_tipo(v: Any) -> str:
    return "fecha_en_celda" if es_fecha(v) else "tipo_invalido"


def _vaciar(fila: list[Any], c: int) -> None:
    """Las 5 celdas de la sala que empieza en ``c`` quedan vacías."""
    for k in range(c, min(c + ANCHO_SALA, len(fila))):
        fila[k] = ""


def revisar_encabezados(datos: Matriz, informe: Informe) -> bool:
    """Fila 2: «Bloque» en C y al menos una sala con «Curso» desde D. Si falta, error que bloquea."""
    fila2 = datos[1] if len(datos) > 1 else []
    ok = True
    if encabezado_normal(celda(fila2, 2)) != "BLOQUE":
        informe.error("encabezado_faltante", HOJA, "C2",
                      "Falta el encabezado «Bloque» en la celda C2 de HorariosYSalas.")
        ok = False
    if not columnas_de_sala([[], [v if tipo_permitido(v) else "" for v in fila2]]):
        informe.error("encabezado_faltante", HOJA, "D2",
                      "Falta el encabezado «Curso» en la celda D2 de HorariosYSalas: no hay salas que leer.")
        ok = False
    return ok


def _clave_sala(nombre: object) -> str:
    return colapsar_espacios_js(texto(nombre).upper())


def leer_horarios(datos: Matriz, informe: Informe, siglas_con_guion: Sequence[str],
                  salas_replica: Mapping[str, str], horas: Mapping[str, Any]) -> ResultadoHorarios:
    """Valida la grilla y la devuelve limpia, con las clases leídas en ``"v09"``.

    Supone que ``revisar_encabezados`` ya pasó.
    """
    conteo = informe.conteo(HOJA)
    conteo.clasesCargadas = 0
    conteo.clasesSaltadas = 0
    grilla: Matriz = [list(f) for f in datos]
    # Encabezados (filas 1 y 2): una celda de otro tipo queda vacía, con aviso.
    for i in range(min(2, len(grilla))):
        _limpiar_sueltas(grilla, datos, i, range(len(grilla[i])), informe)
    columnas = columnas_de_sala(grilla)
    en_sala = {c + k for c in columnas for k in range(ANCHO_SALA)}
    for mensaje in validar_columnas(grilla):
        informe.avisar("advertencia", "columnas_sala", HOJA, "", mensaje)

    resultado = ResultadoHorarios(grilla)
    ocupadas: dict[tuple[int, int], str] = {}
    vistos: dict[int, int] = {}
    repetidas: list[tuple[int, int]] = []  # (fila repetida, primera fila de ese bloque), desde 0
    for i in range(2, len(grilla)):
        fila = grilla[i]
        original = datos[i]
        # Fuera de las salas y de las columnas Día y Bloque: una fecha deja la celda vacía.
        _limpiar_sueltas(grilla, datos, i, (c for c in range(len(fila)) if c not in en_sala and c not in (0, 2)),
                         informe)
        dia_v, bloque_v = celda(original, 0), celda(original, 2)
        con_clases = any(not es_vacia(celda(original, c)) for c in en_sala)
        if es_vacia(dia_v) and es_vacia(bloque_v) and not con_clases:
            continue  # fila vacía: no es un dato
        problema = _problema_de_bloque(dia_v, bloque_v)
        if problema:
            codigo, c_mal = problema
            v = celda(original, c_mal)
            mensaje = ("La columna " + ("Día" if c_mal == 0 else "Bloque") + " tiene una fecha u otro tipo de dato"
                       if codigo != "bloque_invalido" else "Bloque desconocido o mal escrito")
            informe.avisar("salto_fila", codigo, HOJA, referencia(i, c_mal),
                           mensaje + ": se saltó la fila completa (todas las salas).", texto_de_celda(v))
            for c in columnas:
                _vaciar(fila, c)
            for c in (0, 2):  # sin Día ni Bloque, los recursos tampoco leen la disponibilidad de la fila (R4)
                if c < len(fila):
                    fila[c] = ""
            conteo.filasSaltadas += 1
            continue
        id_b = DIAS[normalizar_dia(dia_v)] * BLOQUES_POR_DIA + BLOQUES[texto(bloque_v)]
        if id_b in vistos:
            informe.avisar("advertencia", "bloque_repetido", HOJA, referencia(i, 2),
                           f"El bloque {etiqueta_bloque(id_b)} ya estaba en la fila {vistos[id_b]}: "
                           "se cargan las clases de las salas que esa fila no tenía.", texto_de_celda(bloque_v))
            repetidas.append((i, vistos[id_b] - 1))
        else:
            vistos[id_b] = i + 1
            resultado.bloques.append(id_b)
        conteo.filasCargadas += 1
        for c in columnas:
            _leer_clase(i, c, id_b, original, fila, siglas_con_guion, ocupadas, resultado, informe)

    faltan = [etiqueta_bloque(b) for b in range(TOTAL_BLOQUES) if b not in vistos]
    if faltan:
        informe.avisar("advertencia", "bloque_faltante", HOJA, "",
                       "Faltan las filas de estos bloques: " + ", ".join(faltan) + ".")
    resultado.salas = _revisar_salas(grilla, columnas, informe)
    _marcar_replicas(grilla, resultado, salas_replica, informe)
    _revisar_servicio(resultado, informe)
    _revisar_profesores(grilla, resultado, horas, informe)
    _unir_repetidas(resultado, columnas, repetidas)  # al final: los avisos citan las filas del archivo
    return resultado


def _unir_repetidas(resultado: ResultadoHorarios, columnas: list[int], repetidas: list[tuple[int, int]]) -> None:
    """Pasa a la primera fila de cada bloque las clases y la disponibilidad de las repetidas (A14).

    La fila repetida queda sin Día ni Bloque, como una fila saltada, y no se borra: así las demás
    conservan la fila del archivo, y su sigla y su profesor siguen en el diccionario. Las salas no
    chocan: ``_leer_clase`` ya vació las que estaban ocupadas.
    """
    grilla = resultado.grilla
    disponibilidad = [c for c in (buscar_columna(grilla[1], t) for t in ("Disponibilidad", "Disponibilidad Agregados"))
                      if c >= 0]
    for i, primera in repetidas:
        fila, destino = grilla[i], grilla[primera]
        destino += [""] * (len(fila) - len(destino))
        for c in columnas:
            if not es_vacia(celda(fila, c)):
                # Siempre las 5: el lector recorta las vacías del final, y con menos se correrían las demás salas.
                destino[c:c + ANCHO_SALA] = [celda(fila, c + k) for k in range(ANCHO_SALA)]
            _vaciar(fila, c)
        for c in disponibilidad:
            if c < len(fila):
                ya = separar_iniciales(destino[c])
                nuevas = [s for s in dict.fromkeys(separar_iniciales(fila[c])) if s not in ya]
                if nuevas:
                    destino[c] = ", ".join([texto(destino[c])] * bool(ya) + nuevas)
                fila[c] = ""
        fila[0] = fila[2] = ""
    destino_de = {i + 1: primera + 1 for i, primera in repetidas}
    for cl in resultado.clases:  # ``celda`` sigue siendo la del archivo
        cl["fila"] = destino_de.get(cl["fila"], cl["fila"])


def _limpiar_sueltas(grilla: Matriz, datos: Matriz, i: int, cols: Any, informe: Informe) -> None:
    for c in cols:
        v = datos[i][c] if c < len(datos[i]) else None
        if not tipo_permitido(v):
            grilla[i][c] = ""
            informe.avisar("advertencia", _codigo_tipo(v), HOJA, referencia(i, c),
                           "Celda con una fecha u otro tipo de dato fuera de las salas: se dejó vacía.",
                           texto_de_celda(v))


def _problema_de_bloque(dia_v: Any, bloque_v: Any) -> tuple[str, int] | None:
    """``(código, columna)`` si el bloque horario de la fila no sirve; ``None`` si sirve."""
    for c, v in ((0, dia_v), (2, bloque_v)):
        if not tipo_permitido(v) or isinstance(v, bool):
            return _codigo_tipo(v), c
    if normalizar_dia(dia_v) not in DIAS:
        return "bloque_invalido", 0
    if texto(bloque_v) not in BLOQUES:  # solo las claves de la tabla, no las del prototipo de JS
        return "bloque_invalido", 2
    return None


_TIPOS_CELDA = (  # (desplazamiento, nombre, tipos aceptados además de vacío)
    (0, "Curso", (str,)),
    (1, "Actividad", (str,)),
    (2, "Profesores", (str,)),
    (3, "Sala", (str, int, float)),
    (4, "Est.", (str, int, float)),
)


def _leer_clase(i: int, c: int, id_b: int, original: list[Any], fila: list[Any],
                siglas_con_guion: Sequence[str], ocupadas: dict[tuple[int, int], str],
                resultado: ResultadoHorarios, informe: Informe) -> None:
    conteo = informe.conteo(HOJA)
    vals = [celda(original, c + k) for k in range(ANCHO_SALA)]

    def saltar(codigo: str, k: int, mensaje: str) -> None:
        informe.avisar("salto_clase", codigo, HOJA, referencia(i, c + k), mensaje + " Se saltó esa clase.",
                       texto_de_celda(vals[k]))
        _vaciar(fila, c)
        conteo.clasesSaltadas = (conteo.clasesSaltadas or 0) + 1

    if es_vacia(vals[0]):
        for k in range(1, ANCHO_SALA):  # sin curso no hay clase; una fecha suelta se vacía con aviso
            if not tipo_permitido(vals[k]):
                fila[c + k] = ""
                informe.avisar("advertencia", _codigo_tipo(vals[k]), HOJA, referencia(i, c + k),
                               "Celda con una fecha u otro tipo de dato en una sala sin clase: se dejó vacía.",
                               texto_de_celda(vals[k]))
        return
    for k, nombre, tipos in _TIPOS_CELDA:
        v = vals[k]
        if not es_vacia(v) and (not isinstance(v, tipos) or isinstance(v, bool) or not tipo_permitido(v)):
            saltar(_codigo_tipo(v), k, f"La celda {nombre} tiene un dato de otro tipo (fecha, número o verdadero/falso).")
            return
    t = texto(vals[0])
    ref = referencia(i, c)
    reserva = es_reserva(t)
    if reserva and (id_b, c) not in ocupadas:
        ocupadas[(id_b, c)] = ref
        resultado.reservas += 1  # V-21: bloqueo de sala, no una clase (RC4)
        return
    if reserva:
        _sala_doble(i, c, id_b, vals[0], fila, ocupadas, informe)
        return
    try:
        lectura = leer_paralelo(t, siglas_con_guion)
    except ParaleloInvalido as e:
        saltar("paralelo_invalido", 0, f"Paralelo mal escrito: {e.motivo}.")
        return
    if lectura is None:  # B-04: de 6 caracteres o menos, o CLAVE PROTEGIDA: no es una clase, pero ocupa la sala
        if (id_b, c) in ocupadas:
            _sala_doble(i, c, id_b, vals[0], fila, ocupadas, informe)
        else:
            ocupadas[(id_b, c)] = ref
        return
    actividad = texto(vals[1]).upper()
    if actividad not in TIPOS_HORAS:
        saltar("actividad_desconocida", 1,
               "Actividad desconocida (se espera CATEDRA, AYUDANTIA, TALLER o LABORATORIO).")
        return
    if (id_b, c) in ocupadas:
        _sala_doble(i, c, id_b, vals[0], fila, ocupadas, informe)
        conteo.clasesSaltadas = (conteo.clasesSaltadas or 0) + 1
        return
    ocupadas[(id_b, c)] = ref
    conteo.clasesCargadas = (conteo.clasesCargadas or 0) + 1
    resultado.clases.append({
        "fila": i + 1, "columna": c + 1, "celda": ref, "bloque": id_b, "sala": "", "texto": t,
        "paralelo": lectura.id, "asignatura": lectura.asignatura, "numero": lectura.numero,
        "servicio": lectura.servicio, "actividad": actividad, "profesores": texto(vals[2]),
        "replica": False,
    })


def _sala_doble(i: int, c: int, id_b: int, valor: Any, fila: list[Any], ocupadas: Mapping[tuple[int, int], str],
                informe: Informe) -> None:
    """La sala ya está ocupada en el bloque por otra fila: vale la primera (A14)."""
    informe.avisar("salto_clase", "sala_doble", HOJA, referencia(i, c),
                   f"Esa sala ya está ocupada en {etiqueta_bloque(id_b)} (celda {ocupadas[(id_b, c)]}). "
                   "Se saltó lo que dice esta celda.", texto_de_celda(valor))
    _vaciar(fila, c)


def _revisar_salas(grilla: Matriz, columnas: list[int], informe: Informe) -> list[dict[str, Any]]:
    lista = salas(grilla, columnas)
    fila2 = grilla[1]
    for s in lista:
        pool = encabezado_normal(celda(fila2, s["columna"] + 3)) == "TIPO SALA"
        if s["capacidad"] is None and not pool:
            informe.avisar("advertencia", "sala_sin_capacidad", HOJA, referencia(0, s["columna"]),
                           f"La sala «{s['nombre']}» no tiene capacidad en la fila 1 (se toma como que siempre cabe).",
                           s["nombre"])
    return [{"columna": s["columna"] + 1, "nombre": s["nombre"], "capacidad": s["capacidad"],
             "pool": encabezado_normal(celda(fila2, s["columna"] + 3)) == "TIPO SALA"} for s in lista]


def _marcar_replicas(grilla: Matriz, resultado: ResultadoHorarios, salas_replica: Mapping[str, str],
                     informe: Informe) -> None:
    nombres = {_clave_sala(s["nombre"]) for s in resultado.salas}
    for replica, real in salas_replica.items():
        faltan = [n for n in (replica, real) if _clave_sala(n) not in nombres]
        if faltan:
            informe.avisar("advertencia", "replica_sin_sala", HOJA, "",
                           f"La sala réplica «{replica}» de «{real}» no se usa: no está en la grilla "
                           + " ni ".join(f"«{n}»" for n in faltan) + ".")
    por_columna = {s["columna"] - 1: s["nombre"] for s in resultado.salas}
    # Por bloque y no por fila: la clase y su réplica pueden venir en las dos filas de un bloque repetido.
    por_celda = {(cl["bloque"], cl["columna"] - 1): cl for cl in resultado.clases}
    pares = columnas_replica(grilla, {"salasReplica": dict(salas_replica)})["replica"]
    for cl in resultado.clases:
        cl["sala"] = por_columna.get(cl["columna"] - 1, "")
        real = pares.get(cl["columna"] - 1)
        if real is not None:
            otra = por_celda.get((cl["bloque"], real))
            cl["replica"] = otra is not None and otra["paralelo"] == cl["paralelo"]


def _revisar_servicio(resultado: ResultadoHorarios, informe: Informe) -> None:
    servicio = sorted({cl["paralelo"] for cl in resultado.clases if cl["servicio"]})
    avisados: set[str] = set()
    for cl in resultado.clases:
        p = cl["paralelo"]
        if p in servicio and not cl["servicio"] and p not in avisados:
            avisados.add(p)
            informe.avisar("advertencia", "servicio_mezclado", HOJA, cl["celda"],
                           f"El paralelo {p} está escrito con y sin la marca de servicio (-X): queda de servicio.",
                           cl["texto"])
    for cl in resultado.clases:
        cl["servicio"] = cl["paralelo"] in servicio
    resultado.servicio = servicio


def _revisar_profesores(grilla: Matriz, resultado: ResultadoHorarios, horas: Mapping[str, Any],
                        informe: Informe) -> None:
    """B-10 (profesor sin sigla), B-11 (paralelo sin profesor) y V-07 (choque que ya viene)."""
    fila2 = grilla[1]
    col_sigla, col_prof = buscar_columna(fila2, "sigla"), buscar_columna(fila2, "profesor")
    siglas: dict[str, str] | None = None
    if col_sigla >= 0 and col_prof >= 0:
        siglas = {}
        for fila in grilla[2:]:
            s, n = texto(celda(fila, col_sigla)).upper(), texto(celda(fila, col_prof)).upper()
            if s and n:
                siglas[nombre_comparable(n)] = s
    else:
        informe.avisar("advertencia", "sin_diccionario", HOJA, "",
                       "La grilla no tiene las columnas «sigla» y «profesor»: no se revisa si los profesores tienen sigla.")
    entradas = [{"paralelo": cl["paralelo"], "actividad": cl["actividad"], "replica": cl["replica"]}
                for cl in resultado.clases]
    con_taller = paralelos_con_taller(entradas, horas)
    sin_sigla: set[str] = set()
    con_profesor: set[str] = set()
    primera: dict[str, dict[str, Any]] = {}
    en_bloque: dict[tuple[int, str], list[dict[str, Any]]] = {}
    for cl in resultado.clases:
        primera.setdefault(cl["paralelo"], cl)
        if cl["replica"]:
            continue
        nombres = profesores_de_clase(cl["profesores"], cl["actividad"], con_taller.get(cl["paralelo"], False))
        if nombres:
            con_profesor.add(cl["paralelo"])
        for n in nombres:
            nc = nombre_comparable(n)
            ref = referencia(cl["fila"] - 1, cl["columna"] + 1)
            if siglas is not None and nc not in siglas and nc not in sin_sigla:
                sin_sigla.add(nc)
                informe.avisar("advertencia", "profesor_sin_sigla", HOJA, ref,
                               f"«{n}» no está en las columnas sigla/profesor: se toma como siempre disponible.", n)
            otros = en_bloque.setdefault((cl["bloque"], nc), [])
            if otros and all(o["paralelo"] != cl["paralelo"] for o in otros):
                informe.avisar("advertencia", "choque_profesor", HOJA, ref,
                               f"«{n}» tiene {otros[0]['paralelo']} ({otros[0]['celda']}) y {cl['paralelo']} "
                               f"en {etiqueta_bloque(cl['bloque'])}. No bloquea la carga.", n)
            otros.append(cl)
    servicio = set(resultado.servicio)
    for p, cl in primera.items():
        if p not in con_profesor and not es_externo(p, "v09", servicio):
            informe.avisar("advertencia", "paralelo_sin_profesor", HOJA, referencia(cl["fila"] - 1, cl["columna"] + 1),
                           f"El paralelo {p} no tiene profesor en ninguna de sus clases.", p)
