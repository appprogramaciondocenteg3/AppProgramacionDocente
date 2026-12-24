import { DatePipe } from '@angular/common';
import { Component, input, output } from '@angular/core';
import { Falla } from '../../../escenario/interfaces/escenario';
import { Accion } from '../../interfaces/escenarios';
import { FECHA, codigo } from '../../utils/casos';

/** Quién archivó, borró o quitó (V-15). Solo para administradores; se pide al abrirla. */
@Component({
  selector: 'app-acciones-hechas',
  imports: [DatePipe],
  templateUrl: './acciones-hechas.html',
  styleUrl: './acciones-hechas.css',
})
export class AccionesHechas {
  /** `null`: todavía no se leen. */
  readonly acciones = input.required<Accion[] | null>();
  readonly falla = input.required<Falla | null>();
  /** Se abrió o se cerró. */
  readonly abierta = output<boolean>();

  protected readonly fecha = FECHA;
  protected readonly codigo = codigo;

  protected alAlternar(evento: Event): void {
    this.abierta.emit((evento.target as HTMLDetailsElement).open);
  }
}
