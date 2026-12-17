import { Component, computed, input } from '@angular/core';
import { Asignatura, Diagnosticos } from '../../../escenario/interfaces/escenario';
import { nombreBloque } from '../../../shared/utils/bloques';
import { bloquesDistintos, gruposPorTipo } from '../../utils/diagnosticos';

/**
 * Celdas de la grilla que no entran en la simulación, por tipo (R-DIA-07), y las reservas de
 * sala, que ocupan su sala en ese bloque (V-21). Reemplaza la lista plegada bajo la semana.
 * Origen: PF_App.html › htmlFueraDePlanilla
 */
@Component({
  selector: 'app-fuera',
  templateUrl: './fuera.html',
  styleUrls: ['../seccion.css'],
})
export class Fuera {
  readonly fuera = input.required<Diagnosticos['fuera']>();
  readonly asignaturas = input.required<Asignatura[]>();

  protected readonly tipos = computed(() => gruposPorTipo(this.fuera().grupos));
  protected readonly nombres = computed(
    () => new Map(this.asignaturas().map((a) => [a.asignatura, a.nombre])),
  );
  protected readonly bloques = (celdas: { bloque: number }[]) =>
    bloquesDistintos(celdas).map(nombreBloque).join(', ');
}
