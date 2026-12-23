import { Component, ElementRef, input, model, signal, viewChild } from '@angular/core';

/** Una contraseña, con «Mostrar» para revisar lo escrito. */
@Component({
  selector: 'app-campo-contrasena',
  templateUrl: './campo-contrasena.html',
  styleUrls: ['./campo.css', './campo-contrasena.css'],
})
export class CampoContrasena {
  /** El `id` del campo. No se llama `id`: quedaría también en `<app-campo-contrasena>`. */
  readonly nombre = input.required<string>();
  readonly etiqueta = input.required<string>();
  /** Para el gestor de contraseñas del navegador. */
  readonly autocompletar = input.required<'current-password' | 'new-password'>();
  readonly ayuda = input('');
  readonly valor = model('');

  protected readonly visible = signal(false);
  private readonly campo = viewChild.required<ElementRef<HTMLInputElement>>('campo');

  /** Después de guardarla: que no quede en la página, ni el campo a la vista para la siguiente. */
  limpiar(): void {
    this.valor.set('');
    this.visible.set(false);
  }

  enfocar(): void {
    this.campo().nativeElement.focus();
  }
}
