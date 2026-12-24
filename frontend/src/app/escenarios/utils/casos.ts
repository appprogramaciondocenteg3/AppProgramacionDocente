import { Carga } from '../../escenario/interfaces/carga';
import { EscenarioResumen, ListaDeEscenarios } from '../interfaces/escenarios';

/** Para `| date`: con la hora, porque la fecha es lo que distingue a dos escenarios. */
export const FECHA = "d 'de' MMMM 'de' y 'a las' H:mm";

/** Cómo se nombra un escenario en la pantalla: el comienzo de su id. */
export const codigo = (id: string): string => id.slice(0, 6);

/**
 * Qué pasó con el escenario de una carga, para saber si se puede archivar de nuevo:
 * - `igual`: sigue en la lista, en la versión que se archivó.
 * - `cambio`: sigue, pero cambió después.
 * - `falta`: ya no está en la lista.
 * - `no-se-sabe`: la lista no se pudo leer, o tiene ilegibles y podría ser uno de ellos.
 */
export type EstadoEscenario = 'igual' | 'cambio' | 'falta' | 'no-se-sabe';

export function estadoEscenario(
  { escenarioId, version }: Pick<Carga, 'escenarioId' | 'version'>,
  lista: ListaDeEscenarios | null,
): EstadoEscenario {
  const escenario = lista?.escenarios.find((e) => e.escenarioId === escenarioId);
  if (escenario) return escenario.version === version ? 'igual' : 'cambio';
  return !lista || lista.ilegibles ? 'no-se-sabe' : 'falta';
}

/** Lo archivado de un escenario, por periodo y sin repetir. */
export interface Conservado {
  vigentes: string[];
  /** Periodos en los que solo tiene cargas reemplazadas. */
  reemplazadas: string[];
}

/** `null`: no se pudo leer el histórico. */
export function conservado({ archivado }: EscenarioResumen): Conservado | null {
  if (!archivado) return null;
  const vigentes = [...new Set(archivado.filter((c) => c.vigente).map((c) => c.periodo))];
  const reemplazadas = [...new Set(archivado.map((c) => c.periodo))].filter(
    (p) => !vigentes.includes(p),
  );
  return { vigentes, reemplazadas };
}

/** Las cargas de un periodo, la más nueva primero, como llegan de la API. */
export interface PeriodoArchivado {
  periodo: string;
  vigente: Carga | null;
  cargas: Carga[];
}

export function porPeriodo(cargas: Carga[]): PeriodoArchivado[] {
  const periodos = new Map<string, Carga[]>();
  for (const c of cargas) periodos.set(c.periodo, [...(periodos.get(c.periodo) ?? []), c]);
  return [...periodos].map(([periodo, suyas]) => ({
    periodo,
    vigente: suyas.find((c) => c.vigente) ?? null,
    cargas: suyas,
  }));
}

/** La forma del periodo, para no confirmar uno que no existe. El que decide es el servidor. */
export const esPeriodo = (texto: string): boolean => /^[0-9]{4}-[12]$/.test(texto);
