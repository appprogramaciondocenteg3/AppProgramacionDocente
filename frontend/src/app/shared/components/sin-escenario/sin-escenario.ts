import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

/** Lo que dice una pantalla que se abrió sin escenario. Importar es solo para quien puede editar. */
@Component({
  selector: 'app-sin-escenario',
  imports: [RouterLink],
  templateUrl: './sin-escenario.html',
})
export class SinEscenario {
  /** Lo que se vería: «ver la semana». */
  readonly para = input.required<string>();
  readonly editable = input.required<boolean>();
}
