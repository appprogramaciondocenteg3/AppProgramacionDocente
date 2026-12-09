import { Component, computed, inject } from '@angular/core';

import { FmtPipe, SignoPipe } from '../comun/formato.pipe';
import { HorarioStore } from '../horario/horario.store';

/**
 * Detalle a la derecha: la clase elegida, sus mejores destinos y la vista previa del destino elegido
 * (Δ, avisos y salas libres). Los avisos no impiden aplicar (supuesto de V-07 [PROP]).
 */
@Component({
  selector: 'app-panel-movimiento',
  imports: [FmtPipe, SignoPipe],
  template: `
    <aside class="panel">
      @if (store.paraleloElegido(); as p) {
        <h2>{{ p.paralelo }}</h2>
        <p>
          {{ p.inscritos | fmt: R() }} alumnos por semestre · desde {{ etiqueta(store.seleccion()!.bloque) }},
          sala {{ store.seleccion()!.sala }}
        </p>
        @if (p.externo) {
          <p class="aviso">Curso de servicio: su bloque lo fija otra unidad. No se sugieren destinos.</p>
        } @else {
          <h3>Mejores destinos sin avisos</h3>
          <ol class="sugerencias">
            @for (s of mejores(); track s.idHasta) {
              <li>
                <button type="button" class="enlace" (click)="store.elegirDestino(s.idHasta)">{{ s.hacia }}</button>
                {{ s.deltaAlumnosConChoque | signo: R() }} con choque ·
                {{ s.deltaVentanaCruda | signo: R() }} ventanas
              </li>
            } @empty {
              <li class="tenue">Ningún destino sin avisos.</li>
            }
          </ol>
          <p class="ayuda">O pincha un bloque de la semana.</p>
        }

        @if (store.evaluacion(); as ev) {
          <h3>Mover a {{ ev.resumen.hacia }}</h3>
          <table class="deltas">
            <tr><th>Alumnos con choque</th><td>{{ ev.resumen.deltaAlumnosConChoque | signo: R() }}</td></tr>
            <tr><th>Choques</th><td>{{ ev.resumen.deltaChoques | signo: R() }}</td></tr>
            <tr><th>Ventanas</th><td>{{ ev.resumen.deltaVentanaCruda | signo: R() }}</td></tr>
            <tr><th>Reubicados</th><td>{{ ev.resumen.reubicados | fmt: R() }}</td></tr>
          </table>
          @for (c of ev.resumen.conflictos; track c) {
            <p class="aviso">⚠ {{ c }}</p>
          }
          <fieldset class="salas">
            <legend>Sala{{ ev.estudiantes ? ' (Est. ' + ev.estudiantes + ')' : '' }}</legend>
            @for (s of ev.salas; track s.nombre) {
              <label [class.no-cabe]="!s.cabe">
                <input type="radio" name="sala" [checked]="store.salaElegida() === s.nombre"
                       (change)="store.salaElegida.set(s.nombre)" />
                {{ s.nombre }}
                <span class="tenue">
                  {{ s.capacidad ?? 'sin capacidad' }}{{ s.genesis ? ' · Génesis' : '' }}{{ s.misma ? ' · la misma' : '' }}{{ s.cabe ? '' : ' · no cabe' }}
                </span>
              </label>
            } @empty {
              <p class="aviso">No hay salas libres en ese bloque.</p>
            }
          </fieldset>
          <button type="button" (click)="store.aplicar()" [disabled]="!store.salaElegida() || store.ocupado()">
            {{ ev.resumen.conflictos.length ? 'Mover de todos modos' : 'Aplicar y repartir de nuevo' }}
          </button>
        }
        <button type="button" class="secundario" (click)="store.descartar()">Descartar</button>
      } @else {
        <h2>Detalle</h2>
        <p class="ayuda">Pincha una clase para ver dónde moverla y cuánto cambian los choques.</p>
      }
    </aside>
  `,
})
export class PanelMovimiento {
  protected readonly store = inject(HorarioStore);
  protected readonly R = this.store.replicas;

  protected readonly mejores = computed(() =>
    this.store.sugerencias().filter((s) => !s.conflictos.length).slice(0, 5),
  );

  protected etiqueta(id: number): string {
    return this.store.vista()?.bloques[id]?.etiqueta ?? '';
  }
}
