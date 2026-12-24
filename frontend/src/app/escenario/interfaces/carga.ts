/** Una carga archivada, como la entrega `GET /historico/cargas` (specs/historico-base). */
export interface Carga {
  carga: number;
  periodo: string;
  /** Solo una por periodo. Quitar la vigente deja al periodo sin ninguna. */
  vigente: boolean;
  archivada: string;
  /** El escenario puede haberse borrado después. */
  escenarioId: string;
  /** La versión del escenario que se archivó. */
  version: number;
  conPrediccion: boolean;
}
