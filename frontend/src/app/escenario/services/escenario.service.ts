import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, catchError, map, of, tap } from 'rxjs';
import { API_URL } from '../../shared/api-url';
import {
  Choques,
  Entrada,
  Escenario,
  ParametrosEscritos,
  Prediccion,
  PrediccionGuardada,
  Respuesta,
  RespuestaAnalisis,
} from '../interfaces/escenario';
import { RESPUESTA_INESPERADA, leerFalla } from '../utils/falla';

/** Lee y consulta un escenario guardado. Nunca lanza: los errores son un resultado. */
@Injectable({ providedIn: 'root' })
export class EscenarioService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = inject(API_URL);

  /** El id del último escenario importado o abierto en esta pestaña: lo abren los enlaces de la cabecera. */
  readonly ultimo = signal<string | undefined>(undefined);

  leer(id: string): Observable<Respuesta<Escenario>> {
    return responder(this.http.get<unknown>(this.url(id)), esEscenario).pipe(
      tap((r) => r.ok && this.ultimo.set(id)),
    );
  }

  /** La última predicción y sus parámetros. */
  leerPrediccion(id: string): Observable<Respuesta<PrediccionGuardada>> {
    return responder(
      this.http.get<unknown>(`${this.url(id)}/prediccion`),
      esPrediccionGuardada,
    ).pipe(tap((r) => r.ok && this.ultimo.set(id)));
  }

  /** Con los parámetros guardados o, la primera vez, los que trae la API por defecto. */
  predecir(id: string, version: number): Observable<Respuesta<Prediccion>>;
  /** Con estos parámetros, que quedan guardados con la predicción. */
  predecir(
    id: string,
    version: number,
    parametros: ParametrosEscritos,
  ): Observable<Respuesta<PrediccionGuardada>>;
  predecir(
    id: string,
    version: number,
    parametros?: ParametrosEscritos,
  ): Observable<Respuesta<Prediccion | PrediccionGuardada>> {
    const url = `${this.url(id)}/prediccion`;
    return parametros
      ? responder(this.http.post<unknown>(url, { version, parametros }), esPrediccionGuardada)
      : responder(this.http.post<unknown>(url, { version }), esPrediccion);
  }

  /** Los choques por bloque entre esas clases. Sin predicción, solo los de malla. */
  choques(id: string, visibles: Entrada[]): Observable<Respuesta<Choques>> {
    const clases = visibles.map(({ fila, columna }) => ({ fila, columna }));
    return responder(this.http.post<unknown>(`${this.url(id)}/choques`, { clases }), sonChoques);
  }

  /** El análisis de una clase. Necesita la predicción. */
  analizar(id: string, clase: Entrada): Observable<Respuesta<RespuestaAnalisis>> {
    const { paralelo, bloque, fila, columna } = clase;
    return responder(
      this.http.post<unknown>(`${this.url(id)}/analisis`, { paralelo, bloque, fila, columna }),
      esAnalisis,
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
      e.asignaturas,
      e.profesores,
      e.bloquesProtegidos,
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

function esPrediccionGuardada(cuerpo: unknown): cuerpo is PrediccionGuardada {
  const c = cuerpo as Partial<PrediccionGuardada> | null;
  const p = c?.prediccion;
  return (
    typeof c?.version === 'number' &&
    !!c.parametros?.INGRESOS &&
    (p === null ||
      (typeof p?.texto === 'string' &&
        [p.etiquetas, p.resumen?.encabezado, p.resumen?.totales, p.resumen?.matriz].every(
          Array.isArray,
        )))
  );
}

function sonChoques(cuerpo: unknown): cuerpo is Choques {
  const c = cuerpo as Partial<Choques> | null;
  return (
    typeof c?.version === 'number' &&
    esCifraONull(c.replicas) &&
    Array.isArray(c.bloques) &&
    c.bloques.every((b) => esCifraONull(b?.alumnosConChoque) && Array.isArray(b.malla))
  );
}

function esCifraONull(valor: unknown): boolean {
  return valor === null || typeof valor === 'number';
}

function esAnalisis(cuerpo: unknown): cuerpo is RespuestaAnalisis {
  const c = cuerpo as Partial<RespuestaAnalisis> | null;
  const a = c?.analisis;
  return (
    typeof c?.version === 'number' &&
    typeof c.replicas === 'number' &&
    typeof a?.inscritos === 'number' &&
    [a.advertencias, a.bloquesParalelo, a.conflictos?.filas].every(Array.isArray) &&
    (a.reparto === null || Array.isArray(a.reparto?.filas))
  );
}
