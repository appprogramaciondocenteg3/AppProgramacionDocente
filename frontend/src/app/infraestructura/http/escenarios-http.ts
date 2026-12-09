import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { catchError, map, Observable, of, throwError } from 'rxjs';

import {
  ErrorApi,
  Evaluacion,
  PedidoMovimiento,
  ResultadoAplicacion,
  ResultadoImportacion,
  ResumenMovimiento,
  Vista,
} from '../../core/modelo/escenario';
import { EscenariosPuerto } from '../../core/puertos/escenarios.puerto';

const BASE = '/escenarios';

function aErrorApi(e: HttpErrorResponse): Observable<never> {
  const detalle =
    typeof e.error?.detalle === 'string'
      ? e.error.detalle
      : e.status === 0
        ? 'No hay conexión con el servidor. ¿Está corriendo el backend?'
        : `El servidor respondió con un error (${e.status}).`;
  return throwError(() => new ErrorApi(e.status, detalle));
}

/** Implementación del puerto con la API REST del backend (en desarrollo, a través del proxy). */
@Injectable()
export class EscenariosHttp extends EscenariosPuerto {
  private readonly http = inject(HttpClient);

  importar(archivos: File[], replicas: number): Observable<ResultadoImportacion> {
    const datos = new FormData();
    for (const a of archivos) datos.append('archivos', a, a.name);
    datos.append('replicas', String(replicas));
    return this.http.post<ResultadoImportacion>(`${BASE}/importar`, datos).pipe(
      // 422 con informe: la importación se rechazó y el informe dice por qué.
      catchError((e: HttpErrorResponse) =>
        e.status === 422 && Array.isArray(e.error?.informe) ? of(e.error as ResultadoImportacion) : aErrorApi(e),
      ),
    );
  }

  ver(id: string): Observable<Vista> {
    return this.http.get<Vista>(`${BASE}/${encodeURIComponent(id)}`).pipe(catchError(aErrorApi));
  }

  sugerencias(id: string, paralelo: string, bloqueDesde: number): Observable<ResumenMovimiento[]> {
    return this.http
      .post<{ sugerencias: ResumenMovimiento[] }>(`${BASE}/${encodeURIComponent(id)}/sugerencias`, {
        paralelo,
        bloqueDesde,
        limite: 35,
      })
      .pipe(
        map((r) => r.sugerencias),
        catchError(aErrorApi),
      );
  }

  evaluar(id: string, paralelo: string, bloqueDesde: number, bloqueHasta: number): Observable<Evaluacion> {
    return this.http
      .post<Evaluacion>(`${BASE}/${encodeURIComponent(id)}/evaluar`, { paralelo, bloqueDesde, bloqueHasta })
      .pipe(catchError(aErrorApi));
  }

  aplicar(id: string, pedido: PedidoMovimiento): Observable<ResultadoAplicacion> {
    return this.http
      .post<ResultadoAplicacion>(`${BASE}/${encodeURIComponent(id)}/movimientos`, pedido)
      .pipe(catchError(aErrorApi));
  }

  urlExportar(id: string, formato: 'csv' | 'xlsx'): string {
    return `${BASE}/${encodeURIComponent(id)}/exportar?formato=${formato}`;
  }
}
