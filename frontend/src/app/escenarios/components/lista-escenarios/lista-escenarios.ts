import { DatePipe } from '@angular/common';
import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  linkedSignal,
  model,
  output,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { Carga } from '../../../escenario/interfaces/carga';
import { Falla } from '../../../escenario/interfaces/escenario';
import { EscenarioResumen, ListaDeEscenarios, Panel } from '../../interfaces/escenarios';
import {
  Conservado,
  FECHA,
  codigo,
  conservado,
  esPeriodo,
  estadoEscenario,
} from '../../utils/casos';

/** Los escenarios guardados y, para quien puede editar, archivar y borrar cada uno. */
@Component({
  selector: 'app-lista-escenarios',
  imports: [DatePipe, RouterLink],
  templateUrl: './lista-escenarios.html',
  styleUrls: ['../fila.css', './lista-escenarios.css'],
})
export class ListaEscenarios {
  readonly lista = input.required<ListaDeEscenarios>();
  /** Si la última lectura falló, la lista es de antes: no se afirma qué falta ni qué está archivado. */
  readonly alDia = input.required<boolean>();
  /** `null`: no se han leído, así que no se sabe si un periodo ya tiene carga. */
  readonly cargas = input.required<Carga[] | null>();
  readonly editable = input.required<boolean>();
  readonly ocupado = input.required<boolean>();
  /** El pedido del panel abierto está en curso. */
  readonly haciendo = input.required<boolean>();
  /** Lo que respondió la API a la acción del panel abierto. */
  readonly falla = input.required<Falla | null>();
  /** El id del último que se abrió en esta pestaña. */
  readonly actual = input.required<string | null>();
  readonly panel = model.required<Panel | null>();

  readonly borrar = output<EscenarioResumen>();
  readonly archivar = output<{ escenario: EscenarioResumen; periodo: string }>();

  protected readonly fecha = FECHA;
  protected readonly codigo = codigo;

  protected readonly periodo = signal('');
  /** El periodo ya se escribió: falta confirmar. */
  protected readonly confirmando = signal(false);
  protected readonly errorPeriodo = signal('');
  /** La falla que se muestra: la de un periodo no sigue bajo la pregunta de otro. */
  protected readonly fallaVista = linkedSignal(() => this.falla());

  /** La carga que se reemplazaría, y qué pasó con su escenario. */
  protected readonly reemplaza = computed(() => {
    const carga = this.cargas()?.find((c) => c.vigente && c.periodo === this.periodo());
    return (
      carga && { ...carga, estado: estadoEscenario(carga, this.alDia() ? this.lista() : null) }
    );
  });

  private readonly inyector = inject(Injector);
  private readonly raiz = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly campo = viewChild<ElementRef<HTMLInputElement>>('campo');
  /** El botón que abrió el panel: al cancelar, el foco vuelve a él. */
  private origen?: HTMLElement;

  constructor() {
    // Lo escrito no pasa de un panel a otro ni queda después de cerrarlo.
    effect(() => {
      this.panel();
      this.periodo.set('');
      this.confirmando.set(false);
      this.errorPeriodo.set('');
    });
    effect(() => {
      const f = this.falla();
      if (!f) return;
      untracked(() => {
        if (f.codigo.startsWith('periodo_')) this.cambiarPeriodo(f.mensaje);
        // Se vuelve a preguntar: el foco sale del botón que ya se pulsó.
        else if (f.codigo === 'version_desactualizada') this.enfocarPanel();
      });
    });
  }

  protected conserva(e: EscenarioResumen): Conservado | null {
    return this.alDia() ? conservado(e) : null;
  }

  protected vigentes(e: EscenarioResumen) {
    return (e.archivado ?? []).filter((c) => c.vigente);
  }

  protected abierto(e: EscenarioResumen, accion: 'archivar' | 'borrar'): boolean {
    const p = this.panel();
    return p?.accion === accion && p.escenario === e.escenarioId;
  }

  protected alternar(e: EscenarioResumen, accion: 'archivar' | 'borrar', evento: Event): void {
    if (this.ocupado()) return;
    if (this.abierto(e, accion)) return this.cancelar();
    this.origen = evento.currentTarget as HTMLElement;
    this.panel.set({ accion, escenario: e.escenarioId });
    if (accion === 'archivar') this.despues(() => this.campo()?.nativeElement.focus());
    else this.enfocarPanel();
  }

  protected cancelar(): void {
    if (this.haciendo()) return;
    this.panel.set(null);
    this.origen?.focus();
  }

  protected continuar(evento: Event): void {
    evento.preventDefault();
    if (this.ocupado()) return;
    const periodo = this.periodo().trim();
    if (!esPeriodo(periodo)) {
      this.errorPeriodo.set('El periodo se escribe con el año y el semestre: 2027-1 o 2027-2.');
      this.campo()?.nativeElement.focus();
      return;
    }
    if (!this.cargas()) {
      this.errorPeriodo.set(
        'No se pudieron leer las cargas archivadas: no se sabe si ese periodo ya tiene una. Pulsa «Actualizar» y vuelve a intentarlo.',
      );
      return;
    }
    this.periodo.set(periodo);
    this.errorPeriodo.set('');
    this.fallaVista.set(null);
    this.confirmando.set(true);
    this.enfocarPanel();
  }

  /** Vuelve al campo, con lo escrito. */
  protected cambiarPeriodo(error = ''): void {
    if (this.haciendo()) return;
    this.confirmando.set(false);
    this.errorPeriodo.set(error);
    this.despues(() => this.campo()?.nativeElement.focus());
  }

  /** El segundo clic de un doble clic no confirma: la pregunta pudo aparecer bajo el puntero. */
  protected confirmar(e: EscenarioResumen, { detail }: MouseEvent): void {
    if (this.ocupado() || detail > 1) return;
    if (this.panel()?.accion === 'borrar') this.borrar.emit(e);
    else if (this.cargas()) this.archivar.emit({ escenario: e, periodo: this.periodo() });
  }

  private enfocarPanel(): void {
    this.despues(() => this.raiz.nativeElement.querySelector<HTMLElement>('.panel')?.focus());
  }

  private despues(hacer: () => void): void {
    afterNextRender(hacer, { injector: this.inyector });
  }
}
