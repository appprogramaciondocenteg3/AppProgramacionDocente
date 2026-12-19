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
import { DecimalPipe } from '@angular/common';
import { leerHoras } from '../../utils/horas';

/**
 * Cuántas horas vale un bloque. Sin el valor, avisa que falta (lo tiene que decir Ignacio:
 * specs/carga-profesor, pregunta 1) y ofrece fijarlo; con él, lo dice y deja cambiarlo.
 */
@Component({
  selector: 'app-horas-bloque',
  imports: [DecimalPipe],
  templateUrl: './horas-bloque.html',
  styleUrl: './horas-bloque.css',
})
export class HorasBloque {
  private readonly inyector = inject(Injector);

  /** `null` si el escenario no lo tiene. */
  readonly horas = input.required<number | null>();
  readonly guardando = input(false);
  /** El `mensaje` de la API si no se pudo guardar. */
  readonly falla = input('');
  readonly guardar = output<number>();

  protected readonly abierto = signal(false);
  protected readonly texto = signal('');
  protected readonly malEscrito = signal(false);

  private readonly campo = viewChild<ElementRef<HTMLInputElement>>('campo');
  private readonly cambiar = viewChild<ElementRef<HTMLElement>>('cambiar');

  constructor() {
    // Guardado (también con el mismo valor): el campo se cierra y el foco vuelve a «Cambiar».
    let antes = false;
    effect(() => {
      const ahora = this.guardando();
      const termino = antes && !ahora;
      antes = ahora;
      if (!termino || untracked(this.falla) || !untracked(this.abierto)) return;
      this.abierto.set(false);
      afterNextRender(() => this.cambiar()?.nativeElement.focus(), { injector: this.inyector });
    });
  }

  protected abrir(): void {
    const h = this.horas();
    this.texto.set(h === null ? '' : String(h).replace('.', ','));
    this.malEscrito.set(false);
    this.abierto.set(true);
    afterNextRender(() => this.campo()?.nativeElement.focus(), { injector: this.inyector });
  }

  protected cancelar(): void {
    this.abierto.set(false);
    afterNextRender(() => this.cambiar()?.nativeElement.focus(), { injector: this.inyector });
  }

  protected enviar(evento: Event): void {
    evento.preventDefault();
    if (this.guardando()) return;
    const horas = leerHoras(this.texto());
    this.malEscrito.set(horas === null);
    if (horas !== null) this.guardar.emit(horas);
  }
}
