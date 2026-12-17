import { NgTemplateOutlet } from '@angular/common';
import { Component, computed, input } from '@angular/core';
import { Diagnosticos, Sala } from '../../../escenario/interfaces/escenario';
import { nombreActividad, nombreBloque, nombreSala } from '../../../shared/utils/bloques';
import { EnlaceClase } from '../enlace-clase/enlace-clase';

/**
 * Lo que la API dice de las salas: la A3 (R-DIA-04), los cursos en PISCIS que caben en una sala
 * propia (R-DIA-05) o la distribución por capacidad (R-DIA-06). Un componente por sección:
 * `seccion` dice cuál. Todo con la matrícula de la planilla (Est.): nada se divide.
 * Origen: PF_App.html › htmlSalaA3, htmlSalasPropias y htmlDistribucion
 */
@Component({
  selector: 'app-salas',
  imports: [EnlaceClase, NgTemplateOutlet],
  templateUrl: './salas.html',
  styleUrls: ['../seccion.css'],
})
export class Salas {
  readonly escenario = input.required<string>();
  readonly seccion = input.required<'a3' | 'propias' | 'distribucion'>();
  readonly diagnosticos = input.required<Diagnosticos>();
  readonly salas = input.required<Sala[]>();

  protected readonly a3 = computed(() => this.diagnosticos().a3);
  protected readonly dobles = computed(() => this.a3().filter((b) => b.clases.length > 1).length);
  protected readonly principales = computed(() =>
    this.diagnosticos().salasPropias.sugerencias.filter((s) => s.principal),
  );
  protected readonly otras = computed(() =>
    this.diagnosticos().salasPropias.sugerencias.filter((s) => !s.principal),
  );
  protected readonly nombreBloque = nombreBloque;
  protected readonly nombreActividad = nombreActividad;

  /** El nombre de una sala por su columna desde 0. */
  protected sala(columna: number): string {
    return nombreSala(this.salas(), columna);
  }
}
