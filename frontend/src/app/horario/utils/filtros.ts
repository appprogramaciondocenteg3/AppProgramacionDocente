import {
  Asignatura,
  Catalogo,
  Entrada,
  Escenario,
  Profesor,
} from '../../escenario/interfaces/escenario';

/**
 * Qué se ve en la semana (R-UI-02). Solo elige y cuenta clases: los alumnos y los choques los
 * cuenta la API. Funciones puras: cada cambio devuelve otro objeto.
 */

export type Tipo = 'PROPIA' | 'PRESTACION' | 'OTRAS';

/** Lo marcado en la lista lateral. */
export interface Filtros {
  asignaturas: ReadonlySet<string>;
  semestres: ReadonlySet<string>;
  carreras: ReadonlySet<string>;
  tipos: ReadonlySet<Tipo>;
  /** Nombres comparables (`nombreComparable`). */
  profesores: ReadonlySet<string>;
  /** Columnas desde 0, como en `Entrada`, o la sala especial A3. */
  salas: ReadonlySet<number | 'A3'>;
}

export const SIN_FILTROS: Filtros = {
  asignaturas: new Set(),
  semestres: new Set(),
  carreras: new Set(),
  tipos: new Set(),
  profesores: new Set(),
  salas: new Set(),
};

export const SIN_CARRERA = 'sin carrera';
const ORDEN_CARRERAS = ['ICI', 'ICD', 'INF', 'ICI_', 'INF_'];

const menor = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);

/** El conjunto con `valor` si no estaba, o sin él si estaba. */
export function alternar<T>(conjunto: ReadonlySet<T>, valor: T): ReadonlySet<T> {
  const otro = new Set(conjunto);
  if (!otro.delete(valor)) otro.add(valor);
  return otro;
}

/** Asignatura de cada paralelo, según la API: el id no se interpreta. */
export function asignaturasPorParalelo(catalogo: Catalogo): Map<string, string> {
  const mapa = new Map<string, string>();
  for (const [asignatura, paralelos] of Object.entries(catalogo.cursoParalelos)) {
    for (const p of paralelos) mapa.set(p, asignatura);
  }
  return mapa;
}

function conClases({ asignaturas, catalogo }: Escenario): Asignatura[] {
  const tienen = new Set(Object.keys(catalogo.cursoParalelos));
  return asignaturas.filter((a) => tienen.has(a.asignatura));
}

/**
 * El orden de los semestres: los números, los que son texto (puede venir así en CursosYProfes) y al
 * final «sin semestre». La app antigua llega a lo mismo porque JS recorre antes las claves enteras.
 */
export function compararSemestres(a: string, b: string): number {
  const puesto = (s: string) => (!s.trim() ? 2 : Number.isNaN(Number(s)) ? 1 : 0);
  return puesto(a) - puesto(b) || (puesto(a) ? menor(a, b) : Number(a) - Number(b));
}

/** Los semestres con alguna clase, en orden. Origen: PF_App.html › semestresDisponibles */
export function semestresDisponibles(escenario: Escenario): string[] {
  const semestres = new Set(conClases(escenario).map((a) => a.semestre));
  semestres.delete('');
  return [...semestres].sort(compararSemestres);
}

/** Origen: PF_App.html › carrerasDe */
export const carrerasDe = (a: Asignatura) => (a.carreras.length ? a.carreras : [SIN_CARRERA]);

/** Las carreras con alguna clase. Origen: PF_App.html › carrerasDisponibles */
export function carrerasDisponibles(escenario: Escenario): string[] {
  const puesto = (c: string) => {
    if (c === SIN_CARRERA) return 100;
    const i = ORDEN_CARRERAS.indexOf(c);
    return i < 0 ? 99 : i;
  };
  return [...new Set(conClases(escenario).flatMap(carrerasDe))].sort(
    (x, y) => puesto(x) - puesto(y) || menor(x, y),
  );
}

/** Origen: PF_App.html › grupoTipo, esPrestacion y esDeOtrasEscuelas */
export function grupoTipo(a: Asignatura): Tipo {
  if (/PREST/.test(a.tipo)) return 'PRESTACION';
  return /OTRAS ESCUELAS/.test(a.tipo) ? 'OTRAS' : 'PROPIA';
}

/** Pasa las carreras y los tipos marcados; sin nada marcado, pasan todas. */
export function pasaCarreraYTipo(a: Asignatura, { carreras, tipos }: Filtros): boolean {
  return (
    (!carreras.size || carrerasDe(a).some((c) => carreras.has(c))) &&
    (!tipos.size || tipos.has(grupoTipo(a)))
  );
}

/**
 * Las asignaturas de los semestres, carreras y tipos marcados: se rehacen las marcas, también las
 * puestas a mano. Sin ningún filtro no queda ninguna. Origen: PF_App.html › aplicarFiltros
 */
export function aplicarFiltros(asignaturas: Asignatura[], filtros: Filtros): Filtros {
  const { semestres, carreras, tipos } = filtros;
  const hay = semestres.size || carreras.size || tipos.size;
  const marcadas = asignaturas.filter(
    (a) => hay && (!semestres.size || semestres.has(a.semestre)) && pasaCarreraYTipo(a, filtros),
  );
  return { ...filtros, asignaturas: new Set(marcadas.map((a) => a.asignatura)) };
}

/** Todas las asignaturas, sin filtros. Los profesores y las salas marcados no cambian. */
export function marcarTodas(asignaturas: Asignatura[], filtros: Filtros): Filtros {
  return {
    ...SIN_FILTROS,
    asignaturas: new Set(asignaturas.map((a) => a.asignatura)),
    profesores: filtros.profesores,
    salas: filtros.salas,
  };
}

/** Ninguna asignatura ni filtro. Origen: PF_App.html › limpiarAsignaturas */
export function marcarNinguna(filtros: Filtros): Filtros {
  return marcarTodas([], filtros);
}

/**
 * Al abrir, el primer semestre con clases (R-UI-02). Si la planilla no trae semestres se marcan
 * todas: la semana vacía haría creer que no hay clases.
 */
export function filtrosIniciales(escenario: Escenario): Filtros {
  const [primero] = semestresDisponibles(escenario);
  return primero === undefined
    ? marcarTodas(escenario.asignaturas, SIN_FILTROS)
    : aplicarFiltros(escenario.asignaturas, { ...SIN_FILTROS, semestres: new Set([primero]) });
}

/**
 * Un nombre sin tildes ni mayúsculas, con la Ñ: el mismo profesor puede venir escrito distinto.
 * Origen: PF_Todo.gs › pfNombreComparable_
 */
export function nombreComparable(nombre: string): string {
  return nombre
    .trim()
    .toUpperCase()
    .replace(/\s+/g, ' ')
    .split('Ñ')
    .map((parte) => parte.normalize('NFD').replace(/[̀-ͯ]/g, ''))
    .join('Ñ');
}

export interface ProfesorConClases {
  clave: string;
  nombre: string;
  /** Vacía si no está en la tabla sigla/profesor. */
  sigla: string;
  /** Vacío si no se sabe (`profesores[].tipo` de la API). */
  tipo: Profesor['tipo'];
  /** Bloques donde no puede, de la API. Vacío sin sigla o sin datos de disponibilidad (R-PRO-04). */
  noPuede: number[];
  clases: number;
}

/**
 * Quienes dictan alguna clase, por nombre. Una clase en dos salas cuenta una vez; las ayudantías no
 * cuentan (la API no les pone profesor). El tipo de quien no tiene sigla sale de
 * `profesoresSinSigla` (13h), cruzado por nombre comparable como `profesores[]`.
 * Origen: PF_App.html › profesores y tipoProfesor
 */
export function profesoresConClases({
  catalogo,
  profesores,
  profesoresSinSigla = [],
}: Escenario): ProfesorConClases[] {
  const tabla = new Map(profesores.map((p) => [nombreComparable(p.nombre), p]));
  const sinSigla = new Map(profesoresSinSigla.map((p) => [nombreComparable(p.nombre), p.tipo]));
  const suyas = new Map<string, { nombre: string; clases: Set<string> }>();
  for (const e of catalogo.entradas) {
    if (e.replica) continue;
    for (const n of e.profesores) {
      const clave = nombreComparable(n);
      const p = suyas.get(clave) ?? { nombre: n.toUpperCase(), clases: new Set() };
      p.clases.add(`${e.paralelo}|${e.bloque}`);
      suyas.set(clave, p);
    }
  }
  return [...suyas]
    .map(([clave, p]) => ({
      clave,
      nombre: tabla.get(clave)?.nombre ?? p.nombre,
      sigla: tabla.get(clave)?.sigla ?? '',
      tipo: tabla.get(clave)?.tipo ?? sinSigla.get(clave) ?? '',
      noPuede: tabla.get(clave)?.noPuede ?? [],
      clases: p.clases.size,
    }))
    .sort((a, b) => menor(a.nombre, b.nombre));
}

/**
 * Agrega a lo marcado los profesores de ese tipo: no desmarca a nadie.
 * Origen: PF_App.html › marcarTipoProfesores
 */
export function marcarTipo(
  filtros: Filtros,
  profesores: ProfesorConClases[],
  tipo: 'PLANTA' | 'AGREGADO',
): Filtros {
  const marcados = new Set(filtros.profesores);
  for (const p of profesores) if (p.tipo === tipo) marcados.add(p.clave);
  return { ...filtros, profesores: marcados };
}

/**
 * Los de la lista que contienen lo buscado, sin tildes ni mayúsculas, y los marcados aunque no:
 * desmarcar uno no debe hacerlo desaparecer de golpe.
 */
export function buscarProfesores(
  profesores: ProfesorConClases[],
  buscado: string,
  marcados: ReadonlySet<string>,
): ProfesorConClases[] {
  const texto = nombreComparable(buscado);
  return profesores.filter(
    (p) =>
      !texto || marcados.has(p.clave) || `${p.clave} ${nombreComparable(p.sigla)}`.includes(texto),
  );
}

/**
 * Cuántos de los marcados no pueden en un bloque: `todos` si ninguno puede (rayado fuerte),
 * `algunos` si solo algunos (suave), y quiénes. Un profesor sin datos de disponibilidad puede
 * siempre. Origen: PF_App.html › pintarGrilla (`no-puede`, `no-pueden-algunos`)
 */
export function noPuedenEn(
  bloque: number,
  marcados: ProfesorConClases[],
): { rayado: 'todos' | 'algunos' | null; quienes: string[] } {
  const quienes = marcados.filter((p) => p.noPuede.includes(bloque));
  return {
    rayado: !quienes.length ? null : quienes.length === marcados.length ? 'todos' : 'algunos',
    quienes: quienes.map((p) => p.sigla || p.nombre),
  };
}

/**
 * En el modo Combinación (R-UI-01): solo los paralelos de la combinación, las clases de los
 * profesores marcados y las del paralelo elegido. Las asignaturas y salas marcadas no cuentan.
 * Origen: PF_App.html › clasesVisibles (`vista.combinacion`)
 */
export function clasesDeCombinacion(
  catalogo: Catalogo,
  { profesores }: Filtros,
  paralelos: ReadonlySet<string>,
  elegido?: string,
): Entrada[] {
  return catalogo.entradas.filter(
    (e) =>
      !e.replica &&
      (e.paralelo === elegido ||
        paralelos.has(e.paralelo) ||
        e.profesores.some((n) => profesores.has(nombreComparable(n)))),
  );
}

/**
 * Las clases que se ven: las de una asignatura, un profesor o una sala marcados, y las del paralelo
 * elegido. Sin las réplicas, que se anotan junto a su sala real.
 * Origen: PF_App.html › clasesVisibles
 */
export function clasesVisibles(catalogo: Catalogo, filtros: Filtros, elegido?: string): Entrada[] {
  const asignatura = asignaturasPorParalelo(catalogo);
  const { asignaturas, profesores, salas } = filtros;
  return catalogo.entradas.filter(
    (e) =>
      !e.replica &&
      (e.paralelo === elegido ||
        asignaturas.has(asignatura.get(e.paralelo) ?? '') ||
        salas.has(e.columna) ||
        (e.pideA3 && salas.has('A3')) ||
        e.profesores.some((n) => profesores.has(nombreComparable(n)))),
  );
}
