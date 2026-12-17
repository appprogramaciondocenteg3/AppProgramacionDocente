import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, catchError, map, of, tap } from 'rxjs';
import { API_URL } from '../../shared/api-url';
import {
  ChoqueMallaAlumnos,
  Choques,
  Combinaciones,
  Diagnosticos,
  Entrada,
  Escenario,
  ParametrosEscritos,
  Prediccion,
  PrediccionGuardada,
  Respuesta,
  RepartoAsignatura,
  RespuestaAnalisis,
  SalasLibres,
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

  /**
   * Los choques por bloque entre esas clases o, sin ellas, entre todas las del horario. Sin
   * predicción, solo los de malla.
   */
  choques(id: string, visibles?: Entrada[]): Observable<Respuesta<Choques>> {
    const clases = visibles?.map(({ fila, columna }) => ({ fila, columna }));
    const url = `${this.url(id)}/choques`;
    return responder(this.http.post<unknown>(url, clases ? { clases } : {}), sonChoques);
  }

  /**
   * Los diagnósticos de todo el horario. No necesitan la predicción. Con `carreras`, los choques
   * de malla son solo los de esas carreras.
   */
  diagnosticos(id: string, carreras: string[] = []): Observable<Respuesta<Diagnosticos>> {
    const pedido = this.http.get<unknown>(`${this.url(id)}/diagnosticos`, {
      params: { carreras },
    });
    return responder(pedido, sonDiagnosticos);
  }

  /** ¿Se pueden tomar juntas? Con muchas asignaturas y ninguna combinación libre, tarda segundos. */
  combinaciones(id: string, asignaturas: string[]): Observable<Respuesta<Combinaciones>> {
    const url = `${this.url(id)}/diagnosticos/combinaciones`;
    return responder(this.http.get<unknown>(url, { params: { asignaturas } }), sonCombinaciones);
  }

  /** Qué hace la simulación con quienes llevan los dos paralelos de un choque de malla. */
  mallaAlumnos(id: string, a: string, b: string): Observable<Respuesta<ChoqueMallaAlumnos>> {
    const url = `${this.url(id)}/diagnosticos/malla`;
    return responder(this.http.get<unknown>(url, { params: { a, b } }), esMallaAlumnos);
  }

  /** Cómo se reparten los alumnos de una asignatura entre sus paralelos. Necesita la predicción. */
  reparto(id: string, asignatura: string): Observable<Respuesta<RepartoAsignatura>> {
    const url = `${this.url(id)}/diagnosticos/reparto`;
    return responder(this.http.get<unknown>(url, { params: { asignatura } }), esReparto);
  }

  /** Las salas vacías de un bloque. */
  salasLibres(id: string, bloque: number): Observable<Respuesta<SalasLibres>> {
    const url = `${this.url(id)}/salas-libres`;
    return responder(this.http.get<unknown>(url, { params: { bloque } }), sonSalasLibres);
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
    (e.fotografia === null || Array.isArray(e.fotografia?.resumen?.choquesTop))
  );
}

function esPrediccion(cuerpo: unknown): cuerpo is Prediccion {
  const p = cuerpo as Partial<Prediccion> | null;
  return (
    typeof p?.version === 'number' &&
    Array.isArray(p.avisos) &&
    Array.isArray(p.fotografia?.resumen?.choquesTop)
  );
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

function sonDiagnosticos(cuerpo: unknown): cuerpo is Diagnosticos {
  const d = cuerpo as Partial<Diagnosticos> | null;
  const sobrecupo = d?.distribucion?.sobrecupo;
  const filtro = d?.filtro;
  return (
    typeof d?.version === 'number' &&
    esCifraONull(d.replicas) &&
    typeof sobrecupo?.clases === 'number' &&
    typeof sobrecupo.alumnos === 'number' &&
    [
      d.malla,
      d.profesores,
      d.a3,
      d.salasPropias?.sugerencias,
      d.distribucion?.sugerencias,
      d.fuera?.grupos,
      d.fuera?.reservas,
      d.horas,
      d.paralelosSinClases,
      d.avisosForma,
    ].every(Array.isArray) &&
    d.profesores!.every((p) => Array.isArray(p?.noDisp) && Array.isArray(p.dobles)) &&
    (filtro === null ||
      ([filtro?.fuera, filtro?.dudosos].every(Array.isArray) &&
        (filtro!.sinParalelo === null || Array.isArray(filtro!.sinParalelo))))
  );
}

function sonCombinaciones(cuerpo: unknown): cuerpo is Combinaciones {
  const c = cuerpo as Partial<Combinaciones> | null;
  const r = c?.combinaciones;
  return (
    typeof c?.version === 'number' &&
    typeof r?.total === 'number' &&
    typeof r.sinChoque === 'number' &&
    [r.asignaturas, r.sinParalelos, r.mejores].every(Array.isArray)
  );
}

function esMallaAlumnos(cuerpo: unknown): cuerpo is ChoqueMallaAlumnos {
  const m = cuerpo as Partial<ChoqueMallaAlumnos> | null;
  return (
    typeof m?.version === 'number' && typeof m.texto === 'string' && Array.isArray(m.resaltados)
  );
}

function esReparto(cuerpo: unknown): cuerpo is RepartoAsignatura {
  const r = cuerpo as Partial<RepartoAsignatura> | null;
  return (
    typeof r?.version === 'number' &&
    typeof r.replicas === 'number' &&
    (r.reparto === null || Array.isArray(r.reparto?.filas)) &&
    typeof r.diagnosticos === 'object' &&
    r.diagnosticos !== null
  );
}

function sonSalasLibres(cuerpo: unknown): cuerpo is SalasLibres {
  const s = cuerpo as Partial<SalasLibres> | null;
  return typeof s?.version === 'number' && Array.isArray(s.salas);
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
