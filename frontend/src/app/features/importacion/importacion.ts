import { Component, inject, signal } from '@angular/core';

import { HorarioStore } from '../horario/horario.store';

/** Carga de los archivos del semestre (formato provisional [PROP], specs/importacion/SPEC.md). */
@Component({
  selector: 'app-importacion',
  template: `
    <section class="tarjeta importacion">
      <h2>Importar el semestre</h2>
      <p class="ayuda">
        Un CSV por tabla (bloques, salas, clases, prediccion y, si los tienes, asignaturas, paralelos, profesores y
        disponibilidad), un XLSX con una hoja por tabla, o el ZIP que exporta esta app.
      </p>
      <label>
        Archivos
        <input type="file" multiple accept=".csv,.xlsx,.zip" (change)="elegir($event)" data-prueba="archivos" />
      </label>
      <label>
        Réplicas (R)
        <input type="number" min="1" max="1000" [value]="replicas()" (input)="replicas.set(numero($event))" />
      </label>
      <button type="button" (click)="importar()" [disabled]="!archivos().length || store.ocupado()">
        {{ store.ocupado() ? 'Importando…' : 'Importar' }}
      </button>
      @if (archivos().length) {
        <p class="ayuda">{{ archivos().length }} archivo(s): {{ nombres() }}</p>
      }
    </section>
  `,
})
export class Importacion {
  protected readonly store = inject(HorarioStore);
  protected readonly archivos = signal<File[]>([]);
  protected readonly replicas = signal(20);

  protected elegir(evento: Event): void {
    this.archivos.set([...((evento.target as HTMLInputElement).files ?? [])]);
  }

  protected numero(evento: Event): number {
    return Math.max(1, Math.trunc(Number((evento.target as HTMLInputElement).value)) || 1);
  }

  protected nombres(): string {
    return this.archivos().map((a) => a.name).join(', ');
  }

  protected importar(): void {
    void this.store.importar(this.archivos(), this.replicas());
  }
}
