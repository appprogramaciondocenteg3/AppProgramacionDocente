import { DatePipe } from '@angular/common';
import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  effect,
  inject,
  input,
  model,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { Falla } from '../../../escenario/interfaces/escenario';
import { sinConfirmacion } from '../../../escenario/utils/falla';
import { CampoContrasena } from '../../../shared/components/campo-contrasena/campo-contrasena';
import { CambioCuenta, Cuenta } from '../../interfaces/cuenta';

type Accion = 'tipo' | 'contrasena' | 'desactivar';

/** El panel abierto bajo una cuenta. Solo hay uno a la vez. */
export interface PanelCuenta {
  id: number;
  accion: Accion;
}

/** Lo que pasó con el último cambio, junto a su cuenta. */
export interface ResultadoCuenta {
  id: number;
  hecho?: string;
  falla?: Falla;
}

/** Las cuentas y lo que se puede hacer con cada una (specs/interfaz-cuentas). */
@Component({
  selector: 'app-lista-cuentas',
  imports: [CampoContrasena, DatePipe],
  templateUrl: './lista-cuentas.html',
  styleUrl: './lista-cuentas.css',
})
export class ListaCuentas {
  protected readonly sinConfirmacion = sinConfirmacion;
  readonly cuentas = input.required<Cuenta[]>();
  /** El correo de quien está mirando: en su propia cuenta cambian las acciones y los avisos. */
  readonly propia = input.required<string>();
  readonly ocupado = input.required<boolean>();
  /** El `id` de la cuenta que se está cambiando. */
  readonly haciendo = input.required<number | null>();
  readonly resultado = input.required<ResultadoCuenta | null>();
  readonly panel = model.required<PanelCuenta | null>();

  readonly cambiar = output<{ cuenta: Cuenta; cambio: CambioCuenta }>();
  readonly ponerContrasena = output<{ cuenta: Cuenta; contrasena: string }>();

  protected readonly contrasena = signal('');

  private readonly inyector = inject(Injector);
  private readonly raiz = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly campo = viewChild(CampoContrasena);
  /** El botón que abrió el panel: al cancelar, el foco vuelve a él. */
  private origen?: HTMLElement;

  constructor() {
    // Lo escrito no pasa de un panel a otro ni queda después de cerrarlo.
    effect(() => {
      this.panel();
      this.contrasena.set('');
    });
  }

  protected abierto(cuenta: Cuenta, accion: Accion): boolean {
    const p = this.panel();
    return p?.id === cuenta.id && p.accion === accion;
  }

  protected alternar(cuenta: Cuenta, accion: Accion, evento: Event): void {
    if (this.ocupado()) return;
    if (this.abierto(cuenta, accion)) return this.cancelar();
    this.origen = evento.currentTarget as HTMLElement;
    this.panel.set({ id: cuenta.id, accion });
    this.despues(() => {
      if (accion === 'contrasena') this.campo()?.enfocar();
      else this.raiz.nativeElement.querySelector<HTMLElement>('.panel')?.focus();
    });
  }

  protected cancelar(): void {
    if (this.haciendo() !== null) return;
    this.panel.set(null);
    this.origen?.focus();
  }

  protected pedir(cuenta: Cuenta, cambio: CambioCuenta): void {
    if (!this.ocupado()) this.cambiar.emit({ cuenta, cambio });
  }

  /** No pide confirmación. Cierra el panel abierto: lo escrito ahí no se guarda. */
  protected reactivar(cuenta: Cuenta): void {
    if (this.ocupado()) return;
    this.panel.set(null);
    this.pedir(cuenta, { activa: true });
  }

  protected pedirContrasena(cuenta: Cuenta, evento: Event): void {
    evento.preventDefault();
    if (!this.ocupado()) this.ponerContrasena.emit({ cuenta, contrasena: this.contrasena() });
  }

  /** El cambio se hizo: se cierra el panel, se olvida la contraseña y el foco queda en la cuenta. */
  cerrar(id: number): void {
    this.panel.set(null);
    this.despues(() =>
      this.raiz.nativeElement.querySelector<HTMLElement>(`#cuenta-${id}`)?.focus(),
    );
  }

  /** La contraseña no sirvió: el foco vuelve a su campo. */
  corregirContrasena(): void {
    this.campo()?.enfocar();
  }

  private despues(hacer: () => void): void {
    afterNextRender(hacer, { injector: this.inyector });
  }
}
