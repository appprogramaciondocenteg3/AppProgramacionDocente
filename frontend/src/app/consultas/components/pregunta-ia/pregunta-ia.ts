import { Component, input, linkedSignal, model, output } from '@angular/core';
import { Falla } from '../../../escenario/interfaces/escenario';
import { ScriptIa } from '../../interfaces/consulta';

/**
 * Donde se le pide un script a la IA (specs/interfaz-consultas-ia). Si la pregunta se puede enviar, por
 * ejemplo porque no trae un RUT, lo decide la API.
 */
@Component({
  selector: 'app-pregunta-ia',
  templateUrl: './pregunta-ia.html',
  styleUrl: './pregunta-ia.css',
})
export class PreguntaIa {
  readonly pregunta = model.required<string>();
  /** Hay una pregunta en el servidor: no se puede mandar otra. */
  readonly ocupado = input.required<boolean>();
  /** Se mandó desde aquí, y su script se va a mostrar. */
  readonly esperando = input.required<boolean>();
  readonly falla = input.required<Falla | null>();
  /** Un script que no se puso en el editor, porque reemplazaría algo escrito. */
  readonly pendiente = input.required<ScriptIa | null>();
  readonly pedir = output<void>();
  readonly poner = output<ScriptIa>();
  readonly conservar = output<void>();

  /** La persona prefirió lo suyo. El script ya se pagó: queda a mano, plegado. */
  protected readonly conservado = linkedSignal<ScriptIa | null, boolean>({
    source: this.pendiente,
    computation: () => false,
  });

  protected enviar(evento: Event): void {
    evento.preventDefault();
    if (!this.ocupado()) this.pedir.emit();
  }

  protected conservarLoMio(): void {
    this.conservado.set(true);
    this.conservar.emit();
  }
}
