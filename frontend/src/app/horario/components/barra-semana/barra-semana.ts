import { Component, inject } from '@angular/core';
import { VistaService } from '../../services/vista.service';

/** La barra sobre la semana: qué se ve (lo pone la página), la vista y qué hay alrededor. */
@Component({
  selector: 'app-barra-semana',
  templateUrl: './barra-semana.html',
  styleUrl: './barra-semana.css',
})
export class BarraSemana {
  protected readonly vista = inject(VistaService);
}
