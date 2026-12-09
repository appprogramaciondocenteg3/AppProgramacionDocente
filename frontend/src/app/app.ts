import { Component, inject } from '@angular/core';

import { Semana } from './features/grilla/semana';
import { Cifras } from './features/horario/cifras';
import { Filtros } from './features/horario/filtros';
import { HorarioStore } from './features/horario/horario.store';
import { Informe } from './features/horario/informe';
import { Importacion } from './features/importacion/importacion';
import { PanelMovimiento } from './features/panel-movimiento/panel-movimiento';

/** Pantalla principal: barra de cifras arriba, asignaturas a la izquierda, semana al centro, detalle a la derecha. */
@Component({
  selector: 'app-root',
  imports: [Cifras, Filtros, Importacion, Informe, PanelMovimiento, Semana],
  providers: [HorarioStore],
  template: `
    <header class="barra">
      <h1>Programación docente</h1>
      @if (store.vista(); as v) {
        <app-cifras />
        <div class="acciones">
          <span class="tenue">versión {{ v.version }} · R = {{ v.replicas }}</span>
          <a [href]="store.urlExportar('xlsx')" download>Exportar XLSX</a>
          <a [href]="store.urlExportar('csv')" download>Exportar CSV</a>
          <button type="button" class="secundario" (click)="store.vista.set(null)">Importar otro</button>
        </div>
      }
    </header>

    @if (store.mensaje(); as m) {
      <p class="mensaje" [class.error]="m.tipo === 'error'" role="status">
        {{ m.texto }}
        <button type="button" class="enlace" (click)="store.mensaje.set(null)" aria-label="Cerrar">×</button>
      </p>
    }

    @if (store.vista()) {
      <p class="nota">
        El horario vive en la memoria del servidor: si el servidor se reinicia, se pierde. Exporta para conservarlo.
      </p>
      @if (store.informe().length) {
        <app-informe [problemas]="store.informe()" />
      }
      <main class="horario">
        <app-filtros />
        <app-semana />
        <app-panel-movimiento />
      </main>
    } @else {
      <main class="inicio">
        <app-importacion />
        @if (store.informe().length) {
          <app-informe [problemas]="store.informe()" [abierto]="true" />
        }
      </main>
    }
  `,
})
export class App {
  protected readonly store = inject(HorarioStore);
}
