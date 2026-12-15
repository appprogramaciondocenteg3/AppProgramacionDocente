import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of } from 'rxjs';
import { API_URL } from '../api-url';
import { Escenario, Prediccion, Respuesta } from './escenario';
import { RESPUESTA_INESPERADA, leerFalla } from './falla';

/** Lee un escenario guardado y genera su predicción. Nunca lanza: los errores son un resultado. */
@Injectable({ providedIn: 'root' })
export class EscenarioService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = inject(API_URL);

  leer(id: string): Observable<Respuesta<Escenario>> {
    return responder(this.http.get<unknown>(this.url(id)), esEscenario);
  }

  /** Con los parámetros guardados o, la primera vez, los que trae la API por defecto. */
  predecir(id: string, version: number): Observable<Respuesta<Prediccion>> {
    return responder(
      this.http.post<unknown>(`${this.url(id)}/prediccion`, { version }),
      esPrediccion,
    );
  }

  private url(id: string): string {
    return `${this.apiUrl}/escenarios/${encodeURIComponent(id)}`;
  }
}

function responder<T>(
  pedido: Observable<unknown>,
  esValido: (cuerpo: unknown) => cuerpo is T,
): Observable<Respuesta<T>> {
  return pedido.pipe(
    map((cuerpo): Respuesta<T> =>
      esValido(cuerpo)
        ? { ok: true, valor: cuerpo }
        : { ok: false, falla: { codigo: '', mensaje: RESPUESTA_INESPERADA } },
    ),
    catchError((e: HttpErrorResponse) => of<Respuesta<T>>({ ok: false, falla: leerFalla(e) })),
  );
}

function esEscenario(cuerpo: unknown): cuerpo is Escenario {
  const e = cuerpo as Partial<Escenario> | null;
  return (
    typeof e?.version === 'number' &&
    [
      e.catalogo?.entradas,
      e.catalogo?.excluidas,
      e.salas,
      e.avisos,
      e.informe?.errores,
      e.informe?.avisos,
    ].every(Array.isArray) &&
    !!e.catalogo?.cursoParalelos &&
    (e.fotografia === null || !!e.fotografia?.resumen)
  );
}

function esPrediccion(cuerpo: unknown): cuerpo is Prediccion {
  const p = cuerpo as Partial<Prediccion> | null;
  return typeof p?.version === 'number' && Array.isArray(p.avisos) && !!p.fotografia?.resumen;
}
