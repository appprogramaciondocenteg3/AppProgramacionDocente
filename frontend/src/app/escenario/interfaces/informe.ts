/**
 * El informe de `POST /escenarios/importar` (specs/importacion/SPEC.md, «Salida» y «API»). Lo guarda
 * también el escenario; el resumen de la importación está en `importar/interfaces/importacion.ts`.
 */

export type Nivel = 'error' | 'salto_fila' | 'salto_clase' | 'advertencia';

export interface Aviso {
  nivel: Nivel;
  codigo: string;
  hoja: string;
  /** Vacía si el aviso es de toda la hoja o del archivo. */
  celda: string;
  mensaje: string;
  /** Lo que traía la celda: viene del archivo importado, se muestra siempre como texto. */
  texto: string;
}

export interface ConteoHoja {
  hoja: string;
  filasCargadas: number;
  filasSaltadas: number;
  /** Solo en HorariosYSalas. */
  clasesCargadas?: number;
  clasesSaltadas?: number;
}

export interface CambioAprobacion {
  clave: string;
  carrera: string;
  /** `''` si MALLAS no traía un número. */
  antes: number | '';
  nuevo: number;
  cursos: string[];
}

export interface Aprobacion {
  probAprob: { cambios: CambioAprobacion[]; sinDato: string[] };
  paralelos: { titulo: string; conDato: number; cambios: number; sinDato: string[] } | null;
}

export interface Informe {
  cargada: boolean;
  errores: Aviso[];
  avisos: Aviso[];
  hojas: ConteoHoja[];
  hojasNoLeidas: string[];
  aprobacion: Aprobacion | null;
}
