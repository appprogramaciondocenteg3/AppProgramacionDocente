import { Component, input, output } from '@angular/core';
import { Falla } from '../../../escenario/interfaces/escenario';
import { Vista } from '../../interfaces/consulta';

/** Qué se puede consultar: las tablas, sus columnas y la unidad de cada cifra. No trae datos. */
@Component({
  selector: 'app-panel-esquema',
  templateUrl: './panel-esquema.html',
  styleUrl: './panel-esquema.css',
})
export class PanelEsquema {
  readonly vistas = input.required<Vista[] | null>();
  readonly falla = input.required<Falla | null>();
  readonly leer = output<void>();

  /** Donde va debajo de la consulta, parte plegado para no alejar el resultado. */
  protected readonly abierto = globalThis.matchMedia?.('(min-width: 1001px)').matches ?? true;
}
