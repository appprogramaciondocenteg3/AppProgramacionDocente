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
  output,
  signal,
  untracked,
  viewChildren,
} from '@angular/core';
import {
  Entrada,
  OrigenProfesor,
  ProfesoresEscenario,
} from '../../../escenario/interfaces/escenario';
import { nombreActividad } from '../../../shared/utils/bloques';
import { Accion } from '../../services/cambios.service';
import { Carga } from '../../services/panel.service';

/** Las que atan al profesor (R-PRO-01): la ayudantía de la hoja no se corrige (specs/interfaz-profesores, PROP 1). */
const CON_PROFESOR = new Set(['CATEDRA', 'TALLER', 'LABORATORIO']);
/** «de la cátedra», «del taller», «del laboratorio». */
const DE: Record<string, string> = { CATEDRA: 'de la', TALLER: 'del', LABORATORIO: 'del' };
const ORIGEN: Record<OrigenProfesor, string> = {
  deducida: 'deducido de la planilla',
  hoja: 'de la hoja ProfesoresPorActividad',
  editada: 'corregido en la app',
};

/** Lo escrito, un nombre por coma; vacío deja la actividad sin profesor (PROP 4). */
export function leerNombres(texto: string): string[] {
  return texto
    .split(',')
    .map((n) => n.trim())
    .filter(Boolean);
}

/**
 * Quién dicta cada actividad del paralelo y de dónde sale (V-10), con «Corregir» en el mismo lugar
 * (specs/interfaz-profesores). No decide si la corrección vale: lo dice la API (`ocupado`,
 * `profesor_invalido`), y su `mensaje` llega en `falla`.
 */
@Component({
  selector: 'app-profesor-actividad',
  templateUrl: './profesor-actividad.html',
  styleUrl: './profesor-actividad.css',
})
export class ProfesorActividad {
  private readonly inyector = inject(Injector);

  readonly clase = input.required<Entrada>();
  /** `GET …/profesores`: las actividades de todo el horario. */
  readonly actividades = input.required<Carga<ProfesoresEscenario>>();
  /** Un lector no corrige: solo ve quién dicta. */
  readonly editable = input.required<boolean>();
  /** Por qué no se puede corregir ahora. Vacío si se puede. */
  readonly sinEditar = input('');
  readonly haciendo = input<Accion | null>(null);
  /** El `mensaje` de la API si la última corrección falló. */
  readonly falla = input('');
  /** El `texto` de la corrección que se acaba de aplicar. */
  readonly aplicado = input('');

  readonly corregir = output<{ actividad: string; profesores: string[] }>();
  readonly reintentar = output<void>();

  /** La actividad que se corrige, o `null`. */
  protected readonly abierta = signal<string | null>(null);
  protected readonly texto = signal('');

  private readonly campos = viewChildren<ElementRef<HTMLInputElement>>('campo');
  private readonly botones = viewChildren<ElementRef<HTMLElement>>('botonCorregir');

  /** Mientras llega la de una versión nueva, la anterior: que la lista no parpadee tras corregir. */
  private readonly respuesta = linkedSignal<ProfesoresEscenario | null, ProfesoresEscenario | null>(
    {
      source: () => this.actividades().valor,
      computation: (valor, antes) =>
        valor ?? (this.actividades().falla ? null : (antes?.value ?? null)),
    },
  );

  /**
   * Se ve la lista anterior mientras llega la de la versión nueva (tras corregir o deshacer):
   * corregir sobre ella podría volver a aplicar lo deshecho (revisión de planificación, P4).
   */
  private readonly releyendo = computed(
    () => !this.actividades().valor && !this.actividades().falla && this.respuesta() !== null,
  );
  /** Por qué no se puede corregir ahora. Vacío si se puede. */
  protected readonly bloqueo = computed(
    () => this.sinEditar() || (this.releyendo() ? 'Leyendo quién dicta cada actividad…' : ''),
  );

  protected readonly lineas = computed(() => {
    const { paralelo } = this.clase();
    return this.respuesta()
      ?.actividades.filter((a) => a.paralelo === paralelo && CON_PROFESOR.has(a.actividad))
      .map((a) => ({
        actividad: a.actividad,
        nombre: nombreActividad(a.actividad),
        de: `${DE[a.actividad]} ${nombreActividad(a.actividad).toLowerCase()}`,
        profesores: a.profesores,
        origen: ORIGEN[a.origen] ?? a.origen,
        editada: a.origen === 'editada',
      }));
  });

  constructor() {
    // Otra clase: lo que estaba abierto era de la anterior.
    effect(() => {
      this.clase().paralelo;
      this.abierta.set(null);
    });
    // Aplicada: se cierra. El foco pasa a su «Corregir», pero el detalle lo lleva enseguida a su
    // título, como tras las otras ediciones (profesores.spec.ts lo comprueba).
    effect(() => {
      if (!this.aplicado()) return;
      const actividad = untracked(this.abierta);
      if (actividad === null) return;
      this.abierta.set(null);
      this.enfocarBoton(actividad);
    });
  }

  protected abrir(actividad: string, profesores: string[]): void {
    if (this.bloqueo()) return;
    this.texto.set(profesores.join(', '));
    this.abierta.set(actividad);
    afterNextRender(() => this.campos()[0]?.nativeElement.focus(), { injector: this.inyector });
  }

  protected cancelar(): void {
    const actividad = this.abierta();
    this.abierta.set(null);
    if (actividad !== null) this.enfocarBoton(actividad);
  }

  protected guardar(evento: Event): void {
    evento.preventDefault();
    const actividad = this.abierta();
    if (actividad === null || this.bloqueo()) return;
    this.corregir.emit({ actividad, profesores: leerNombres(this.texto()) });
  }

  protected alEscapar(evento: Event): void {
    // Esc cierra el campo y no el detalle.
    evento.preventDefault();
    evento.stopPropagation();
    this.cancelar();
  }

  private enfocarBoton(actividad: string): void {
    afterNextRender(
      () =>
        this.botones()
          .find((b) => b.nativeElement.dataset['actividad'] === actividad)
          ?.nativeElement.focus(),
      { injector: this.inyector },
    );
  }
}
