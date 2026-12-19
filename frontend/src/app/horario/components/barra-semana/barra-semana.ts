import { Component, inject, input } from '@angular/core';
import { VistaService } from '../../services/vista.service';

/**
 * La barra sobre la semana: qué se ve (lo pone la página), la vista, las casillas «Génesis libres» y
 * «Alumnos con clase» y qué hay alrededor.
 */
@Component({
  selector: 'app-barra-semana',
  templateUrl: './barra-semana.html',
  styleUrl: './barra-semana.css',
})
export class BarraSemana {
  protected readonly vista = inject(VistaService);
  /** Las casillas: no en el modo mover, como en la app antigua. */
  readonly capas = input(true);

  protected marcar(casilla: 'genesis' | 'conClase', evento: Event): void {
    this.vista[casilla].set((evento.target as HTMLInputElement).checked);
  }
}
