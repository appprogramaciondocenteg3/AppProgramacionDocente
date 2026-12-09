import { Component, computed, inject } from '@angular/core';

import { Resumen } from '../../core/modelo/escenario';
import { FmtPipe, SignoPipe } from '../comun/formato.pipe';
import { HorarioStore } from './horario.store';

interface Cifra {
  nombre: string;
  valor: number;
  sufijo: string;
  diferencia: number | null; // contra la fotografía inicial (R-UI-03)
}

const CIFRAS: [keyof Resumen, string, string][] = [
  ['alumnosConChoque', 'Alumnos con choque', ''],
  ['porcentajeConChoque', 'Con choque', ' %'],
  ['choques', 'Choques', ''],
  ['ventanasPorAlumno', 'Ventanas por alumno', ''],
  ['desbalance', 'Desbalance', ''],
];

/** Barra superior: las cifras por semestre de R-MET-05 y su diferencia contra la fotografía inicial. */
@Component({
  selector: 'app-cifras',
  imports: [FmtPipe, SignoPipe],
  template: `
    <dl class="cifras">
      @for (c of cifras(); track c.nombre) {
        <div class="cifra">
          <dt>{{ c.nombre }}</dt>
          <dd>
            {{ c.valor | fmt }}{{ c.sufijo }}
            @if (c.diferencia !== null) {
              <span [class]="c.diferencia < 0 ? 'baja' : 'sube'">({{ c.diferencia | signo }})</span>
            }
          </dd>
        </div>
      }
    </dl>
  `,
})
export class Cifras {
  private readonly store = inject(HorarioStore);

  protected readonly cifras = computed<Cifra[]>(() => {
    const r = this.store.vista()?.resumen, inicial = this.store.resumenInicial();
    if (!r) return [];
    const hayPendientes = this.store.movimientosAplicados() > 0;
    return CIFRAS.map(([clave, nombre, sufijo]) => {
      const valor = r[clave] as number;
      const dif = inicial ? valor - (inicial[clave] as number) : 0;
      // R-UI-03: se muestra con |dif| ≥ 0,05 y si hay cambios desde la fotografía inicial.
      return { nombre, valor, sufijo, diferencia: hayPendientes && Math.abs(dif) >= 0.05 ? dif : null };
    });
  });
}
