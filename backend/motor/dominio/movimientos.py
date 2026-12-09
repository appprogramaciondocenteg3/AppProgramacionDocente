"""Evaluación incremental de mover una clase de bloque (R-MOV-01 a R-MOV-05).

Mover un paralelo solo cambia las cifras de sus inscritos: los demás conservan sus bloques, así que
su aporte a ventanas y choques no cambia (R-MOV-02).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cmp_to_key

from motor.dominio.azar import mulberry32
from motor.dominio.catalogo import Catalogo
from motor.dominio.config import Config
from motor.dominio.fotografia import Ocupacion, asignar_alumno, cambiar_ocupacion, ocupacion_desde_fotografia
from motor.dominio.metricas import Estado, MetricasAlumno, metricas_alumno
from motor.dominio.normalizacion import asignatura_de_paralelo, es_externo
from motor.dominio.recursos import Recursos, conflictos
from motor.dominio.semana import BLOQUES_POR_DIA, TOTAL_BLOQUES, TOTAL_DIAS, etiqueta_bloque
from motor.dominio.ventanas import ceros, penalizar_ventana, umbral_ventana, ventana_dia


@dataclass(frozen=True)
class Contexto:
    """Lo que no cambia entre movimientos de una misma fotografía. Origen: PF_Todo.gs › pfContexto_"""

    catalogo: Catalogo
    alumnos: list[list[str]]  # la fotografía de trabajo
    indice: dict[str, list[int]]  # paralelo → alumnos que lo tomaron
    ocupacion: Ocupacion
    recursos: Recursos | None
    config: Config
    protegidos: frozenset[int]  # bloques con clave protegida (R-MOV-04)

    @property
    def bloques_por_paralelo(self) -> dict[str, list[int]]:
        return self.catalogo.bloques_por_paralelo


@dataclass(frozen=True)
class Reubicacion:
    alumno: int
    paralelos: list[str]


@dataclass
class ResumenMovimiento:
    paralelo: str
    desde: str
    hacia: str
    id_desde: int
    id_hasta: int
    alumnos_en_paralelo: int
    alumnos_que_cambian: int
    delta_choques: int
    delta_ventana_cruda: int
    delta_alumnos_con_choque: int
    delta_alumnos_con_choque_sin_reubicar: int
    delta_choques_sin_reubicar: int
    delta_ventana_cruda_sin_reubicar: int
    reubicados: int
    salen_del_paralelo: int
    choques_nuevos: int
    peor_empeoramiento_ventana: int
    conflictos: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ResultadoMovimiento:
    estado: Estado
    bloques_por_paralelo: dict[str, list[int]]
    reubicaciones: list[Reubicacion]
    resumen: ResumenMovimiento


@dataclass
class _Inscrito:
    conteos: list[int]
    dias: list[int]
    antes: MetricasAlumno


@dataclass(frozen=True)
class Preparacion:
    """Lo que no cambia entre destinos para un (paralelo, bloque de origen)."""

    paralelo: str
    desde: int
    umbral: float
    inscritos: list[_Inscrito]
    quitar: bool
    bloques_actuales: list[int]


def indice_inverso(alumnos: Sequence[Sequence[str]]) -> dict[str, list[int]]:
    """Origen: PF_Todo.gs › pfIndiceInverso_"""
    indice: dict[str, list[int]] = {}
    for i, paralelos in enumerate(alumnos):
        for p in paralelos:
            indice.setdefault(p, []).append(i)
    return indice


def construir_contexto(catalogo: Catalogo, alumnos: list[list[str]], config: Config, recursos: Recursos | None,
                       protegidos: frozenset[int] = frozenset()) -> Contexto:
    """Origen: PF_Todo.gs › pfContexto_"""
    return Contexto(catalogo, alumnos, indice_inverso(alumnos), ocupacion_desde_fotografia(alumnos), recursos,
                    config, protegidos)


def clonar_estado(estado: Estado) -> Estado:
    """Origen: PF_Todo.gs › pfClonarEstado_"""
    return replace(estado, hist_ventana_cruda=dict(estado.hist_ventana_cruda), hist_choques=dict(estado.hist_choques))


def _mover_en_histograma(hist: dict[int, int], desde: int, hacia: int) -> None:
    """Origen: PF_Todo.gs › pfMoverEnHistograma_"""
    hist[desde] = hist.get(desde, 0) - 1
    if hist[desde] <= 0:
        del hist[desde]
    hist[hacia] = hist.get(hacia, 0) + 1


def bloques_con_movimiento(bloques_por_paralelo: Mapping[str, list[int]], paralelo: str, desde: int,
                           hasta: int) -> dict[str, list[int]]:
    """Copia del mapa de bloques con un paralelo cambiado de sitio. Origen: pfBloquesConMovimiento_"""
    resultado, ya_esta = [], False
    for b in bloques_por_paralelo.get(paralelo, []):
        if b == desde:
            continue
        ya_esta = ya_esta or b == hasta
        resultado.append(b)
    if not ya_esta:
        resultado.append(hasta)
    return {**bloques_por_paralelo, paralelo: sorted(resultado)}


def preparar_movimiento(ctx: Contexto, paralelo: str, desde: int) -> Preparacion:
    """Conteos por bloque, ventanas por día y cifras actuales de cada inscrito. Origen: pfPrepararMovimiento_"""
    bpp = ctx.bloques_por_paralelo
    umbral = umbral_ventana(ctx.config.ventana_ideal)
    inscritos = []
    for idx in ctx.indice.get(paralelo, []):
        conteos = ceros()
        for p in ctx.alumnos[idx]:
            for b in bpp.get(p, []):
                if 0 <= b < TOTAL_BLOQUES:
                    conteos[b] += 1
        choques = sum(k - 1 for k in conteos if k > 1)
        dias = [ventana_dia(conteos, d * BLOQUES_POR_DIA) for d in range(TOTAL_DIAS)]
        cruda = sum(dias)
        inscritos.append(_Inscrito(conteos, dias, MetricasAlumno(penalizar_ventana(cruda, umbral), cruda, choques)))
    actuales = bpp.get(paralelo, [])
    return Preparacion(paralelo, desde, umbral, inscritos, desde in actuales, actuales)


def metricas_tras_mover(al: _Inscrito, prep: Preparacion, hasta: int) -> MetricasAlumno:
    """Cifras de un inscrito si su paralelo pasa de ``desde`` a ``hasta``. Origen: pfMetricasTrasMover_"""
    desde, c = prep.desde, al.conteos
    agregar = (hasta == desde or hasta not in prep.bloques_actuales) and 0 <= hasta < TOTAL_BLOQUES
    quitar = prep.quitar and 0 <= desde < TOTAL_BLOQUES
    choques = al.antes.choques
    if quitar:
        if c[desde] > 1:
            choques -= 1
        c[desde] -= 1
    if agregar:
        if c[hasta] >= 1:
            choques += 1
        c[hasta] += 1
    cruda = al.antes.ventana_cruda
    d_desde = desde // BLOQUES_POR_DIA if quitar else -1
    d_hasta = hasta // BLOQUES_POR_DIA if agregar else -1
    if d_desde >= 0:
        cruda += ventana_dia(c, d_desde * BLOQUES_POR_DIA) - al.dias[d_desde]
    if d_hasta >= 0 and d_hasta != d_desde:
        cruda += ventana_dia(c, d_hasta * BLOQUES_POR_DIA) - al.dias[d_hasta]
    if agregar:
        c[hasta] -= 1
    if quitar:
        c[desde] += 1
    return MetricasAlumno(penalizar_ventana(cruda, prep.umbral), cruda, choques)


def _con_choque(m: MetricasAlumno) -> int:
    return 1 if m.choques > 0 else 0


def aplicar_movimiento(estado: Estado, ctx: Contexto, paralelo: str, desde: int, hasta: int, reubicar: bool,
                       prep: Preparacion | None = None) -> ResultadoMovimiento:
    """Estado tras mover, tocando solo a los inscritos; con ``reubicar``, el que empeora vuelve a elegir
    y se queda con lo nuevo solo si le conviene (R-MOV-03).

    Origen: PF_Todo.gs › pfAplicarMovimiento_
    """
    cfg = ctx.config
    bloques_nuevos = bloques_con_movimiento(ctx.bloques_por_paralelo, paralelo, desde, hasta)
    nuevo = clonar_estado(estado)
    afectados = ctx.indice.get(paralelo, [])
    if prep is None or prep.paralelo != paralelo or prep.desde != desde:
        prep = preparar_movimiento(ctx, paralelo, desde)
    cambiaron = nuevos_choques = peor_ventana = 0
    d_choques_fijo = d_ventana_fijo = d_alumnos_choque = d_alumnos_choque_fijo = salen = 0
    reubicaciones: list[Reubicacion] = []
    ocupacion: Ocupacion = dict(ctx.ocupacion) if reubicar else {}
    rnd = mulberry32(cfg.semilla)
    memo: dict[str, tuple[list[str], MetricasAlumno]] = {}

    for i, idx in enumerate(afectados):
        paralelos = ctx.alumnos[idx]
        antes = prep.inscritos[i].antes
        despues = metricas_tras_mover(prep.inscritos[i], prep, hasta)
        d_choques_fijo += despues.choques - antes.choques
        d_ventana_fijo += despues.ventana_cruda - antes.ventana_cruda
        d_alumnos_choque_fijo += _con_choque(despues) - _con_choque(antes)

        final = despues
        if reubicar and (despues.choques > antes.choques or despues.ventana > antes.ventana):
            cursos = [asignatura_de_paralelo(p) for p in paralelos]
            cambiar_ocupacion(ocupacion, paralelos, -1)
            firma = ",".join(sorted(cursos))
            if firma in memo:
                otra, m = memo[firma]
                cambiar_ocupacion(ocupacion, otra, 1)
            else:
                otra = asignar_alumno(cursos, ctx.catalogo.asignatura_paralelos, bloques_nuevos, ocupacion, cfg, rnd)
                m = metricas_alumno(otra, bloques_nuevos, cfg.ventana_ideal)
                memo[firma] = (otra, m)
            if m.choques < despues.choques or (m.choques == despues.choques and m.ventana < despues.ventana):
                final = m
                reubicaciones.append(Reubicacion(idx, otra))
                if paralelo not in otra:
                    salen += 1
            else:
                cambiar_ocupacion(ocupacion, otra, -1)
                cambiar_ocupacion(ocupacion, paralelos, 1)

        d_alumnos_choque += _con_choque(final) - _con_choque(antes)
        if (antes.ventana, antes.ventana_cruda, antes.choques) == (final.ventana, final.ventana_cruda, final.choques):
            continue
        _mover_en_histograma(nuevo.hist_ventana_cruda, antes.ventana_cruda, final.ventana_cruda)
        _mover_en_histograma(nuevo.hist_choques, antes.choques, final.choques)
        nuevo.tot_ventana += final.ventana - antes.ventana
        nuevo.tot_ventana_cruda += final.ventana_cruda - antes.ventana_cruda
        nuevo.tot_choques += final.choques - antes.choques
        if final.choques > antes.choques:
            nuevos_choques += final.choques - antes.choques
        peor_ventana = max(peor_ventana, final.ventana_cruda - antes.ventana_cruda)
        cambiaron += 1

    resumen = ResumenMovimiento(
        paralelo=paralelo, desde=etiqueta_bloque(desde), hacia=etiqueta_bloque(hasta), id_desde=desde, id_hasta=hasta,
        alumnos_en_paralelo=len(afectados), alumnos_que_cambian=cambiaron,
        delta_choques=nuevo.tot_choques - estado.tot_choques,
        delta_ventana_cruda=nuevo.tot_ventana_cruda - estado.tot_ventana_cruda,
        delta_alumnos_con_choque=d_alumnos_choque,
        delta_alumnos_con_choque_sin_reubicar=d_alumnos_choque_fijo,
        delta_choques_sin_reubicar=d_choques_fijo, delta_ventana_cruda_sin_reubicar=d_ventana_fijo,
        reubicados=len(reubicaciones), salen_del_paralelo=salen, choques_nuevos=nuevos_choques,
        peor_empeoramiento_ventana=peor_ventana,
    )
    return ResultadoMovimiento(nuevo, bloques_nuevos, reubicaciones, resumen)


def comparar_sugerencias(a: ResumenMovimiento, b: ResumenMovimiento) -> int:
    """Posibles antes que con conflicto; luego Δ alumnos con choque, Δ ventana cruda y Δ choques (R-MOV-05).

    Origen: PF_Todo.gs › pfCompararSugerencias_
    """
    ka, kb = (1 if a.conflictos else 0), (1 if b.conflictos else 0)
    if ka != kb:
        return ka - kb
    if a.delta_alumnos_con_choque != b.delta_alumnos_con_choque:
        return a.delta_alumnos_con_choque - b.delta_alumnos_con_choque
    if a.delta_ventana_cruda != b.delta_ventana_cruda:
        return a.delta_ventana_cruda - b.delta_ventana_cruda
    return a.delta_choques - b.delta_choques


def sugerencia_mejora(s: ResumenMovimiento) -> bool:
    """Menos alumnos con choque, o los mismos con menos choques. Origen: pfSugerenciaMejora_"""
    return s.delta_alumnos_con_choque < 0 or (s.delta_alumnos_con_choque == 0 and s.delta_choques < 0)


def evaluar_destino(estado: Estado, ctx: Contexto, paralelo: str, desde: int, hasta: int, reubicar: bool,
                    profesor_supuesto: str = "", prep: Preparacion | None = None) -> ResumenMovimiento:
    """Deltas de mover a ``hasta`` y sus avisos: conflictos de profesor y clave protegida (R-MOV-04).

    Origen: PF_Todo.gs › pfSugerencias_ (el cuerpo del recorrido de destinos)
    """
    r = aplicar_movimiento(estado, ctx, paralelo, desde, hasta, reubicar, prep).resumen
    r.conflictos = conflictos(ctx.recursos, paralelo, desde, hasta, profesor_supuesto) if ctx.recursos else []
    if hasta in ctx.protegidos:
        r.conflictos.append(f"{etiqueta_bloque(hasta)} es clave protegida de la Escuela")
    return r


def sugerencias(estado: Estado, ctx: Contexto, paralelo: str, desde: int, limite: int = 10, reubicar: bool = False,
                profesor_supuesto: str = "") -> list[ResumenMovimiento]:
    """Evalúa los 35 destinos (menos el origen y los bloques donde ya tiene clase) y los ordena (R-MOV-01).

    Los conflictos de profesor y de clave protegida son avisos que mandan la sugerencia al final.

    Origen: PF_Todo.gs › pfSugerencias_
    """
    prep = preparar_movimiento(ctx, paralelo, desde)
    actuales = ctx.bloques_por_paralelo.get(paralelo, [])
    lista = []
    for destino in range(TOTAL_BLOQUES):
        if destino == desde or destino in actuales:
            continue
        lista.append(evaluar_destino(estado, ctx, paralelo, desde, destino, reubicar, profesor_supuesto, prep))
    lista.sort(key=cmp_to_key(comparar_sugerencias))
    return lista[:limite or 10]


def mejor_destino(estado: Estado, ctx: Contexto, paralelo: str, reubicar: bool = False) -> ResumenMovimiento | None:
    """El mejor destino sin conflicto que mejora, probando cada bloque del paralelo como origen.

    Origen: PF_Todo.gs › pfMejorDestino_
    """
    if es_externo(paralelo):
        return None
    mejor: ResumenMovimiento | None = None
    for b in ctx.bloques_por_paralelo.get(paralelo, []):
        s = sugerencias(estado, ctx, paralelo, b, 1, reubicar)
        if not s or s[0].conflictos or not sugerencia_mejora(s[0]):
            continue
        if mejor is None or comparar_sugerencias(s[0], mejor) < 0:
            mejor = s[0]
    return mejor
