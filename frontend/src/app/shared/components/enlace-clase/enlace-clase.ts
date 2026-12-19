import { Component, computed, input } from '@angular/core';
import { RouterLink } from '@angular/router';

/**
 * Un paralelo que abre su clase en el horario: `/horario?escenario=…&clase=…&bloque=…`. El horario
 * la elige y, si no estaba a la vista, marca su asignatura (`HorarioPage.irA`).
 */
@Component({
  selector: 'app-enlace-clase',
  imports: [RouterLink],
  templateUrl: './enlace-clase.html',
  styleUrl: './enlace-clase.css',
})
export class EnlaceClase {
  readonly escenario = input.required<string>();
  readonly paralelo = input.required<string>();
  /** Sin bloque, el horario abre la primera clase del paralelo. */
  readonly bloque = input<number>();

  protected readonly parametros = computed(() => ({
    escenario: this.escenario(),
    clase: this.paralelo(),
    bloque: this.bloque() ?? null,
  }));
}
