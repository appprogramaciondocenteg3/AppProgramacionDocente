import { Component, computed, input } from '@angular/core';
import { Diagnosticos } from '../../../escenario/interfaces/escenario';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { fueraDeLaLista, pedidosEnAlumnos } from '../../utils/diagnosticos';
import { EnlaceClase } from '../../../shared/components/enlace-clase/enlace-clase';

/**
 * Las horas de cada paralelo contra MALLAS y los paralelos sin clases (`seccion: 'horas'`), o lo
 * que dice la lista del semestre (`seccion: 'lista'`).
 * Origen: PF_App.html › pintarDetalleResumen (horas) y PF_Todo.gs › pfTextoFiltroAsignaturas_
 */
@Component({
  selector: 'app-horas',
  imports: [CifraPipe, EnlaceClase],
  templateUrl: './horas.html',
  styleUrls: ['../seccion.css'],
})
export class Horas {
  readonly escenario = input.required<string>();
  readonly seccion = input.required<'horas' | 'lista'>();
  readonly diagnosticos = input.required<Diagnosticos>();

  protected readonly fueraDeLaLista = computed(() => fueraDeLaLista(this.diagnosticos()));
  protected readonly pedidos = pedidosEnAlumnos;
}
