import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  effect,
  inject,
  input,
  output,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { Falla } from '../../../escenario/interfaces/escenario';
import { sinConfirmacion } from '../../../escenario/utils/falla';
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
  protected readonly sinConfirmacion = sinConfirmacion;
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

  /**
   * Cambia al crear la cuenta, y con ella los campos son otros. Vaciarlos no basta: «Rehacer», del
   * navegador, volvía a escribir la contraseña.
   */
  protected readonly vez = signal(0);

  private readonly inyector = inject(Injector);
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
    this.tipo.set('lector');
    this.contrasena.set('');
    this.vez.update((n) => n + 1);
    afterNextRender(() => this.campoCorreo().nativeElement.focus(), { injector: this.inyector });
  }
}
