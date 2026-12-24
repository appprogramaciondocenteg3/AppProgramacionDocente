import { Falla } from '../../escenario/interfaces/escenario';

/** Un valor de una celda. `null` es un dato que falta, no un 0. */
export type Valor = string | number | null;

/** Lo que responde `POST /historico/consola` (specs/historico-consola). */
export interface Resultado {
  /** Pueden repetirse: cada fila se lee por posición. */
  columnas: string[];
  filas: Valor[][];
  /** La API cortó por un tope: faltan filas. */
  hayMas: boolean;
}

/** Lo que responde `POST /historico/ia` (specs/historico-ia). */
export interface ScriptIa {
  sql: string;
  /** `null`: el script corre. No dice que responda bien la pregunta. */
  aviso: Falla | null;
}

/** Una carga archivada, como la entrega `GET /historico/cargas` (specs/historico-base). */
export interface Carga {
  periodo: string;
  vigente: boolean;
  archivada: string;
  conPrediccion: boolean;
}

export interface ColumnaEsquema {
  nombre: string;
  queEs: string;
  /** `null` si no es una cifra. */
  unidad: string | null;
}

/** Una tabla que se puede consultar, según `GET /historico/esquema`. */
export interface Vista {
  nombre: string;
  queEs: string;
  columnas: ColumnaEsquema[];
}
