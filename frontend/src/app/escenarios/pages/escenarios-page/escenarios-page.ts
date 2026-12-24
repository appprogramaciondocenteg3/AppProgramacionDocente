import {
  Component,
  DestroyRef,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  effect,
  inject,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { Observable, Subscription, forkJoin, of } from 'rxjs';
import { Carga } from '../../../escenario/interfaces/carga';
import { Falla, Respuesta } from '../../../escenario/interfaces/escenario';
import { CargasService } from '../../../escenario/services/cargas.service';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { sinConfirmacion } from '../../../escenario/utils/falla';
import { SesionService } from '../../../shared/services/sesion.service';
import { AccionesHechas } from '../../components/acciones-hechas/acciones-hechas';
import { CargasArchivadas } from '../../components/cargas-archivadas/cargas-archivadas';
import { ListaEscenarios } from '../../components/lista-escenarios/lista-escenarios';
import { Accion, EscenarioResumen, ListaDeEscenarios, Panel } from '../../interfaces/escenarios';
import { EscenariosService } from '../../services/escenarios.service';
import { codigo } from '../../utils/casos';

/** Con estos la acción ya no se puede repetir: se hizo, o lo que nombraba no existe. */
const TERMINADA = new Set([
  'accion_sin_registro',
  'escenario_no_encontrado',
  'carga_no_encontrada',
]);

/**
 * Pantalla `/escenarios` (specs/interfaz-escenarios): los escenarios guardados y, solo para quien
 * puede editar, lo archivado en el histórico. Va una acción a la vez, siempre después de confirmar, y
 * ninguna se reintenta sola.
 */
@Component({
  selector: 'app-escenarios',
  imports: [AccionesHechas, CargasArchivadas, ListaEscenarios, RouterLink],
  templateUrl: './escenarios-page.html',
  styleUrl: './escenarios-page.css',
})
export class EscenariosPage {
  private readonly servicio = inject(EscenariosService);
  private readonly servicioCargas = inject(CargasService);
  private readonly escenario = inject(EscenarioService);
  private readonly sesion = inject(SesionService);
  private readonly inyector = inject(Injector);
  private readonly alDestruir = inject(DestroyRef);

  protected readonly editable = this.sesion.puedeEditar;
  protected readonly noEncontrado = this.escenario.noEncontrado;
  /** El que se abrió en esta pestaña. Se vuelve a mirar con cada lista: pudo borrarse. */
  protected readonly actual = signal(this.escenario.recordado());

  protected readonly lista = signal<ListaDeEscenarios | null>(null);
  protected readonly fallaLista = signal<Falla | null>(null);
  protected readonly cargas = signal<Carga[] | null>(null);
  protected readonly fallaCargas = signal<Falla | null>(null);
  protected readonly leyendo = signal(false);

  protected readonly panel = signal<Panel | null>(null);
  protected readonly haciendo = signal(false);
  /** Lo que respondió la API a la acción del panel, que sigue abierto. */
  protected readonly fallaAccion = signal<Falla | null>(null);
  /** Cómo terminó la última acción. Su panel ya se cerró. */
  protected readonly resultado = signal<{ bien: boolean; texto: string } | null>(null);
  protected readonly ocupado = computed(() => this.leyendo() || this.haciendo());

  protected readonly acciones = signal<Accion[] | null>(null);
  protected readonly fallaAcciones = signal<Falla | null>(null);
  private accionesAbiertas = false;

  protected readonly sinHistorico = computed(
    () => this.lista()?.escenarios.some((e) => e.archivado === null) ?? false,
  );

  /**
   * Cambia con la cuenta, y con ella los campos son otros. Vaciarlos no basta: «Rehacer», del
   * navegador, devolvería lo que escribió la persona anterior.
   */
  protected readonly persona = signal(0);

  private readonly aviso = viewChild<ElementRef<HTMLElement>>('aviso');
  private lectura?: Subscription;
  private lecturaAcciones?: Subscription;
  /** Una respuesta de un turno anterior la pidió otra persona. */
  private turno = 0;

  constructor() {
    this.leer();
    this.alDestruir.onDestroy(() => this.noEncontrado.set(false));
    // Un lector también puede estar aquí: si cambia la cuenta o su tipo, los guards no sacan a nadie.
    const cuenta = () => `${this.editable()} ${this.sesion.actual()?.correo ?? ''}`;
    let antes = untracked(cuenta);
    effect(() => {
      const ahora = cuenta();
      if (ahora === antes) return;
      antes = ahora;
      untracked(() => this.empezarDeNuevo());
    });
  }

  private empezarDeNuevo(): void {
    this.turno++;
    this.lectura?.unsubscribe();
    this.lecturaAcciones?.unsubscribe();
    this.leyendo.set(false);
    this.haciendo.set(false);
    this.cambiarPanel(null);
    this.noEncontrado.set(false);
    this.lista.set(null);
    this.fallaLista.set(null);
    this.cargas.set(null);
    this.fallaCargas.set(null);
    this.acciones.set(null);
    this.fallaAcciones.set(null);
    this.accionesAbiertas = false;
    this.persona.update((n) => n + 1);
    if (this.sesion.actual()) this.leer();
  }

  /** Lo que dijo la acción anterior no debe leerse bajo el panel nuevo. */
  protected cambiarPanel(panel: Panel | null): void {
    this.panel.set(panel);
    this.fallaAccion.set(null);
    this.resultado.set(null);
  }

  protected actualizar(): void {
    if (this.ocupado()) return;
    this.cambiarPanel(null);
    this.leer();
    this.leerAcciones();
  }

  /** Si una de las dos falla, la otra se ve igual. */
  private leer(): void {
    this.lectura?.unsubscribe();
    this.leyendo.set(true);
    this.lectura = forkJoin([
      this.servicio.listar(),
      this.editable() ? this.servicioCargas.listar() : of(null),
    ])
      .pipe(takeUntilDestroyed(this.alDestruir))
      .subscribe(([lista, cargas]) => {
        this.leyendo.set(false);
        this.fallaLista.set(lista.ok ? null : lista.falla);
        if (lista.ok) this.lista.set(lista.valor);
        this.fallaCargas.set(!cargas || cargas.ok ? null : cargas.falla);
        // Sin las de ahora no se puede decir si un periodo ya tiene carga.
        this.cargas.set(cargas?.ok ? cargas.valor : null);
        this.actual.set(this.escenario.recordado());
        this.revisarPanel();
      });
  }

  /** Lo que se iba a cambiar ya no está: no hay nada que confirmar. */
  private revisarPanel(): void {
    const p = this.panel();
    if (!p) return;
    const sigue =
      p.accion === 'quitar'
        ? this.cargas()?.some((c) => c.carga === p.carga)
        : this.lista()?.escenarios.some((e) => e.escenarioId === p.escenario);
    if (!sigue) this.terminar(false, 'Lo que ibas a cambiar ya no está. No se hizo nada.', false);
  }

  protected alAbrirAcciones(abiertas: boolean): void {
    this.accionesAbiertas = abiertas;
    this.leerAcciones();
  }

  private leerAcciones(): void {
    this.lecturaAcciones?.unsubscribe();
    if (!this.accionesAbiertas) return;
    this.lecturaAcciones = this.servicio
      .acciones()
      .pipe(takeUntilDestroyed(this.alDestruir))
      .subscribe((r) => {
        this.fallaAcciones.set(r.ok ? null : r.falla);
        this.acciones.set(r.ok ? r.valor : null);
      });
  }

  protected borrar(e: EscenarioResumen): void {
    this.hacer(this.servicio.borrar(e), () => `Escenario ${codigo(e.escenarioId)} borrado.`);
  }

  protected archivar(p: { escenario: EscenarioResumen; periodo: string }): void {
    // Con lo que respondió la API: otra persona pudo archivar ese periodo mientras tanto.
    this.hacer(
      this.servicio.archivar(p.escenario, p.periodo),
      (r) =>
        `Archivado para ${r.periodo}, ` +
        (r.conPrediccion
          ? 'con cifras de alumnos.'
          : 'sin cifras de alumnos: no tiene predicción.') +
        (r.reemplaza === null ? '' : ' Reemplazó a la carga anterior.'),
    );
  }

  protected quitar({ carga }: Carga): void {
    this.hacer(this.servicio.quitar(carga), (r) =>
      r.eraVigente
        ? `Carga quitada: ${r.periodo} quedó sin carga vigente.`
        : `Carga reemplazada de ${r.periodo} quitada.`,
    );
  }

  private hacer<T>(pedido: Observable<Respuesta<T>>, hecho: (valor: T) => string): void {
    if (this.ocupado()) return;
    this.haciendo.set(true);
    this.fallaAccion.set(null);
    const turno = this.turno;
    // No se corta al salir de la pantalla: el servidor lo hace igual.
    pedido.subscribe((r) => {
      if (turno !== this.turno || this.alDestruir.destroyed) return;
      this.haciendo.set(false);
      if (r.ok) return this.terminar(true, hecho(r.valor));
      const { codigo: motivo, mensaje } = r.falla;
      if (!motivo)
        return this.terminar(
          false,
          `${sinConfirmacion(r.falla)} Puede que se haya hecho: revisa la lista antes de repetirlo.`,
        );
      if (TERMINADA.has(motivo)) return this.terminar(false, mensaje);
      this.fallaAccion.set(r.falla);
      // Se vuelve a preguntar con los datos de ahora. El panel sigue abierto; nada se reintenta solo.
      if (motivo === 'version_desactualizada') this.leer();
    });
  }

  private terminar(bien: boolean, texto: string, leer = true): void {
    this.cambiarPanel(null);
    this.resultado.set({ bien, texto });
    // El botón que se pulsó desaparece con su panel.
    afterNextRender(() => this.aviso()?.nativeElement.focus(), { injector: this.inyector });
    if (!leer) return;
    this.leer();
    this.leerAcciones();
  }
}
