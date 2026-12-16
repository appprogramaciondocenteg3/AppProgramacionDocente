/** El resumen y el resultado de `POST /escenarios/importar` (specs/importacion/SPEC.md, «Salida» y «API»). */
import { Aviso, Informe } from '../../escenario/interfaces/informe';

export interface Resumen {
  bloques: number;
  salas: number;
  clases: number;
  paralelos: number;
  asignaturas: number;
  servicio: number;
  reservas: number;
  filasMallas: number;
  filasAlumnos: number;
}

/** Lo que la pantalla sabe después de subir un archivo. */
export type Resultado =
  | { tipo: 'cargada'; informe: Informe; resumen: Resumen; escenarioId: string }
  | { tipo: 'detenida'; informe: Informe }
  | { tipo: 'muy-grande'; errores: Pick<Aviso, 'hoja' | 'mensaje'>[] }
  | { tipo: 'falla'; mensaje: string };
