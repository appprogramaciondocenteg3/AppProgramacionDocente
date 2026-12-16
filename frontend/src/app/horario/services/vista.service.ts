import { Injectable, signal } from '@angular/core';

/**
 * Cómo se ve la semana: cuánto muestra cada clase y qué hay a su alrededor. Lo provee la página del
 * horario, así que dura lo que la visita. Desde 1280 px; con menos ancho solo cuenta `detallada`.
 */
@Injectable()
export class VistaService {
  /** Detallada: también el nombre de la asignatura y el profesor. Si no, Compacta. */
  readonly detallada = signal(false);
  /** La lista para elegir qué se ve, a la izquierda. */
  readonly lista = signal(true);
  /** El panel derecho. */
  readonly panel = signal(true);
  /** Solo la semana y sus cifras: sin la cabecera ni los paneles. */
  readonly ampliada = signal(false);

  /** Para quien abre algo en el panel derecho: que no quede oculto. */
  mostrarPanel(): void {
    this.panel.set(true);
    this.ampliada.set(false);
  }
}
