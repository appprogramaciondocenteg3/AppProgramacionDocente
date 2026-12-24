import { DatePipe } from '@angular/common';
import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  inject,
  input,
  model,
  output,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { Carga } from '../../../escenario/interfaces/carga';
import { Falla } from '../../../escenario/interfaces/escenario';
import { ListaDeEscenarios, Panel } from '../../interfaces/escenarios';
import {
  EstadoEscenario,
  FECHA,
  PeriodoArchivado,
  codigo,
  estadoEscenario,
  porPeriodo,
} from '../../utils/casos';

/** Lo archivado de cada periodo, y quitar una carga. Solo para administradores. */
@Component({
  selector: 'app-cargas-archivadas',
  imports: [DatePipe, RouterLink],
  templateUrl: './cargas-archivadas.html',
  styleUrls: ['../fila.css', './cargas-archivadas.css'],
})
export class CargasArchivadas {
  readonly cargas = input.required<Carga[]>();
  /** Para saber si el escenario de una carga sigue ahí. `null`: no se han leído. */
  readonly lista = input.required<ListaDeEscenarios | null>();
  readonly ocupado = input.required<boolean>();
  readonly haciendo = input.required<boolean>();
  readonly falla = input.required<Falla | null>();
  readonly panel = model.required<Panel | null>();
  readonly quitar = output<Carga>();

  protected readonly fecha = FECHA;
  protected readonly codigo = codigo;
  protected readonly periodos = computed(() => porPeriodo(this.cargas()));

  private readonly inyector = inject(Injector);
  private readonly raiz = inject<ElementRef<HTMLElement>>(ElementRef);
  private origen?: HTMLElement;

  protected estado(carga: Carga): EstadoEscenario {
    return estadoEscenario(carga, this.lista());
  }

  /** La que queda como la más nueva del periodo si se quita la vigente. No vuelve sola. */
  protected anterior(p: PeriodoArchivado): Carga | undefined {
    return p.cargas.find((c) => c !== p.vigente);
  }

  protected abierto({ carga }: Carga): boolean {
    const p = this.panel();
    return p?.accion === 'quitar' && p.carga === carga;
  }

  protected alternar(carga: Carga, evento: Event): void {
    if (this.ocupado()) return;
    if (this.abierto(carga)) return this.cancelar();
    this.origen = evento.currentTarget as HTMLElement;
    this.panel.set({ accion: 'quitar', carga: carga.carga });
    afterNextRender(() => this.raiz.nativeElement.querySelector<HTMLElement>('.panel')?.focus(), {
      injector: this.inyector,
    });
  }

  protected cancelar(): void {
    if (this.haciendo()) return;
    this.panel.set(null);
    this.origen?.focus();
  }

  /** El segundo clic de un doble clic no confirma. */
  protected confirmar(carga: Carga, { detail }: MouseEvent): void {
    if (!this.ocupado() && detail <= 1) this.quitar.emit(carga);
  }
}
