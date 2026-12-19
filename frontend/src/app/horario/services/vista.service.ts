import { DestroyRef, Injectable, inject, signal } from '@angular/core';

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
  /** Cada bloque dice cuántas salas Génesis tiene libres. */
  readonly genesis = signal(false);
  /** Cada bloque dice cuántos alumnos de las asignaturas marcadas ya tienen clase ahí. */
  readonly conClase = signal(false);

  /** Hay ancho para los paneles a los lados. Si no, el derecho es una hoja que sube desde abajo. */
  readonly ancha = signal(false);

  constructor() {
    const ancho = globalThis.matchMedia?.('(min-width: 1280px)');
    if (!ancho) return; // jsdom no lo tiene
    const leer = () => this.ancha.set(ancho.matches);
    leer();
    ancho.addEventListener('change', leer);
    inject(DestroyRef).onDestroy(() => ancho.removeEventListener('change', leer));
  }

  /** Para quien abre algo en el panel derecho: que no quede oculto. */
  mostrarPanel(): void {
    this.panel.set(true);
    this.ampliada.set(false);
  }
}
