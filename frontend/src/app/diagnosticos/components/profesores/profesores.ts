import { Component, computed, input } from '@angular/core';
import { Diagnosticos } from '../../../escenario/interfaces/escenario';
import { nombreActividad, nombreBloque } from '../../../shared/utils/bloques';
import { EnlaceClase } from '../../../shared/components/enlace-clase/enlace-clase';

/**
 * Profesores con dos clases a la vez o con clases fuera de su disponibilidad (R-DIA-03). Sin
 * ayudantías.
 * Origen: PF_App.html › htmlConflictosProfesores
 */
@Component({
  selector: 'app-profesores',
  imports: [EnlaceClase],
  templateUrl: './profesores.html',
  styleUrls: ['../seccion.css'],
})
export class Profesores {
  readonly escenario = input.required<string>();
  readonly profesores = input.required<Diagnosticos['profesores']>();
  /** La planilla trae la disponibilidad (`hayDatos.disponibilidad`). */
  readonly conDisponibilidad = input(true);

  protected readonly conDobles = computed(() => this.profesores().filter((p) => p.dobles.length));
  protected readonly fueraDeDisponibilidad = computed(
    () => this.profesores().filter((p) => p.noDisp.length).length,
  );
  protected readonly nombreBloque = nombreBloque;
  protected readonly nombreActividad = nombreActividad;
}
