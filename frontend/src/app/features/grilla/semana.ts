import { Component, computed, inject } from '@angular/core';

import { BloqueVista, ClaseVista, ResumenMovimiento } from '../../core/modelo/escenario';
import { tono } from '../../core/modelo/formato';
import { SignoPipe } from '../comun/formato.pipe';
import { HorarioStore } from '../horario/horario.store';

const DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes'];
const TRAMOS = ['1 - 2', '3 - 4', '5 - 6', '7 - 8', '9 - 10', '11 - 12', '13 - 14'];

type EstadoDestino = 'origen' | 'propio' | 'destino' | 'sin-dato';

/**
 * La semana: 7 bloques × 5 días (R-UI-01). En modo Normal muestra las clases visibles; en modo Mover,
 * además, el Δ de alumnos con choque de llevar la clase elegida a cada bloque, por semestre (÷R).
 */
@Component({
  selector: 'app-semana',
  imports: [SignoPipe],
  template: `
    <div class="semana-contenedor">
      <table class="semana" [class.moviendo]="store.modo() === 'mover'">
        <thead>
          <tr>
            <th scope="col">Bloque</th>
            @for (d of dias; track d) {
              <th scope="col">{{ d }}</th>
            }
          </tr>
        </thead>
        <tbody>
          @for (t of tramos; track t; let fila = $index) {
            <tr>
              <th scope="row">{{ t }}</th>
              @for (d of dias; track d; let dia = $index) {
                @let b = bloque(dia, fila);
                @let s = sugerencia(b.id);
                <td [class]="clasesDeCelda(b, s)" [attr.title]="avisos(s)" (click)="store.elegirDestino(b.id)"
                    [attr.data-bloque]="b.id">
                  @if (b.protegido) {
                    <span class="marca">clave protegida</span>
                  }
                  @if (store.modo() === 'mover') {
                    @switch (estado(b.id)) {
                      @case ('origen') { <span class="delta">origen</span> }
                      @case ('propio') { <span class="delta tenue">ya tiene clase</span> }
                      @case ('destino') {
                        <button type="button" class="delta" (click)="$event.stopPropagation(); store.elegirDestino(b.id)"
                                [attr.aria-label]="'Mover a ' + b.etiqueta">
                          {{ s!.deltaAlumnosConChoque | signo: store.replicas() }}
                        </button>
                      }
                    }
                  }
                  @for (c of clases(b.id); track c.paralelo + c.sala) {
                    <button type="button" class="clase" [class.elegida]="esElegida(c)" [class.excluida]="c.excluida"
                            [style.background]="color(c)" [disabled]="c.excluida"
                            (click)="$event.stopPropagation(); store.elegirClase(c)">
                      {{ c.paralelo }}
                      <span class="detalle">{{ c.actividad }} · {{ c.sala }}@if (c.pideA3) { · A3 }</span>
                    </button>
                  }
                </td>
              }
            </tr>
          }
        </tbody>
      </table>
    </div>
  `,
})
export class Semana {
  protected readonly store = inject(HorarioStore);
  protected readonly dias = DIAS;
  protected readonly tramos = TRAMOS;

  private readonly bloques = computed(() => this.store.vista()?.bloques ?? []);

  protected bloque(dia: number, fila: number): BloqueVista {
    const id = dia * 7 + fila;
    return this.bloques()[id] ?? { id, etiqueta: '', protegido: false };
  }

  protected clases(id: number): ClaseVista[] {
    return this.store.clasesPorBloque().get(id) ?? [];
  }

  protected sugerencia(id: number): ResumenMovimiento | undefined {
    return this.store.sugerenciaPorDestino().get(id);
  }

  protected estado(id: number): EstadoDestino {
    const s = this.store.seleccion();
    if (s?.bloque === id) return 'origen';
    if (this.store.paraleloElegido()?.bloques.includes(id)) return 'propio';
    return this.sugerencia(id) ? 'destino' : 'sin-dato';
  }

  protected clasesDeCelda(b: BloqueVista, s: ResumenMovimiento | undefined): string {
    const clases = ['celda'];
    if (b.protegido) clases.push('protegido');
    if (this.store.modo() === 'mover') {
      clases.push('destino-' + this.estado(b.id));
      if (s?.conflictos.length) clases.push('conflicto');
      if (s && s.deltaAlumnosConChoque < 0) clases.push('mejora');
      if (s && s.deltaAlumnosConChoque > 0) clases.push('empeora');
      if (this.store.destino() === b.id) clases.push('elegido');
    }
    return clases.join(' ');
  }

  protected avisos(s: ResumenMovimiento | undefined): string | null {
    return s?.conflictos.length ? s.conflictos.join('\n') : null;
  }

  protected color(c: ClaseVista): string {
    return c.excluida ? '#eeeeee' : tono(this.store.asignaturaDe().get(c.paralelo) ?? c.paralelo);
  }

  protected esElegida(c: ClaseVista): boolean {
    const s = this.store.seleccion();
    return !!s && s.paralelo === c.paralelo && s.bloque === c.bloque;
  }
}
