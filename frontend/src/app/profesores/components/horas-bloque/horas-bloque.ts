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
 * specs/carga-profesor, pregunta 1) y ofrece fijarlo; con él, lo dice y deja cambiarlo o quitarlo.
 * No revisa lo escrito: el error es el de la API (specs/interfaz-ajustes, punto 5).
 */
@Component({
  selector: 'app-horas-bloque',
  imports: [DecimalPipe],
  templateUrl: './horas-bloque.html',
  styleUrl: './horas-bloque.css',
})
export class HorasBloque {
  private readonly inyector = inject(Injector);

  /** Un lector ve el valor, sin los botones que lo cambian. */
  readonly editable = input.required<boolean>();
  /** `null` si el escenario no lo tiene. */
  readonly horas = input.required<number | null>();
  readonly guardando = input(false);
  /** El `mensaje` de la API si no se pudo guardar. */
  readonly falla = input('');
  readonly guardar = output<number | string>();
  readonly quitar = output<void>();

  protected readonly abierto = signal(false);
  protected readonly texto = signal('');
  /** Lo último que se pidió: el estado y el error dicen si fue fijar o quitar (revisión de la 16j, R3). */
  protected readonly quitando = signal(false);

  private readonly campo = viewChild<ElementRef<HTMLInputElement>>('campo');
  private readonly cambiar = viewChild<ElementRef<HTMLElement>>('cambiar');

  constructor() {
    // Guardado (también con el mismo valor) o quitado: el campo se cierra y el foco vuelve a
    // «Cambiar» o, sin valor, a «Fijar las horas por bloque».
    let antes = false;
    effect(() => {
      const ahora = this.guardando();
      const termino = antes && !ahora;
      antes = ahora;
      if (!termino || untracked(this.falla)) return;
      this.abierto.set(false);
      afterNextRender(() => this.cambiar()?.nativeElement.focus(), { injector: this.inyector });
    });
  }

  protected abrir(): void {
    const h = this.horas();
    this.texto.set(h === null ? '' : String(h).replace('.', ','));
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
    this.quitando.set(false);
    this.guardar.emit(leerHoras(this.texto()));
  }

  protected alQuitar(): void {
    if (this.guardando()) return;
    this.quitando.set(true);
    this.quitar.emit();
  }
}
