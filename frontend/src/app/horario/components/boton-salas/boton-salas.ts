import { Component, computed, input, output } from '@angular/core';
import { nombreBloque } from '../../../shared/utils/bloques';

/** En un bloque de la semana, el botón que muestra sus salas (R-UI-01, modo normal). */
@Component({
  selector: 'app-boton-salas',
  templateUrl: './boton-salas.html',
  styleUrl: './boton-salas.css',
  host: { '[class.elegido]': 'elegido()' },
})
export class BotonSalas {
  readonly bloque = input.required<number>();
  /** Sus salas están en el panel derecho. */
  readonly elegido = input(false);
  readonly ver = output<number>();

  protected readonly nombre = computed(() => nombreBloque(this.bloque()));
}
