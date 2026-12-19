import { Component, computed, input, output, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Asignatura, Combinaciones as Respuesta } from '../../../escenario/interfaces/escenario';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { Consulta } from '../../interfaces/consulta';

/**
 * ¿Se pueden tomar juntas? (R-DIA-01): se eligen dos o más asignaturas y la API busca un paralelo
 * de cada una sin choques. Con muchas y ninguna libre puede tardar más de 10 s: se ve que trabaja
 * y se puede cancelar.
 * Origen: PF_App.html › htmlCombinaciones
 */
@Component({
  selector: 'app-combinaciones',
  imports: [CifraPipe, RouterLink],
  templateUrl: './combinaciones.html',
  styleUrls: ['../seccion.css', './combinaciones.css'],
})
export class Combinaciones {
  /** El escenario: «Ver en el horario» lleva a su semana en el modo Combinación. */
  readonly escenario = input.required<string>();
  /** Las asignaturas que tienen paralelos en el horario. */
  readonly asignaturas = input.required<Asignatura[]>();
  readonly consulta = input<Consulta<Respuesta> | null>(null);
  readonly revisar = output<string[]>();
  readonly cancelar = output<void>();

  protected readonly buscar = signal('');
  protected readonly elegidas = signal<string[]>([]);
  protected readonly faltaElegir = signal(false);

  protected readonly visibles = computed(() => {
    const t = this.buscar().trim().toLowerCase();
    if (!t) return this.asignaturas();
    return this.asignaturas().filter(
      (a) => a.asignatura.toLowerCase().includes(t) || a.nombre.toLowerCase().includes(t),
    );
  });
  protected readonly buscando = computed(() => this.consulta()?.estado === 'cargando');

  /** `?combinacion=` lleva solo los paralelos (specs/interfaz-diagnosticos-semana, propuesta 1). */
  protected verEnHorario(paralelos: string[]) {
    return { escenario: this.escenario(), combinacion: paralelos.join(',') };
  }

  protected alternar(asignatura: string): void {
    this.faltaElegir.set(false);
    this.elegidas.update((l) =>
      l.includes(asignatura) ? l.filter((a) => a !== asignatura) : [...l, asignatura],
    );
  }

  protected alRevisar(): void {
    if (this.buscando()) return;
    if (this.elegidas().length < 2) {
      this.faltaElegir.set(true);
      return;
    }
    this.revisar.emit(this.elegidas());
  }

  protected escribir(evento: Event): void {
    this.buscar.set((evento.target as HTMLInputElement).value);
  }
}
