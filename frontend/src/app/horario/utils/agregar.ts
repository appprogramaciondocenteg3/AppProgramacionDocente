import {
  Candidato,
  CandidatosAgregar,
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

/** Los 35 bloques de la semana. */
const BLOQUES = Array.from({ length: 35 }, (_, i) => i);

/** Lo que se sabe de los destinos de la clase que se agrega. */
export interface ConocidoAgregar {
  /** `null` mientras no llega. */
  estimacion: EstimacionAgregar | null;
  salas: ReadonlyMap<number, SalaLibre[]>;
  /** Las del tipo que se agrega, por bloque. */
  simulaciones: ReadonlyMap<number, SimulacionAgregar>;
  /** Los bloques que la API rechazó (sin sala libre, fuera de la grilla). */
  rechazados: ReadonlyMap<number, Falla>;
}

/**
 * Los bloques donde se puede pedir la estimación o la sala: los que no ocupa el paralelo. Con
 * estimación, los que ella trae (la API deja fuera los que la grilla no tiene); sin ella, todos.
 */
export function bloquesPosibles(
  paralelo: string,
  entradas: Entrada[],
  estimacion: EstimacionAgregar | null,
): number[] {
  if (estimacion?.bloques) return estimacion.bloques.map((b) => b.bloque);
  const suyos = new Set(entradas.filter((e) => e.paralelo === paralelo).map((e) => e.bloque));
  return BLOQUES.filter((b) => !suyos.has(b));
}

/**
 * Los bloques de la semana como destinos de la clase que se agrega. La estimación ya viene dividida
 * por R y es cuántos inscritos **pasan** a tener choque: va en `estimado`, sin `quedarian`. Con
 * `bloques: null` la API no estima y cada bloque lo dice (`sinEstimar`). Los que el paralelo ya
 * ocupa van bloqueados.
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
  const posibles = bloquesPosibles(paralelo, entradas, c.estimacion).map(
    (bloque): Destino<SimulacionAgregar> => {
      const salas = c.salas.get(bloque);
      const motivo =
        c.rechazados.get(bloque)?.mensaje ?? (salas?.length === 0 ? 'No hay salas libres' : '');
      return {
        bloque,
        nombre: nombreBloque(bloque),
        tipo: motivo ? 'bloqueado' : 'libre',
        motivo,
        estimado: estimados.get(bloque) ?? 0,
        sinEstimar: c.estimacion!.bloques === null,
        quedarian: null,
        verificado: c.simulaciones.get(bloque) ?? null,
        libres: salas?.length ?? null,
        sinCupo: !!salas?.length && salas.every((x) => x.cabe === false),
        avisos: [],
      };
    },
  );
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
