import { Component, input } from '@angular/core';

import { Problema } from '../../core/modelo/escenario';

/** Informe de importación: archivo, fila, columna, motivo y gravedad. */
@Component({
  selector: 'app-informe',
  template: `
    <details class="tarjeta informe" [open]="abierto()">
      <summary>Informe de importación: {{ problemas().length }} observación(es)</summary>
      <table>
        <thead>
          <tr><th>Archivo</th><th>Fila</th><th>Columna</th><th>Motivo</th><th>Gravedad</th></tr>
        </thead>
        <tbody>
          @for (p of problemas(); track $index) {
            <tr [class]="'gravedad-' + p.gravedad.replace(' ', '-')">
              <td>{{ p.archivo }}</td>
              <td>{{ p.fila ?? '—' }}</td>
              <td>{{ p.columna ?? '—' }}</td>
              <td>{{ p.motivo }}</td>
              <td>{{ p.gravedad }}</td>
            </tr>
          }
        </tbody>
      </table>
    </details>
  `,
})
export class Informe {
  readonly problemas = input.required<Problema[]>();
  readonly abierto = input(false);
}
