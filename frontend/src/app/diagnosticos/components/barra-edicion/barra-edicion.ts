import { Component, ElementRef, input, output, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AvisoEdicion, Haciendo } from '../../interfaces/edicion';

/**
 * La barra al pie de Diagnósticos: qué pasó con el último cambio, cuántos hay y «Deshacer». Fija
 * abajo al bajar, para que se vea junto al botón que se pulsó (specs/interfaz-diagnosticos-edicion).
 */
@Component({
  selector: 'app-barra-edicion',
  imports: [RouterLink],
  templateUrl: './barra-edicion.html',
  styleUrl: './barra-edicion.css',
})
export class BarraEdicion {
  readonly escenario = input.required<string>();
  /** Sin fotografía la API no acepta cambios. */
  readonly conFotografia = input.required<boolean>();
  readonly aplicados = input.required<number>();
  readonly porDeshacer = input.required<number>();
  readonly haciendo = input<Haciendo | null>(null);
  readonly aviso = input<AvisoEdicion | null>(null);
  /** Lo mismo que los botones de las secciones: sin fotografía, mientras se aplica algo o se piden
   * los diagnósticos, o si el horario cambió en otra ventana. */
  readonly bloqueado = input(false);
  /** El horario cambió en otra ventana (409 de versión): se dice aquí, junto al botón pulsado. */
  readonly cambiado = input(false);
  /** Tras un cambio no llegaron los diagnósticos nuevos: la lista que se ve es de antes. */
  readonly listaVieja = input(false);

  readonly deshacer = output();
  readonly cargar = output();

  private readonly estado = viewChild.required<ElementRef<HTMLElement>>('estado');

  /** Deja el foco en el aviso: el botón pulsado puede desaparecer con la lista nueva. */
  enfocar(): void {
    this.estado().nativeElement.focus();
  }

  protected pulsarDeshacer(): void {
    if (!this.bloqueado() && this.porDeshacer()) this.deshacer.emit();
  }
}
