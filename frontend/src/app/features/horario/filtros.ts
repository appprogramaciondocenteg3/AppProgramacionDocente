import { Component, computed, inject } from '@angular/core';

import { tono } from '../../core/modelo/formato';
import { HorarioStore } from './horario.store';

interface Grupo {
  semestre: number | null;
  asignaturas: { clave: string; nombre: string; color: string }[];
}

/** Lista lateral: asignaturas por semestre, para filtrar la semana (R-UI-02). */
@Component({
  selector: 'app-filtros',
  template: `
    <nav class="filtros" aria-label="Asignaturas">
      <h2>Asignaturas</h2>
      <button type="button" class="enlace" (click)="store.mostrarSemestre(null, true)">Todas</button>
      @for (g of grupos(); track g.semestre) {
        <fieldset>
          <legend>
            <button type="button" class="enlace" (click)="store.mostrarSemestre(g.semestre)">
              {{ g.semestre === null ? 'Otras' : 'Semestre ' + g.semestre }}
            </button>
          </legend>
          @for (a of g.asignaturas; track a.clave) {
            <label class="asignatura" [style.border-left-color]="a.color">
              <input type="checkbox" [checked]="store.asignaturasVisibles().has(a.clave)"
                     (change)="store.alternarAsignatura(a.clave)" />
              {{ a.clave }} <span class="tenue">{{ a.nombre }}</span>
            </label>
          }
        </fieldset>
      }
    </nav>
  `,
})
export class Filtros {
  protected readonly store = inject(HorarioStore);

  protected readonly grupos = computed<Grupo[]>(() => {
    const nombres = new Map((this.store.vista()?.asignaturas ?? []).map((a) => [a.clave, a.nombre]));
    const porSemestre = new Map<number | null, Grupo>();
    for (const [clave, semestre] of [...this.store.semestres().entries()].sort(([a], [b]) => (a < b ? -1 : 1))) {
      const g = porSemestre.get(semestre) ?? { semestre, asignaturas: [] };
      g.asignaturas.push({ clave, nombre: nombres.get(clave) ?? '', color: tono(clave) });
      porSemestre.set(semestre, g);
    }
    return [...porSemestre.values()].sort((a, b) => (a.semestre ?? 99) - (b.semestre ?? 99));
  });
}
