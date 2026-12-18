import {
  Component,
  ElementRef,
  afterNextRender,
  computed,
  effect,
  inject,
  Injector,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { Entrada, Escenario, OpcionesEdicion } from '../../../escenario/interfaces/escenario';
import { nombreActividad, nombreBloque } from '../../../shared/utils/bloques';
import { Accion } from '../../services/cambios.service';
import { Carga } from '../../services/panel.service';

/** Los tipos del cambio `actividad`, en el orden de la app antigua. */
const TIPOS = ['CATEDRA', 'AYUDANTIA', 'TALLER', 'LABORATORIO'];

/**
 * Las ediciones de una clase que no son moverla: cambiar de sala en el mismo bloque, pedir o quitar
 * la A3, cambiar el tipo, invertir cátedra ↔ taller y eliminarla (specs/interfaz-otras-ediciones).
 * No decide si una edición vale: lo dice la API, y su `mensaje` llega en `falla`.
 *
 * Origen: PF_App.html › pintarDetalle (l. 2733-2770), abrirCambioSala, alternarA3, cambiarTipo,
 * eliminarClase e invertirProfesores
 */
@Component({
  selector: 'app-editar-clase',
  templateUrl: './editar-clase.html',
  styleUrl: './editar-clase.css',
})
export class EditarClase {
  private readonly inyector = inject(Injector);

  readonly escenario = input.required<Escenario>();
  readonly clase = input.required<Entrada>();
  /** Las salas libres del bloque y si se puede invertir (`GET …/ediciones`). */
  readonly opciones = input.required<Carga<OpcionesEdicion>>();
  /** Por qué no se puede editar ahora. Vacío si se puede. */
  readonly sinEditar = input('');
  /** Por qué no se puede eliminar: eliminar reparte a todos, como mover. */
  readonly sinEliminar = input('');
  readonly haciendo = input<Accion | null>(null);
  /** El `mensaje` de la API si la última edición falló. */
  readonly falla = input('');
  /** El `texto` del cambio que se acaba de aplicar. */
  readonly aplicado = input('');

  /** `columna` de la sala, desde 1. */
  readonly cambiarSala = output<number>();
  readonly cambiarTipo = output<string>();
  readonly alternarA3 = output<void>();
  readonly invertir = output<void>();
  readonly eliminar = output<void>();
  /** Pedir de nuevo las salas libres. */
  readonly reintentar = output<void>();

  protected readonly salasAbiertas = signal(false);
  protected readonly confirmando = signal(false);
  protected readonly nombreBloque = nombreBloque;

  private readonly botonEliminar = viewChild<ElementRef<HTMLElement>>('botonEliminar');
  private readonly botonNo = viewChild<ElementRef<HTMLElement>>('botonNo');

  /** Las salas libres del bloque, con el nombre como se ve en la semana. */
  protected readonly salas = computed(() => {
    const { salas } = this.escenario();
    return this.opciones().valor?.salasMismoBloque.map((s) => ({
      ...s,
      nombre: salas.find((x) => x.columna === s.columna)?.nombreVisible || s.nombre,
    }));
  });

  protected readonly actividad = computed(() => nombreActividad(this.clase().actividad));
  protected readonly otrosTipos = computed(() =>
    TIPOS.filter((t) => t !== this.clase().actividad).map((t) => ({
      tipo: t,
      nombre: nombreActividad(t).toLowerCase(),
    })),
  );

  /** Otras clases del bloque que ya piden la A3: se avisa, no se bloquea (R-EDI-04). */
  protected readonly otrasA3 = computed(() => {
    const c = this.clase();
    return this.escenario()
      .catalogo.entradas.filter(
        (e) =>
          e.bloque === c.bloque &&
          e.pideA3 &&
          !e.replica &&
          !(e.paralelo === c.paralelo && e.columna === c.columna),
      )
      .map((e) => e.paralelo);
  });

  /** Lo que se edita ahora es de esta pantalla: el motivo de espera ya lo dice el estado. */
  protected readonly editando = computed(() => {
    const h = this.haciendo();
    return h === 'editar' || h === 'eliminar';
  });

  constructor() {
    // Otra clase, o la misma tras un cambio: lo que estaba abierto era de la anterior.
    effect(() => {
      this.clase();
      this.salasAbiertas.set(false);
      this.confirmando.set(false);
    });
  }

  protected alternarSalas(): void {
    if (this.sinEditar()) return;
    this.salasAbiertas.update((v) => !v);
  }

  protected elegirSala(columna: number): void {
    if (!this.sinEditar()) this.cambiarSala.emit(columna);
  }

  protected elegirTipo(tipo: string): void {
    if (!this.sinEditar()) this.cambiarTipo.emit(tipo);
  }

  protected pulsarA3(): void {
    if (!this.sinEditar()) this.alternarA3.emit();
  }

  protected pulsarInvertir(): void {
    if (!this.sinEditar()) this.invertir.emit();
  }

  /** Eliminar se confirma en el mismo lugar, con el foco en «No» (R-EDI-03). */
  protected pedirConfirmacion(): void {
    if (this.sinEliminar()) return;
    this.confirmando.set(true);
    afterNextRender(() => this.botonNo()?.nativeElement.focus(), { injector: this.inyector });
  }

  protected cancelar(): void {
    this.confirmando.set(false);
    this.volverAEliminar();
  }

  protected confirmar(): void {
    this.confirmando.set(false);
    this.volverAEliminar(); // los botones de la pregunta desaparecen
    if (!this.sinEliminar()) this.eliminar.emit();
  }

  private volverAEliminar(): void {
    afterNextRender(() => this.botonEliminar()?.nativeElement.focus(), { injector: this.inyector });
  }
}
