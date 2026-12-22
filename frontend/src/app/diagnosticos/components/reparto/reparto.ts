import { Component, computed, input, output } from '@angular/core';
import { Asignatura, RepartoAsignatura } from '../../../escenario/interfaces/escenario';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { Consulta } from '../../interfaces/consulta';
import { repartoEnAlumnos } from '../../../escenario/utils/reparto';
import { EnlaceClase } from '../../../shared/components/enlace-clase/enlace-clase';

/**
 * Por qué los alumnos de una asignatura se reparten así entre sus paralelos (R-DIA-08). Necesita
 * la predicción.
 * Origen: PF_App.html › pintarDetalleClase (reparto) y PF_Todo.gs › pfPorQueReparto_
 */
@Component({
  selector: 'app-reparto',
  imports: [CifraPipe, EnlaceClase],
  templateUrl: './reparto.html',
  styleUrls: ['../seccion.css', './reparto.css'],
})
export class Reparto {
  readonly escenario = input.required<string>();
  /** Las que tienen más de un paralelo. */
  readonly asignaturas = input.required<Asignatura[]>();
  readonly elegida = input('');
  readonly consulta = input<Consulta<RepartoAsignatura> | null>(null);
  readonly conPrediccion = input(false);
  readonly elegir = output<string>();

  /** Ya en alumnos: aquí se divide por las réplicas, una sola vez. */
  protected readonly datos = computed(() => {
    const c = this.consulta();
    return c?.estado === 'listo' ? repartoEnAlumnos(c.valor) : null;
  });
  protected readonly frases = computed(() => Object.entries(this.datos()?.diagnosticos ?? {}));

  protected alElegir(evento: Event): void {
    const valor = (evento.target as HTMLSelectElement).value;
    if (valor) this.elegir.emit(valor);
  }
}
