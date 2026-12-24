import { Carga } from '../../escenario/interfaces/carga';

/** Un escenario de la lista (`GET /escenarios`, specs/escenarios-lista). */
export interface EscenarioResumen {
  escenarioId: string;
  version: number;
  /** Cuándo se importó. */
  creado: string;
  actualizado: string;
  conPrediccion: boolean;
  /** Sus cargas, también las reemplazadas. `null`: no se pudo leer el histórico; no es «sin archivar». */
  archivado: Pick<Carga, 'carga' | 'periodo' | 'vigente' | 'version'>[] | null;
}

export interface ListaDeEscenarios {
  /** Del importado más reciente al más antiguo. */
  escenarios: EscenarioResumen[];
  /** Cuántos archivos no se pudieron leer: no están en la lista. */
  ilegibles: number;
}

/** Lo que responde archivar. `reemplaza`, la carga que era la vigente de ese periodo. */
export interface Archivado {
  carga: number;
  periodo: string;
  reemplaza: number | null;
  conPrediccion: boolean;
}

/** Lo que responde quitar una carga. */
export interface Quitada {
  periodo: string;
  eraVigente: boolean;
}

/** Quién hizo qué (`GET /acciones`, V-15). Solo para administradores. */
export interface Accion {
  fecha: string;
  persona: string;
  accion: string;
  escenarioId: string | null;
  periodo: string | null;
}

/** Lo que se está por hacer. Hay a lo más un panel abierto en toda la pantalla. */
export type Panel =
  { accion: 'archivar' | 'borrar'; escenario: string } | { accion: 'quitar'; carga: number };
