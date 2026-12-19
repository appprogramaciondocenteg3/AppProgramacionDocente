import { Component, input, output } from '@angular/core';
import { Combinacion, Falla } from '../../../escenario/interfaces/escenario';

/** Lo que se sabe de la combinación que se ve: su número, sus choques y sus ventanas vienen de la API. */
export type EstadoCombinacion =
  | { estado: 'cargando' }
  | { estado: 'listo'; numero: number; combinacion: Combinacion }
  | { estado: 'fuera' }
  | { estado: 'falla'; falla: Falla };

/**
 * El modo Combinación de la semana (R-UI-01): qué combinación se ve y «Ver todos los paralelos».
 * Va en la barra de la semana, en lugar de «Se ve: …».
 * Origen: PF_App.html › pintarGrilla (la barra con `vista.combinacion`)
 */
@Component({
  selector: 'app-barra-combinacion',
  templateUrl: './barra-combinacion.html',
  styleUrl: './barra-combinacion.css',
})
export class BarraCombinacion {
  readonly paralelos = input.required<string[]>();
  readonly combinacion = input.required<EstadoCombinacion>();
  readonly verTodos = output<void>();
}
