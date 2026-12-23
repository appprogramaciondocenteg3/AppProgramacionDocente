import {
  Component,
  ElementRef,
  effect,
  input,
  output,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { Falla } from '../../../escenario/interfaces/escenario';
import { CampoContrasena } from '../../../shared/components/campo-contrasena/campo-contrasena';
import { CuentaNueva, TipoCuenta } from '../../interfaces/cuenta';

/** El formulario para crear una cuenta. Lo que vale un correo o una contraseña lo decide la API. */
@Component({
  selector: 'app-cuenta-nueva',
  imports: [CampoContrasena],
  templateUrl: './cuenta-nueva.html',
  styleUrls: ['../../../shared/components/campo-contrasena/campo.css', './cuenta-nueva.css'],
})
export class CuentaNuevaFormulario {
  /** Hay otro pedido en curso: no se puede crear todavía. */
  readonly ocupado = input.required<boolean>();
  readonly creando = input.required<boolean>();
  readonly falla = input.required<Falla | null>();
  /** El correo de la que se acaba de crear. */
  readonly creada = input.required<string>();
  readonly crear = output<CuentaNueva>();

  protected readonly correo = signal('');
  protected readonly tipo = signal<TipoCuenta>('lector');
  protected readonly contrasena = signal('');

  private readonly campoCorreo = viewChild.required<ElementRef<HTMLInputElement>>('campoCorreo');
  private readonly campoContrasena = viewChild.required(CampoContrasena);

  constructor() {
    effect(() => {
      const codigo = this.falla()?.codigo;
      if (!codigo) return;
      untracked(() => {
        if (codigo.startsWith('correo_')) this.campoCorreo().nativeElement.focus();
        else if (codigo === 'contrasena_invalida') this.campoContrasena().enfocar();
      });
    });
  }

  protected enviar(evento: Event): void {
    evento.preventDefault();
    if (this.ocupado()) return;
    this.crear.emit({
      correo: this.correo(),
      tipo: this.tipo(),
      contrasena: this.contrasena(),
    });
  }

  /** Ya se creó: el formulario queda como al principio, listo para otra. */
  limpiar(): void {
    this.correo.set('');
    this.campoCorreo().nativeElement.value = '';
    this.tipo.set('lector');
    this.campoContrasena().limpiar();
    this.campoCorreo().nativeElement.focus();
  }
}
