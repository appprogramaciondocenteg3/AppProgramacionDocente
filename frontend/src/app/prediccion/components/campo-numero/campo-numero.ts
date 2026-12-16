import { Component, computed, input, model } from '@angular/core';

/**
 * Un número que se escribe como texto. Con `type="number"`, el navegador entrega vacío lo que no
 * entiende y la API lo tomaría como 0 sin avisar (specs/interfaz-prediccion, decisión 1).
 */
@Component({
  selector: 'app-campo-numero',
  templateUrl: './campo-numero.html',
  styleUrl: './campo-numero.css',
})
export class CampoNumero {
  readonly idCampo = input.required<string>();
  readonly etiqueta = input.required<string>();
  readonly ayuda = input<string>();
  readonly decimal = input(false);
  /** El mensaje de la API sobre este campo. */
  readonly error = input<string | null>(null);
  readonly valor = model.required<string>();

  protected readonly descripcion = computed(
    () =>
      [
        this.error() !== null && `${this.idCampo()}-error`,
        this.ayuda() && `${this.idCampo()}-ayuda`,
      ]
        .filter(Boolean)
        .join(' ') || null,
  );
}
