import { NgTemplateOutlet } from '@angular/common';
import { Component, computed, input, output } from '@angular/core';
import { CambioDistribucion, Diagnosticos, Sala } from '../../../escenario/interfaces/escenario';
import { nombreActividad, nombreBloque, nombreSala } from '../../../shared/utils/bloques';
import { primerasDelBloque } from '../../utils/diagnosticos';
import { EnlaceClase } from '../../../shared/components/enlace-clase/enlace-clase';

export type SugerenciaPropia = Diagnosticos['salasPropias']['sugerencias'][number];

/**
 * Lo que la API dice de las salas: la A3 (R-DIA-04), los cursos en PISCIS que caben en una sala
 * propia (R-DIA-05) o la distribución por capacidad (R-DIA-06). Un componente por sección:
 * `seccion` dice cuál. Todo con la matrícula de la planilla (Est.): nada se divide. Una sugerencia
 * se aplica con su botón, que solo avisa: la página manda el cambio (specs/interfaz-diagnosticos-edicion).
 * Origen: PF_App.html › htmlSalaA3, htmlSalasPropias, htmlDistribucion, aplicarSugerenciaSala y
 * aplicarDistribucion
 */
@Component({
  selector: 'app-salas',
  imports: [EnlaceClase, NgTemplateOutlet],
  templateUrl: './salas.html',
  styleUrls: ['../seccion.css', '../edicion.css'],
})
export class Salas {
  readonly escenario = input.required<string>();
  readonly seccion = input.required<'a3' | 'propias' | 'distribucion'>();
  readonly diagnosticos = input.required<Diagnosticos>();
  readonly salas = input.required<Sala[]>();
  /** Un lector ve las sugerencias, sin los botones que las aplican. */
  readonly editable = input.required<boolean>();
  /** Sin predicción, o mientras se aplica algo o se piden los diagnósticos: los botones no envían. */
  readonly bloqueado = input(false);

  readonly aplicarPropia = output<SugerenciaPropia>();
  readonly aplicarDistribucion = output<CambioDistribucion>();

  protected readonly a3 = computed(() => this.diagnosticos().a3);
  protected readonly dobles = computed(() => this.a3().filter((b) => b.clases.length > 1).length);
  protected readonly principales = computed(() =>
    this.diagnosticos().salasPropias.sugerencias.filter((s) => s.principal),
  );
  protected readonly otras = computed(() =>
    this.diagnosticos().salasPropias.sugerencias.filter((s) => !s.principal),
  );
  protected readonly primeras = computed(() =>
    primerasDelBloque(this.diagnosticos().distribucion.sugerencias),
  );
  protected readonly nombreBloque = nombreBloque;
  protected readonly nombreActividad = nombreActividad;

  protected pulsarPropia(s: SugerenciaPropia): void {
    if (!this.bloqueado()) this.aplicarPropia.emit(s);
  }

  protected pulsarDistribucion(o: CambioDistribucion): void {
    if (!this.bloqueado()) this.aplicarDistribucion.emit(o);
  }

  /** El nombre de una sala por su columna desde 0. */
  protected sala(columna: number): string {
    return nombreSala(this.salas(), columna);
  }
}
