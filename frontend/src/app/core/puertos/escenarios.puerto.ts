import { Observable } from 'rxjs';

import {
  Evaluacion,
  PedidoMovimiento,
  ResultadoAplicacion,
  ResultadoImportacion,
  ResumenMovimiento,
  Vista,
} from '../modelo/escenario';

/**
 * Puerto hacia el backend: lo que la interfaz necesita de un escenario. Es una clase abstracta para
 * usarla como token de inyección; `infraestructura/http` la implementa y las pruebas usan una falsa.
 * Los errores llegan como `ErrorApi`, con un mensaje para mostrar.
 */
export abstract class EscenariosPuerto {
  /** Si algo bloquea, `escenarioId` es null y el informe dice por qué (no es un error). */
  abstract importar(archivos: File[], replicas: number): Observable<ResultadoImportacion>;
  abstract ver(id: string): Observable<Vista>;
  /** Todos los destinos posibles, ordenados (R-MOV-05), reubicando a los que empeoran. */
  abstract sugerencias(id: string, paralelo: string, bloqueDesde: number): Observable<ResumenMovimiento[]>;
  abstract evaluar(id: string, paralelo: string, bloqueDesde: number, bloqueHasta: number): Observable<Evaluacion>;
  abstract aplicar(id: string, pedido: PedidoMovimiento): Observable<ResultadoAplicacion>;
  abstract urlExportar(id: string, formato: 'csv' | 'xlsx'): string;
}
