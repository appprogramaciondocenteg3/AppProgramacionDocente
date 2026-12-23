import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { AsyncSubject, Observable, finalize, map, throwError, timeout } from 'rxjs';
import { Respuesta } from '../../escenario/interfaces/escenario';
import { responder } from '../../escenario/utils/responder';
import { API_URL } from '../../shared/api-url';
import { Carga, Resultado, Vista } from '../interfaces/consulta';

/**
 * Más que lo que espera la dirección pública (100 s) y mucho más que el tope de la API (10 s). Si para
 * entonces no hay respuesta, no va a llegar: sin esto, «Correr» quedaba bloqueado hasta recargar.
 */
export const ESPERA_MAXIMA = 120_000;

/** Las rutas `/historico` de la API, solo para administradores. Nunca lanzan. */
@Injectable({ providedIn: 'root' })
export class ConsultasService {
  private readonly http = inject(HttpClient);
  private readonly url = `${inject(API_URL)}/historico`;

  private readonly enCurso = signal(false);
  /** Hay una consulta corriendo en el servidor, aunque la página que la mandó ya no esté. */
  readonly corriendo = this.enCurso.asReadonly();

  /**
   * Corre una consulta. Dejar de escucharla no corta el pedido: en el servidor seguiría corriendo, y
   * `corriendo` tiene que decirlo hasta que llegue la respuesta. Aquí no quedan ni el SQL ni las filas.
   */
  correr(sql: string): Observable<Respuesta<Resultado>> {
    const respuesta = new AsyncSubject<Respuesta<Resultado>>();
    this.enCurso.set(true);
    const pedido = this.http.post<unknown>(`${this.url}/consola`, { sql }).pipe(
      // Para la persona es lo mismo que quedarse sin conexión.
      timeout({ first: ESPERA_MAXIMA, with: () => throwError(() => new HttpErrorResponse({})) }),
    );
    responder(pedido, esResultado)
      .pipe(finalize(() => this.enCurso.set(false)))
      .subscribe(respuesta);
    return respuesta;
  }

  /** La carga vigente de cada periodo archivado, la más nueva primero. */
  periodos(): Observable<Respuesta<Carga[]>> {
    return responder(this.http.get<unknown>(`${this.url}/cargas`), sonCargas).pipe(
      map((r) => (r.ok ? { ok: true, valor: r.valor.cargas.filter((c) => c.vigente) } : r)),
    );
  }

  esquema(): Observable<Respuesta<Vista[]>> {
    return responder(this.http.get<unknown>(`${this.url}/esquema`), esEsquema).pipe(
      map((r) => (r.ok ? { ok: true, valor: r.valor.vistas } : r)),
    );
  }
}

function esResultado(cuerpo: unknown): cuerpo is Resultado {
  const r = cuerpo as Partial<Resultado> | null;
  return (
    Array.isArray(r?.columnas) &&
    Array.isArray(r.filas) &&
    r.filas.every(Array.isArray) &&
    typeof r.hayMas === 'boolean'
  );
}

function sonCargas(cuerpo: unknown): cuerpo is { cargas: Carga[] } {
  const cargas = (cuerpo as { cargas?: Partial<Carga>[] } | null)?.cargas;
  return (
    Array.isArray(cargas) &&
    cargas.every((c) => typeof c?.periodo === 'string' && typeof c.vigente === 'boolean')
  );
}

function esEsquema(cuerpo: unknown): cuerpo is { vistas: Vista[] } {
  const vistas = (cuerpo as { vistas?: Partial<Vista>[] } | null)?.vistas;
  return (
    Array.isArray(vistas) &&
    vistas.every((v) => typeof v?.nombre === 'string' && Array.isArray(v.columnas))
  );
}
