import {
  Component,
  ElementRef,
  afterRenderEffect,
  computed,
  effect,
  inject,
  input,
  output,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { tono } from '../../../shared/utils/tono';
import {
  ChoqueMallaAlumnos,
  ChoqueMallaTodos,
  Entrada,
  Escenario,
  Falla,
  RespuestaAnalisis,
} from '../../../escenario/interfaces/escenario';
import { trozos } from '../../../shared/utils/trozos';
import { Carga } from '../../services/panel.service';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { asignaturasPorParalelo, carrerasDe, nombreComparable } from '../../utils/filtros';
import {
  capacidadSala,
  nombreActividad,
  nombreBloque,
  nombreSala,
  salaConReplica,
} from '../../../shared/utils/bloques';

/** La pantalla solo pregunta por clases que tiene: si la API no las encuentra, el horario cambió. */
const CLASE_QUE_YA_NO_ESTA = new Set([
  'paralelo_desconocido',
  'paralelo_excluido',
  'clase_desconocida',
  'sin_clase_en_bloque',
]);

/** Las que dicta un profesor, en orden: la ayudantía no. Origen: PF_Todo.gs › PF_ACTIVIDADES_CON_PROFESOR */
const CON_PROFESOR = ['CATEDRA', 'TALLER', 'LABORATORIO'];
const SIN_PROFESOR = 'sin profesor en la planilla';
const TIPO_PROFESOR: Record<string, string> = { PLANTA: 'planta', AGREGADO: 'agregado' };

/**
 * El detalle de una clase, con el botón para moverla. Lo que ya se sabe se ve de inmediato; las cifras de
 * alumnos salen de `POST …/analisis`, que necesita la predicción y puede tardar. Vienen en alumnos
 * simulados: se dividen por las réplicas solo al mostrarlas.
 *
 * Origen: PF_App.html › pintarDetalleClase y htmlReparto (mover va en `mover/`; las otras ediciones: 16e)
 */
@Component({
  selector: 'app-detalle-clase',
  imports: [CifraPipe],
  templateUrl: './detalle-clase.html',
  styleUrl: './detalle-clase.css',
  host: { '(document:keydown.escape)': 'alEscapar($event)' },
})
export class DetalleClase {
  private readonly servicio = inject(EscenarioService);

  readonly escenario = input.required<Escenario>();
  readonly clase = input.required<Entrada>();
  /** El horario guardado ya no es el que se ve: no hay cifras que mostrar. */
  readonly cambiado = input(false);
  /** Un lector no genera la predicción: cambia el texto que la pide. */
  readonly editable = input.required<boolean>();
  /** Por qué no se puede mover ahora. Vacío si se puede. */
  readonly sinMover = input('');
  /** Los choques de malla de su paralelo (de `GET …/diagnosticos`). */
  readonly malla = input<ChoqueMallaTodos[]>([]);
  /** Qué hace la simulación con quienes llevan los dos de cada uno, por `a|b`. */
  readonly mallaAlumnos = input<Record<string, Carga<ChoqueMallaAlumnos>>>({});
  /** La predicción no está al día: la frase de la malla no se pide. */
  readonly vencida = input(false);
  readonly mover = output<void>();
  readonly cerrar = output<void>();
  /** Ir a otra clase: un paralelo y, si importa, su bloque. */
  readonly ir = output<{ paralelo: string; bloque?: number }>();
  /** Marcar a ese profesor y abrir la pestaña Profesores. Origen: PF_App.html › verProfesor */
  readonly verProfesor = output<string>();
  /** El horario guardado ya no es el que se ve. */
  readonly cambio = output<void>();
  /** Volver a pedir la frase de `/malla` que falló (la pide el panel). */
  readonly reintentarMallaAlumnos = output<void>();

  readonly analisis = signal<RespuestaAnalisis | null>(null);
  protected readonly falla = signal<Falla | null>(null);
  private readonly intento = signal(0);

  protected readonly nombreBloque = nombreBloque;
  protected readonly trozos = trozos;
  protected readonly clavePar = (x: { a: string; b: string }) => `${x.a}|${x.b}`;
  protected readonly bloquesDe = (x: ChoqueMallaTodos) => x.bloques.map(nombreBloque).join(', ');
  /** El otro paralelo de un choque de malla. */
  protected readonly otro = (x: ChoqueMallaTodos) => (x.a === this.clase().paralelo ? x.b : x.a);
  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');

  protected readonly datos = computed(() => {
    const { catalogo, asignaturas, salas } = this.escenario();
    const clase = this.clase();
    const sigla = asignaturasPorParalelo(catalogo).get(clase.paralelo);
    const asignatura = asignaturas.find((a) => a.asignatura === sigla);
    return {
      color: tono(sigla ?? clase.paralelo), // el mismo que en la semana
      asignatura: asignatura && {
        nombre: asignatura.nombre,
        resto: [
          asignatura.semestre && `semestre ${asignatura.semestre}`,
          carrerasDe(asignatura).join(', '),
        ]
          .filter(Boolean)
          .join(' · '),
      },
      actividad: nombreActividad(clase.actividad),
      sala: salaConReplica(catalogo.entradas, clase),
      salaDeLaGrilla: clase.pideA3 ? nombreSala(salas, clase.columna) : '',
      capacidad: capacidadSala(salas, clase),
      genesis: !clase.pideA3 && !!salas.find((s) => s.columna === clase.columna + 1)?.genesis,
      profesores: this.profesoresDelParalelo(catalogo.entradas, clase.paralelo),
    };
  });

  /** Quienes dictan alguna clase del paralelo, para «Ver en la semana», uno por profesor. */
  protected readonly nombres = computed(() => {
    const { paralelo } = this.clase();
    // Uno por profesor: dos escrituras del mismo nombre («EVA LUNA», «Eva  Luna») marcan al mismo
    // (`verProfesor` cruza por `nombreComparable`). Queda la primera (revisión de la 16j, R4).
    const porClave = new Map<string, string>();
    for (const e of this.escenario().catalogo.entradas)
      if (e.paralelo === paralelo && !e.replica)
        for (const n of e.profesores)
          if (!porClave.has(nombreComparable(n))) porClave.set(nombreComparable(n), n);
    return [...porClave.values()];
  });

  /**
   * De cada profesor del paralelo, lo que dice la planilla: planta o agregado y los bloques donde no
   * puede (`profesores[].tipo` y `noPuede` de la API). Solo los que tienen algo que decir.
   */
  protected readonly quienes = computed(() => {
    const { catalogo, profesores } = this.escenario();
    const { paralelo } = this.clase();
    const nombres = new Set(
      catalogo.entradas.filter((e) => e.paralelo === paralelo).flatMap((e) => e.profesores),
    );
    return [...nombres]
      .map((nombre) => {
        const p = profesores.find((x) => x.nombre === nombre);
        return {
          nombre,
          tipo: TIPO_PROFESOR[p?.tipo ?? ''] ?? '',
          noPuede: (p?.noPuede ?? []).map(nombreBloque),
        };
      })
      .filter((p) => p.tipo || p.noPuede.length);
  });

  /** Los bloques del paralelo, con las salas como se ven en la semana. */
  protected readonly bloques = computed(() => {
    const { entradas } = this.escenario().catalogo;
    const { paralelo } = this.clase();
    return this.analisis()?.analisis.bloquesParalelo.map((b) => ({
      ...b,
      lugar: [
        b.actividades.join(' / '),
        entradas
          .filter((e) => e.paralelo === paralelo && e.bloque === b.idBloque && !e.replica)
          .map((e) => e.salaVisible)
          .join(', '),
      ]
        .filter(Boolean)
        .join(' · '),
    }));
  });

  constructor() {
    effect((alCambiar) => {
      const { escenarioId, fotografia } = this.escenario();
      const clase = this.clase();
      this.intento();
      this.analisis.set(null);
      this.falla.set(null);
      if (!fotografia) return;
      const pedido = untracked(() =>
        this.servicio.analizar(escenarioId, clase).subscribe((r) => {
          if (r.ok && r.valor.version === this.escenario().version) this.analisis.set(r.valor);
          else if (r.ok || CLASE_QUE_YA_NO_ESTA.has(r.falla.codigo)) this.cambio.emit();
          else this.falla.set(r.falla);
        }),
      );
      // Al pasar a otra clase, la respuesta anterior ya no sirve.
      alCambiar(() => pedido.unsubscribe());
    });

    // Quien usa el teclado o un lector de pantalla llega al detalle sin recorrer toda la semana.
    afterRenderEffect(() => {
      this.clase();
      this.enfocar();
    });
  }

  /**
   * Quién dicta el paralelo, también si la clase es una ayudantía. Por actividad si no son los
   * mismos en todas o a alguna le falta. `null` si solo tiene ayudantías.
   * Origen: PF_App.html › pintarDetalleClase
   */
  private profesoresDelParalelo(entradas: Entrada[], paralelo: string) {
    const clases = entradas.filter((e) => e.paralelo === paralelo);
    const porActividad = CON_PROFESOR.map((actividad) => ({
      actividad,
      clases: clases.filter((e) => e.actividad === actividad),
    }))
      .filter((a) => a.clases.length)
      .map((a) => ({
        actividad: nombreActividad(a.actividad),
        nombres: [...new Set(a.clases.flatMap((e) => e.profesores))].join(', ') || SIN_PROFESOR,
      }));
    if (!porActividad.length) return null;
    const iguales = porActividad.every((a) => a.nombres === porActividad[0].nombres);
    return {
      varios: new Set(clases.flatMap((e) => e.profesores)).size > 1,
      texto: iguales
        ? porActividad[0].nombres
        : porActividad.map((a) => `${a.actividad}: ${a.nombres}`).join(' · '),
    };
  }

  /**
   * Esc lo cierra desde cualquier parte, menos desde la caja de buscar: ahí borra lo escrito. Si la
   * página ya usó ese Esc para salir de «Ampliar», tampoco.
   */
  protected alEscapar(evento: Event): void {
    if (evento.defaultPrevented) return;
    if (!(evento.target as Element).matches?.('input[type=search]')) this.cerrar.emit();
  }

  enfocar(): void {
    this.titulo().nativeElement.focus();
  }

  protected reintentarMalla(): void {
    this.enfocar(); // el botón desaparece
    this.reintentarMallaAlumnos.emit();
  }

  protected reintentar(): void {
    this.enfocar(); // el botón desaparece
    this.intento.update((n) => n + 1);
  }
}
