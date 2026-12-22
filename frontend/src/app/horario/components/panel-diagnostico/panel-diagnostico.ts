import { NgTemplateOutlet } from '@angular/common';
import {
  Component,
  ElementRef,
  computed,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import {
  Candidato,
  CandidatosAgregar,
  Choques,
  ChoquesPares,
  Diagnosticos,
  Entrada,
  Escenario,
} from '../../../escenario/interfaces/escenario';
import { RouterLink } from '@angular/router';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { textoPendiente } from '../../../escenario/utils/cambio';
import { Carga } from '../../services/panel.service';
import { nombreActividad, nombreBloque } from '../../../shared/utils/bloques';
import { listaCandidatos } from '../../utils/agregar';

/** Los pares que se ven antes de pedir el resto. */
const PRIMEROS_PARES = 10;
/** Los pares se piden con la predicción al día: si no lo está, ya lo dicen los choques. */
const SIN_PREDICCION_AL_DIA = new Set(['sin_fotografia', 'fotografia_desactualizada']);

/**
 * El diagnóstico de todo el escenario, aunque los filtros oculten sus clases: dónde chocan los
 * alumnos y otros controles. Los pares y los choques por bloque vienen en alumnos simulados (se
 * dividen por las réplicas aquí, una vez); el sobrecupo es matrícula de la planilla y no se divide.
 *
 * Origen: PF_App.html › pintarDetalleResumen (el resto de sus secciones: 16f)
 */
@Component({
  selector: 'app-panel-diagnostico',
  imports: [CifraPipe, NgTemplateOutlet, RouterLink],
  templateUrl: './panel-diagnostico.html',
  styleUrl: './panel-diagnostico.css',
})
export class PanelDiagnostico {
  readonly escenario = input.required<Escenario>();
  /** Los de todo el horario. */
  readonly choques = input.required<Carga<Choques>>();
  /** Todos los pares con choque, en alumnos simulados. */
  readonly todosLosPares = input.required<Carga<ChoquesPares>>();
  readonly diagnosticos = input.required<Carga<Diagnosticos>>();
  /** Los paralelos a los que les faltan horas (specs/interfaz-agregar). */
  readonly candidatos = input.required<Carga<CandidatosAgregar>>();
  /** Un lector no asigna: solo ve las horas que faltan. */
  readonly editable = input.required<boolean>();
  /** Por qué no se puede agregar una clase ahora. Vacío si se puede. */
  readonly sinAgregar = input('');
  /** El horario guardado ya no es el que se ve: no hay respuesta que esperar. */
  readonly cambiado = input(false);
  /** Se abrió con un botón: también se cierra con uno. */
  readonly enHoja = input(false);
  /** Ir a la clase de un paralelo en un bloque o, sin él, a la primera. */
  readonly ir = output<{ paralelo: string; bloque?: number }>();
  readonly elegir = output<Entrada>();
  /** Entrar al modo Asignar con ese paralelo. */
  readonly asignar = output<Candidato>();
  readonly verBloque = output<number>();
  readonly reintentar = output<void>();
  readonly cerrar = output<void>();

  protected readonly nombreBloque = nombreBloque;
  protected readonly textoPendiente = textoPendiente;
  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  /** Se pidió ver todos los pares, no solo los primeros. */
  protected readonly verTodos = signal(false);

  /**
   * Divididos por las réplicas. Vacío hasta saber, por los choques, que la predicción está al día.
   * `null` mientras no lleguen.
   */
  protected readonly pares = computed(() => {
    if (!this.choques().valor?.replicas) return [];
    const respuesta = this.todosLosPares().valor;
    if (!respuesta) return null;
    const { replicas, pares } = respuesta;
    return pares.map((par) => ({
      ...par,
      alumnos: par.alumnos / replicas,
      bloques: par.bloques.map((b) => ({ ...b, alumnos: b.alumnos / replicas })),
    }));
  });
  protected readonly paresVisibles = computed(() => {
    const pares = this.pares() ?? [];
    return this.verTodos() ? pares : pares.slice(0, PRIMEROS_PARES);
  });
  protected readonly paresOcultos = computed(
    () => (this.pares()?.length ?? 0) - this.paresVisibles().length,
  );
  /** Una falla de los pares que no sea la de la predicción vencida, que ya se explica. */
  protected readonly fallaPares = computed(() => {
    const falla = this.todosLosPares().falla;
    return falla && !SIN_PREDICCION_AL_DIA.has(falla.codigo) ? falla : null;
  });
  protected readonly fallaChoques = computed(() => this.choques().falla ?? this.fallaPares());

  protected readonly bloques = computed(() => {
    const { bloques = [], replicas = null } = this.choques().valor ?? {};
    if (!replicas) return [];
    return bloques
      .filter((b) => b.alumnosConChoque)
      .map((b) => ({ bloque: b.bloque, alumnos: b.alumnosConChoque! / replicas }))
      .sort((x, y) => y.alumnos - x.alumnos || x.bloque - y.bloque);
  });

  protected readonly sinCapacidad = computed(
    () => this.escenario().salas.filter((s) => !s.capacidad).length,
  );

  protected readonly noDisponibles = computed(() =>
    (this.diagnosticos().valor?.profesores ?? []).flatMap((p) =>
      p.noDisp.flatMap((b) =>
        b.clases.map((c) => ({ profesor: p.nombre, paralelo: c.paralelo, bloque: b.id })),
      ),
    ),
  );

  /**
   * Las clases con sobrecupo, con su celda: el salto elige esa misma clase, también si el paralelo
   * ocupa dos salas del bloque. Matrícula y cupos: no se dividen.
   */
  protected readonly sobrecupo = computed(() => {
    const { entradas } = this.escenario().catalogo;
    return (this.diagnosticos().valor?.distribucion.sobrecupoPorClase ?? []).map((x) => {
      const clase = entradas.find((e) => e.fila === x.fila && e.columna === x.columna) ?? null;
      return { ...x, clase, sala: clase?.salaVisible ?? '' };
    });
  });

  protected readonly protegidas = computed(() => {
    const { catalogo, bloquesProtegidos } = this.escenario();
    return catalogo.entradas
      .filter((e) => !e.replica && bloquesProtegidos.includes(e.bloque))
      .sort((x, y) => x.bloque - y.bloque)
      .map((clase) => ({
        clase,
        actividad: nombreActividad(clase.actividad).slice(0, 3).toLowerCase(),
      }));
  });

  /** Sin clases, a los que les faltan horas y, aparte, los de prestación. `null` mientras no llegan. */
  protected readonly candidatosVisibles = computed(() => {
    const c = this.candidatos().valor;
    return c ? listaCandidatos(c) : null;
  });
  protected readonly fallaCandidatos = computed(() => this.candidatos().falla);

  enfocar(): void {
    this.titulo().nativeElement.focus();
  }

  /**
   * Al salir del modo Asignar sin agregar: el foco vuelve al «Asignar» de ese paralelo, con
   * «Horas que faltan» (y «De prestación») abiertas, que se pliegan al cerrar el panel.
   */
  enfocarAsignar(paralelo: string): void {
    const boton = [...this.host.nativeElement.querySelectorAll<HTMLElement>('[data-asignar]')].find(
      (b) => b.dataset['asignar'] === paralelo,
    );
    for (let d = boton?.closest('details'); d; d = d.parentElement?.closest('details'))
      d.open = true;
    boton?.focus();
  }

  protected alternarTodos(): void {
    this.verTodos.update((v) => !v);
  }

  protected alReintentar(): void {
    this.enfocar(); // el botón desaparece
    this.reintentar.emit();
  }
}
