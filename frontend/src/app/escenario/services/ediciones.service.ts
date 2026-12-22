import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { API_URL } from '../../shared/api-url';
import { Entrada, Escenario, Respuesta } from '../interfaces/escenario';
import { esEscenario, responder } from '../utils/responder';

/** El escenario que se cambia. Si su versión ya no es la guardada, la API responde 409 (A11). */
type Base = Pick<Escenario, 'escenarioId' | 'version'>;

/** Una clase de la grilla: `columna`, desde 0. */
type Clase = Pick<Entrada, 'paralelo' | 'bloque' | 'columna'>;

/** La clave protegida que un administrador autoriza al mover. Quién y cuándo lo pone el servidor. */
export interface Excepcion {
  motivo: string;
}

/** Solo los tres campos: la API responde 422 a un campo de más (specs/escenario-edicion). */
const deClase = ({ paralelo, bloque, columna }: Clase) => ({ paralelo, bloque, columna });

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
    excepcion?: Excepcion,
  ): Observable<Respuesta<Escenario>> {
    const cambio = {
      tipo: 'mover',
      paralelo,
      bloqueDesde: bloque,
      columna,
      destino,
      salaDestino,
      ...(excepcion && { excepcion: excepcion.motivo ? { motivo: excepcion.motivo } : {} }),
    };
    return this.enviar(base, 'cambios', { cambio });
  }

  /**
   * Agrega una clase al paralelo en un bloque y reparte de nuevo a todos; a un paralelo sin clases
   * le regenera la fotografía (R-ASG-04): dos pendientes y un solo paso de deshacer. `paralelo`, el
   * id de los candidatos; `salaDestino`, desde 1. Puede tardar segundos.
   */
  agregar(
    base: Base,
    paralelo: string,
    actividad: string,
    destino: number,
    salaDestino: number,
  ): Observable<Respuesta<Escenario>> {
    const cambio = { tipo: 'agregar', paralelo, actividad, destino, salaDestino };
    return this.enviar(base, 'cambios', { cambio });
  }

  /** El profesor queda disponible en ese bloque (R-PRO-04). */
  disponibilidad(base: Base, sigla: string, bloque: number): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', { cambio: { tipo: 'disponibilidad', sigla, bloque } });
  }

  /** Cambia la clase de sala en su mismo bloque (R-EDI-01). `columna`, desde 0; `salaDestino`, desde 1. */
  cambiarSala(base: Base, clase: Clase, salaDestino: number): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', {
      cambio: { tipo: 'sala', ...deClase(clase), salaDestino },
    });
  }

  /** Cambia el tipo de la clase, y el de su réplica (R-EDI-02). */
  cambiarActividad(base: Base, clase: Clase, actividad: string): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', {
      cambio: { tipo: 'actividad', ...deClase(clase), actividad },
    });
  }

  /** Pide la sala A3 para la clase o, si ya la pedía, la quita (R-EDI-04). */
  alternarA3(base: Base, clase: Clase): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', { cambio: { tipo: 'a3', ...deClase(clase) } });
  }

  /** Elimina la clase, y su réplica, y reparte de nuevo a todos (R-EDI-03). Puede tardar segundos. */
  eliminar(base: Base, clase: Clase): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', { cambio: { tipo: 'eliminar', ...deClase(clase) } });
  }

  /** Invierte cátedra ↔ taller en los profesores del paralelo (R-EDI-05). */
  invertirProfesores(base: Base, paralelo: string): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', { cambio: { tipo: 'profesores', paralelo } });
  }

  /**
   * Corrige quién dicta una actividad del paralelo (V-10). `profesores`, cada nombre por separado;
   * vacío deja la actividad sin profesor. Si uno queda con dos clases a la vez, 422 `ocupado` (V-07).
   */
  corregirProfesor(
    base: Base,
    paralelo: string,
    actividad: string,
    profesores: string[],
  ): Observable<Respuesta<Escenario>> {
    return this.enviar(base, 'cambios', {
      cambio: { tipo: 'profesor', paralelo, actividad, profesores },
    });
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
