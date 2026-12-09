"""Resumen de una fotografía en cifras por semestre (divididas por R), y los choques principales."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cmp_to_key

from motor.dominio.catalogo import Catalogo
from motor.dominio.metricas import Estado, desbalance_asignatura, desbalance_promedio
from motor.dominio.normalizacion import es_externo
from motor.dominio.semana import etiqueta_bloque


@dataclass(frozen=True)
class BloqueChoque:
    id_bloque: int
    bloque: str
    alumnos: float


@dataclass(frozen=True)
class ParChoque:
    """Dos paralelos que caen en el mismo bloque; ``alumnos`` es el mayor entre sus bloques."""

    a: str
    b: str
    alumnos: float
    servicio: bool
    bloques: list[BloqueChoque]


@dataclass(frozen=True)
class ParaleloInscritos:
    paralelo: str
    numero: str
    alumnos: float


@dataclass(frozen=True)
class AsignaturaDesbalanceada:
    curso: str
    desviacion: float
    promedio: float
    paralelos: list[ParaleloInscritos]


@dataclass(frozen=True)
class Resumen:
    busqueda_local: bool
    replicas: int
    alumnos: float
    alumnos_con_choque: float
    porcentaje_con_choque: float
    choques: float
    ventanas_por_alumno: float
    desbalance: float
    asignaturas_con_varios: int
    peores: list[AsignaturaDesbalanceada]
    choques_top: list[ParChoque]


def _cmp(x: float, y: float) -> int:
    return -1 if x < y else 1 if x > y else 0


def choques_principales(alumnos: Sequence[Sequence[str]], bloques_por_paralelo: Mapping[str, Sequence[int]],
                        limite: int = 10) -> list[ParChoque]:
    """Pares de paralelos que chocan, ordenados por cuántos alumnos los tienen a la vez (en alumnos simulados).

    Un mismo par que choca en varios bloques va en una sola fila. Se omiten los pares de dos cursos de
    servicio.

    Origen: PF_Todo.gs › pfChoquesPrincipales_
    """
    pares: dict[tuple[str, str, int], int] = {}
    for ps in alumnos:
        if len(ps) < 2:
            continue
        en_bloque: dict[int, list[str]] = {}
        for p in ps:
            for b in bloques_por_paralelo.get(p, ()):
                en_bloque.setdefault(b, []).append(p)
        for b in sorted(en_bloque):  # las claves enteras de un objeto de JS se recorren en orden ascendente
            lista = sorted(en_bloque[b])
            if len(lista) < 2:
                continue
            for x in range(len(lista)):
                for y in range(x + 1, len(lista)):
                    if lista[x] != lista[y]:
                        clave = (lista[x], lista[y], b)
                        pares[clave] = pares.get(clave, 0) + 1

    # Agrupados por par, en el orden en que aparecieron (orden de inserción de un objeto de JS).
    grupos: dict[tuple[str, str], list[tuple[int, int]]] = {}
    for (par_a, par_b, id_), n in pares.items():
        grupos.setdefault((par_a, par_b), []).append((id_, n))

    lista_pares = []
    for (par_a, par_b), bloques in grupos.items():
        if es_externo(par_a) and es_externo(par_b):
            continue
        orden = sorted(bloques, key=lambda t: t[0])
        lista_pares.append(ParChoque(par_a, par_b, max(n for _, n in bloques), False,
                                     [BloqueChoque(i, etiqueta_bloque(i), n) for i, n in orden]))

    def comparar(p: ParChoque, q: ParChoque) -> int:
        return (_cmp(q.alumnos, p.alumnos) or (len(q.bloques) - len(p.bloques))
                or (-1 if p.a < q.a else 1 if p.a > q.a else (-1 if p.b < q.b else 1)))

    return sorted(lista_pares, key=cmp_to_key(comparar))[:limite or 10]


def _numero(paralelo: str) -> str:
    """«ICI1241-01» → «1»: los dos últimos caracteres sin el cero inicial."""
    dos = paralelo[-2:]
    return dos[1:] if dos.startswith("0") else dos


def armar_resumen(catalogo: Catalogo, ocupacion: Mapping[str, int], estado: Estado, replicas: int,
                  busqueda_local: bool, limite: int = 8,
                  alumnos: Sequence[Sequence[str]] | None = None) -> Resumen:
    """Lo que muestra la tabla del resumen, más las asignaturas con mayor desbalance.

    Origen: PF_Todo.gs › pfArmarResumen_
    """
    r = replicas or 1
    con_choque = estado.con_carga - estado.hist_choques.get(0, 0)
    peores, varios = [], 0
    for a in catalogo.asignaturas:
        ps = sorted(catalogo.asignatura_paralelos.get(a, []))
        if len(ps) < 2:
            continue
        varios += 1
        d = desbalance_asignatura(ps, ocupacion, 0)
        peores.append(AsignaturaDesbalanceada(a, d.sigma / r, d.media / r, [
            ParaleloInscritos(p, _numero(p), ocupacion.get(p, 0) / r) for p in ps]))

    def comparar(x: AsignaturaDesbalanceada, y: AsignaturaDesbalanceada) -> int:
        return _cmp(y.desviacion, x.desviacion) or (-1 if x.curso < y.curso else 1)

    peores.sort(key=cmp_to_key(comparar))
    top = [] if alumnos is None else [
        ParChoque(p.a, p.b, p.alumnos / r, p.servicio,
                  [BloqueChoque(x.id_bloque, x.bloque, x.alumnos / r) for x in p.bloques])
        for p in choques_principales(alumnos, catalogo.bloques_por_paralelo, 10)]
    return Resumen(
        busqueda_local=bool(busqueda_local),
        replicas=r,
        alumnos=estado.con_carga / r,
        alumnos_con_choque=con_choque / r,
        porcentaje_con_choque=100 * con_choque / estado.con_carga if estado.con_carga else 0,
        choques=estado.tot_choques / r,
        ventanas_por_alumno=estado.tot_ventana_cruda / estado.con_carga if estado.con_carga else 0,
        desbalance=desbalance_promedio(catalogo, ocupacion) / r,
        asignaturas_con_varios=varios,
        peores=peores[:limite or 8],
        choques_top=top,
    )
