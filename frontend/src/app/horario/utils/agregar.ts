import {
  Candidato,
  CandidatosAgregar,
  Conflicto,
  Entrada,
  EstimacionAgregar,
  Falla,
  SalaLibre,
  SimulacionAgregar,
} from '../../escenario/interfaces/escenario';
import { nombreActividad, nombreBloque } from '../../shared/utils/bloques';
import { Destino } from './destinos';

/** Los tipos de clase que acepta el cambio `agregar`, en el orden de la app antigua. */
export const ACTIVIDADES = ['CATEDRA', 'AYUDANTIA', 'TALLER', 'LABORATORIO'];

/** Lo que se sabe de los destinos de la clase que se agrega. */
export interface ConocidoAgregar {
  /** `null` mientras no llega. Trae también las salas libres y el profesor (13h). */
  estimacion: EstimacionAgregar | null;
  /** El tipo de clase que se agrega: de él depende el profesor. */
  actividad: string;
  /** Las del tipo que se agrega, por bloque. */
  simulaciones: ReadonlyMap<number, SimulacionAgregar>;
  /** Los bloques que la API rechazó al simular (sin sala libre). */
  rechazados: ReadonlyMap<number, Falla>;
}

/** Las salas libres de cada bloque de la estimación. */
export function salasPorBloque(
  estimacion: EstimacionAgregar | null,
): ReadonlyMap<number, SalaLibre[]> {
  return new Map((estimacion?.salasLibres ?? []).map((x) => [x.bloque, x.salas]));
}

/** Los impedimentos del profesor de ese tipo de clase, por bloque. */
export function impedimentosPorBloque(
  estimacion: EstimacionAgregar | null,
  actividad: string,
): ReadonlyMap<number, Conflicto[]> {
  const suyos = estimacion?.profesorDeLaClase?.[actividad]?.conflictos ?? [];
  return new Map(suyos.map((x) => [x.bloque, x.conflictos]));
}

/**
 * El profesor de la clase que se agrega y en cuántos bloques de la semana no puede o ya hace clases,
 * para la línea del panel. Solo cuenta filas de la respuesta; los bloques que el paralelo ya ocupa
 * no se cuentan, porque ahí no se puede agregar (la app antigua los contaba, :2649).
 *
 * Origen: PF_App.html › pintarDetalleAsig (línea «Profesor de la cátedra»)
 */
export function profesorDeLaClase(
  estimacion: EstimacionAgregar | null,
  actividad: string,
): { profesores: string[]; noPuede: number; ocupado: number } | null {
  const p = estimacion?.profesorDeLaClase?.[actividad];
  if (!p) return null;
  const libres = new Set(estimacion!.salasLibres.map((x) => x.bloque));
  const enLibres = p.conflictos.filter((x) => libres.has(x.bloque));
  const con = (codigo: string) =>
    enLibres.filter((x) => x.conflictos.some((c) => c.codigo === codigo)).length;
  return { profesores: p.profesores, noPuede: con('no_disponible'), ocupado: con('ocupado') };
}

/**
 * Los bloques de la semana como destinos de la clase que se agrega: los de la grilla donde el
 * paralelo no tiene clase (los de `salasLibres`) y, bloqueados, los que ya ocupa. La estimación ya
 * viene dividida por R y es cuántos inscritos **pasan** a tener choque: va en `estimado`, sin
 * `quedarian`. Con `bloques: null` la API no estima y cada bloque lo dice (`sinEstimar`). Los
 * impedimentos del profesor van en `avisos`: no bloquean (specs/interfaz-ajustes, PROP 1).
 *
 * Origen: PF_App.html › pintarGrilla (modo asignar) y bloquesPosiblesAsig
 */
export function armarDestinosAgregar(
  paralelo: string,
  entradas: Entrada[],
  c: ConocidoAgregar,
): Destino<SimulacionAgregar>[] {
  if (!c.estimacion) return [];
  const estimados = new Map((c.estimacion.bloques ?? []).map((b) => [b.bloque, b.alumnos]));
  const impedimentos = impedimentosPorBloque(c.estimacion, c.actividad);
  const posibles = c.estimacion.salasLibres.map(({ bloque, salas }): Destino<SimulacionAgregar> => {
    const motivo =
      c.rechazados.get(bloque)?.mensaje ?? (salas.length === 0 ? 'No hay salas libres' : '');
    return {
      bloque,
      nombre: nombreBloque(bloque),
      tipo: motivo ? 'bloqueado' : 'libre',
      motivo,
      estimado: estimados.get(bloque) ?? 0,
      sinEstimar: c.estimacion!.bloques === null,
      quedarian: null,
      verificado: c.simulaciones.get(bloque) ?? null,
      libres: salas.length,
      sinCupo: !!salas.length && salas.every((x) => x.cabe === false),
      avisos: impedimentos.get(bloque) ?? [],
    };
  });
  const suyos = [...new Set(entradas.filter((e) => e.paralelo === paralelo).map((e) => e.bloque))];
  const ocupados = suyos.map((bloque): Destino<SimulacionAgregar> => ({
    bloque,
    nombre: nombreBloque(bloque),
    tipo: 'bloqueado',
    motivo: `${paralelo} ya tiene clase aquí`,
    estimado: 0,
    sinEstimar: false,
    quedarian: null,
    verificado: null,
    libres: null,
    sinCupo: false,
    avisos: [],
  }));
  return [...posibles, ...ocupados];
}

/**
 * Los candidatos en el orden del panel: sin clases, a los que les faltan horas y, aparte, los de
 * prestación. Cada uno con lo que le falta por tipo, para escribirlo con `| cifra` (las horas
 * pueden traer decimales).
 *
 * Origen: PF_App.html › pintarLateral (sin horario y «Les faltan horas») y textoFaltantes
 */
export function listaCandidatos(c: CandidatosAgregar) {
  const linea = (x: Candidato, sinClases: boolean) => ({
    candidato: x,
    sinClases,
    faltan: Object.entries(x.faltan)
      .filter(([, horas]) => horas > 0)
      .map(([tipo, horas]) => ({ tipo: nombreActividad(tipo).toLowerCase(), horas })),
  });
  return {
    propios: [
      ...c.sinHorario.map((x) => linea(x, true)),
      ...c.faltanHoras.map((x) => linea(x, false)),
    ],
    prestacion: c.prestacionSinHorario.map((x) => linea(x, true)),
  };
}

export type LineaCandidato = ReturnType<typeof listaCandidatos>['propios'][number];

/** El primer tipo que le falta o, si no le falta ninguno, cátedra. Origen: PF_App.html › iniciarAsignacion */
export function primeraActividad({ faltan }: Candidato): string {
  return Object.keys(faltan).find((t) => faltan[t] > 0 && ACTIVIDADES.includes(t)) ?? 'CATEDRA';
}

/**
 * La matrícula (Est.) del paralelo: la de su primera clase en la grilla que la trae. Uno sin clases
 * no la tiene.
 */
export function matriculaDe(paralelo: string, entradas: Entrada[]): number | null {
  return entradas.find((e) => e.paralelo === paralelo && !e.replica && e.est != null)?.est ?? null;
}
