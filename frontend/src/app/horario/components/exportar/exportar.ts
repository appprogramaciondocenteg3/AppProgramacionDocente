import {
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Escenario, Exportables, Falla } from '../../../escenario/interfaces/escenario';
import { ExportarService } from '../../services/exportar.service';
import {
  CAMPOS,
  CON_SELECCION,
  DESCRIPCIONES,
  seleccionDe,
  textoSeleccion,
} from '../../utils/exportar';
import { asignaturasDeParalelos } from '../../utils/capas';
import { Filtros, alternar } from '../../utils/filtros';

/**
 * El diálogo «Exportar» (specs/interfaz-exportar): elige las tablas y baja el Excel o un CSV. No
 * cambia el horario ni la lista de cambios (ARQUITECTURA A18).
 */
@Component({
  selector: 'app-exportar',
  templateUrl: './exportar.html',
  styleUrl: './exportar.css',
})
export class Exportar {
  private readonly servicio = inject(ExportarService);
  private readonly alDestruir = inject(DestroyRef);

  readonly escenario = input.required<Escenario>();
  readonly filtros = input.required<Filtros>();
  /** Los paralelos de la combinación que se ve en la semana, si hay una. */
  readonly combinacion = input<string[]>([]);
  readonly cerrar = output<void>();
  /** El servidor tiene otra versión del horario. */
  readonly cambio = output<void>();
  readonly cargar = output<void>();

  private readonly dialogo = viewChild.required<ElementRef<HTMLDialogElement>>('dialogo');

  protected readonly datos = signal<Exportables | null>(null);
  protected readonly fallaAlLeer = signal<Falla | null>(null);
  protected readonly otraVersion = signal(false);
  private readonly intento = signal(0);

  /** Lo que se está bajando: `xlsx`, o la tabla de un CSV. */
  protected readonly bajando = signal<string | null>(null);
  protected readonly fallaAlBajar = signal<Falla | null>(null);
  protected readonly bajado = signal('');

  /** Parten todas marcadas: se guarda lo que se desmarcó. */
  private readonly desmarcadas = signal<ReadonlySet<string>>(new Set());
  /**
   * Lo marcado, más las asignaturas de la combinación: con un enlace desde Diagnósticos pueden no
   * estar marcadas, y la API solo recorta lo marcado (en la app antigua siempre lo estaban).
   */
  private readonly alcance = computed<Filtros>(() => {
    const filtros = this.filtros();
    const deLaCombinacion = asignaturasDeParalelos(this.escenario().catalogo, this.combinacion());
    return { ...filtros, asignaturas: new Set([...filtros.asignaturas, ...deLaCombinacion]) };
  });
  /** Cuántas disponibilidades se aceptaron: la API no las pone en ninguna tabla. */
  protected readonly disponibilidades = computed(
    () => this.escenario().edicion.pendientes.filter((p) => p.tipo === 'disponibilidad').length,
  );
  protected readonly marcado = computed(() => textoSeleccion(this.alcance()));

  protected readonly filas = computed(() =>
    (this.datos()?.tablas ?? []).map((t) => {
      const sinSeleccion = CON_SELECCION.has(t.tabla) && !this.marcado();
      const motivo = !t.disponible
        ? (t.motivo ?? 'No se puede exportar ahora.')
        : sinSeleccion
          ? 'Marca asignaturas, profesores o salas en la lista.'
          : '';
      return {
        ...t,
        motivo,
        descripcion: DESCRIPCIONES[t.tabla] ?? '',
        alcance: motivo || !CON_SELECCION.has(t.tabla) ? '' : this.textoAlcance(t.tabla),
        elegida: !motivo && !this.desmarcadas().has(t.tabla),
      };
    }),
  );
  protected readonly elegidas = computed(() =>
    this.filas()
      .filter((f) => f.elegida)
      .map((f) => f.tabla),
  );

  /** Con profesores elegidos, la columna Profesor va marcada si no se tocó, como hace la API (H6). */
  protected readonly campos = computed(() => {
    const tocados = this.servicio.campos();
    return CAMPOS.map((c) => ({
      ...c,
      marcado:
        tocados[c.clave] ?? (c.marcado || (c.clave === 'PROF' && !!this.filtros().profesores.size)),
    }));
  });

  constructor() {
    afterNextRender(() => this.dialogo().nativeElement.showModal());
    effect((alCambiar) => {
      const { escenarioId, version } = this.escenario();
      this.intento();
      this.datos.set(null);
      this.fallaAlLeer.set(null);
      const lectura = this.servicio.exportables(escenarioId).subscribe((r) => {
        if (!r.ok) this.fallaAlLeer.set(r.falla);
        else if (r.valor.version !== version) this.avisarOtraVersion();
        else this.datos.set(r.valor);
      });
      alCambiar(() => lectura.unsubscribe());
    });
  }

  /** Qué parte del horario trae la tabla: al abrir, la lista solo marca el primer semestre. */
  private textoAlcance(tabla: string): string {
    if (!this.combinacion().length) return `lo marcado en la lista: ${this.marcado()}`;
    if (tabla === 'semana') return 'la combinación que se ve';
    // R-EXP-01: una asignatura va completa, no solo con el paralelo de la combinación.
    return `lo marcado en la lista y todos los paralelos de las asignaturas de la combinación: ${this.marcado()}`;
  }

  protected reintentar(): void {
    this.dialogo().nativeElement.focus(); // el botón desaparece
    this.intento.update((n) => n + 1);
  }

  protected alternarTabla(tabla: string): void {
    this.desmarcadas.update((d) => alternar(d, tabla));
  }

  protected alternarCampo(clave: string, marcado: boolean): void {
    this.servicio.campos.update((c) => ({ ...c, [clave]: marcado }));
  }

  protected bajarExcel(): void {
    if (this.elegidas().length) this.bajar('xlsx', this.elegidas());
  }

  protected bajarCsv(tabla: string): void {
    this.bajar('csv', [tabla]);
  }

  private bajar(formato: 'xlsx' | 'csv', tablas: string[]): void {
    if (this.bajando()) return;
    const escenario = this.escenario();
    this.bajando.set(formato === 'csv' ? tablas[0] : formato);
    this.fallaAlBajar.set(null);
    this.bajado.set('');
    const seleccion = seleccionDe(this.alcance(), this.servicio.campos(), this.combinacion());
    const pedido = { tablas, formato, seleccion };
    this.servicio
      .archivo(escenario, formato === 'csv' ? { ...pedido, separador: ';' } : pedido)
      .pipe(takeUntilDestroyed(this.alDestruir)) // cerrar el diálogo cancela la descarga
      .subscribe((r) => {
        this.bajando.set(null);
        if (!r.ok) return this.fallaAlBajar.set(r.falla);
        // Pudo cambiar con el diálogo abierto: el archivo no sería el de lo que se ve.
        if (r.valor.version !== escenario.version) {
          this.dialogo().nativeElement.focus(); // el botón de la descarga desaparece
          return this.avisarOtraVersion();
        }
        this.servicio.guardar(r.valor);
        this.bajado.set(r.valor.nombre);
      });
  }

  private avisarOtraVersion(): void {
    this.datos.set(null);
    this.otraVersion.set(true);
    this.cambio.emit();
  }

  protected salir(): void {
    this.dialogo().nativeElement.close(); // el foco vuelve a «Exportar»
    this.cerrar.emit();
  }

  protected cargarDeNuevo(): void {
    this.salir();
    this.cargar.emit();
  }

  /** Las teclas no salen del diálogo: en la página, Esc cierra paneles y Ctrl + Z deshace. */
  protected alTeclear(evento: KeyboardEvent): void {
    evento.stopPropagation();
  }
}
