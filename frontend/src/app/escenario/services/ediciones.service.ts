import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../../shared/api-url';
import { Entrada, Escenario, Respuesta } from '../interfaces/escenario';
import { esEscenario, responder } from '../utils/responder';

/** El escenario que se cambia. Si su versión ya no es la guardada, la API responde 409 (A11). */
type Base = Pick<Escenario, 'escenarioId' | 'version'>;

/**
 * Lo que cambia un escenario. Cada cambio queda guardado al aplicarlo, y la respuesta es el escenario
 * entero con su versión nueva. Nunca lanza, como `EscenarioService`.
 */
@Injectable({ providedIn: 'root' })
export class EdicionesService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = inject(API_URL);

  /** Mueve la clase y reparte de nuevo a todos. `salaDestino`, desde 1. Puede tardar segundos. */
  mover(
    base: Base,
    { paralelo, bloque, columna }: Entrada,
    destino: number,
    salaDestino: number,
  ): Observable<Respuesta<Escenario>> {
    const cambio = { tipo: 'mover', paralelo, bloqueDesde: bloque, columna, destino, salaDestino };
    return this.enviar(base, 'cambios', { cambio });
  }

  /** El profesor queda disponible en ese bloque (R-PRO-04). */
  disponibilidad(base: Base, sigla: string, bloque: number): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', { cambio: { tipo: 'disponibilidad', sigla, bloque } });
  }

  /** Cambia la clase de sala en su mismo bloque (R-EDI-01). `columna`, desde 0; `salaDestino`, desde 1. */
  cambiarSala(
    base: Base,
    clase: { paralelo: string; bloque: number; columna: number },
    salaDestino: number,
  ): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', { cambio: { tipo: 'sala', ...clase, salaDestino } });
  }

  /** Dos clases del bloque intercambian sus salas: solo las de una sugerencia de distribución. */
  intercambiar(
    base: Base,
    bloque: number,
    a: { paralelo: string; columna: number },
    b: { paralelo: string; columna: number },
  ): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', { cambio: { tipo: 'intercambio', bloque, a, b } });
  }

  /** Borra de la grilla los grupos fuera de la planilla y las reservas, por su `texto`, en un cambio. */
  eliminarVarios(
    base: Base,
    fuera: string[],
    reservas: string[],
  ): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', { cambio: { tipo: 'eliminarVarios', fuera, reservas } });
  }

  deshacer(base: Base): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'deshacer');
  }

  /** Reparte de nuevo a los alumnos de la predicción sobre el horario de ahora. */
  regenerar(base: Base): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'fotografia');
  }

  private enviar(
    { escenarioId, version }: Base,
    ruta: string,
    datos: object = {},
  ): Observable<Respuesta<Escenario>> {
    const url = `${this.apiUrl}/escenarios/${encodeURIComponent(escenarioId)}/${ruta}`;
    return responder(this.http.post<unknown>(url, { version, ...datos }), esEscenario);
  }
}
