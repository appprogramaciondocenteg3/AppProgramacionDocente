import {
  Component,
  ElementRef,
  afterRenderEffect,
  computed,
  inject,
  input,
  linkedSignal,
  output,
  signal,
} from '@angular/core';
import { CifraPipe } from '../comun/cifra.pipe';
import { tono } from '../comun/tono';
import { Choques, Entrada, Escenario, Sala } from '../escenario/escenario';
import { ProfesorConClases, asignaturasPorParalelo, nombreComparable } from './filtros';

const DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes'];
const BLOQUES = [
  { texto: '1 - 2', horas: '08:50 – 10:00' },
  { texto: '3 - 4', horas: '10:10 – 11:20' },
  { texto: '5 - 6', horas: '11:30 – 12:40' },
  { texto: '7 - 8', horas: '12:50 – 14:00' },
  { texto: '9 - 10', horas: '15:00 – 16:10' },
  { texto: '11 - 12', horas: '16:20 – 17:30' },
  { texto: '13 - 14', horas: '17:40 – 18:50' },
];
const ACTIVIDADES: Record<string, string> = {
  CATEDRA: 'Cátedra',
  AYUDANTIA: 'Ayudantía',
  TALLER: 'Taller',
  LABORATORIO: 'Laboratorio',
};

const diaDe = (bloque: number) => Math.floor(bloque / BLOQUES.length);

/** El nombre de un bloque de la API (0 a 34): 8 → «Martes 3 - 4». */
export function nombreBloque(bloque: number): string {
  return `${DIAS[diaDe(bloque)]} ${BLOQUES[bloque % BLOQUES.length].texto}`;
}

/** «CATEDRA» → «Cátedra». Otra actividad se muestra como viene. */
export function nombreActividad(actividad: string): string {
  return ACTIVIDADES[actividad] ?? actividad;
}

/** El nombre de una sala por su columna desde 0, numerado si se repite. */
export function nombreSala(salas: Sala[], columna: number): string {
  return salas.find((s) => s.columna === columna + 1)?.nombreVisible ?? '';
}

/**
 * La sala de una clase y, si la tiene, su réplica: «IBC 2-C (+2-B)».
 * Origen: PF_App.html › pintarGrilla y salaVisible
 */
export function salaConReplica(entradas: Entrada[], clase: Entrada): string {
  const replica = entradas.find(
    (e) => e.replica && e.fila === clase.fila && e.columnaReal === clase.columna,
  );
  return clase.salaVisible + (replica ? ` (+${replica.salaVisible.replace('IBC ', '')})` : '');
}

/**
 * La semana de 7 bloques por 5 días (R-UI-01, modo normal), con las clases que se le pasan. En
 * celular se ve un día a la vez. Los textos vienen del archivo importado: van siempre interpolados.
 *
 * Origen: PF_App.html › pintarGrilla (sin los modos mover y asignar: 16d y 16e)
 */
@Component({
  selector: 'app-semana',
  imports: [CifraPipe],
  templateUrl: './semana.html',
  styleUrl: './semana.css',
  host: { '(document:keydown.escape)': 'nombreOculto.set(true)' },
})
export class Semana {
  readonly escenario = input.required<Escenario>();
  /** Las clases que se ven, sin réplicas. */
  readonly clases = input.required<Entrada[]>();
  /** Los choques entre esas clases, o `null` si no se conocen. */
  readonly choques = input<Choques | null>(null);
  /** Los profesores marcados: sus clases se destacan. */
  readonly profesores = input<ProfesorConClases[]>([]);
  readonly elegida = input<Entrada | null>(null);
  readonly elegir = output<Entrada>();

  protected readonly dias = DIAS;
  /** El día que se ve en celular: al elegir una clase, el suyo. En pantalla ancha se ven los cinco. */
  protected readonly dia = linkedSignal<Entrada | null, number>({
    source: this.elegida,
    computation: (clase, antes) => (clase ? diaDe(clase.bloque) : (antes?.value ?? 0)),
  });
  /** Esc cierra el recuadro con el nombre de la asignatura, hasta pasar a otra clase. */
  protected readonly nombreOculto = signal(false);

  private readonly elemento = inject<ElementRef<HTMLElement>>(ElementRef);

  protected readonly clasesPorDia = computed(() =>
    DIAS.map((_, d) => this.clases().filter((e) => diaDe(e.bloque) === d).length),
  );

  protected readonly filas = computed(() => {
    const { catalogo, asignaturas, bloquesProtegidos } = this.escenario();
    const asignaturaDe = asignaturasPorParalelo(catalogo);
    const nombres = new Map(asignaturas.map((a) => [a.asignatura, a.nombre]));
    const marcados = new Map(this.profesores().map((p) => [p.clave, p]));
    const choques = new Map(this.choques()?.bloques.map((b) => [b.bloque, b]));

    const porBloque = new Map<number, Entrada[]>();
    for (const e of this.clases()) {
      const clases = porBloque.get(e.bloque);
      if (clases) clases.push(e);
      else porBloque.set(e.bloque, [e]);
    }

    return BLOQUES.map((bloque, b) => ({
      ...bloque,
      celdas: DIAS.map((_, d) => {
        const id = d * BLOQUES.length + b;
        const choque = choques.get(id);
        const graves = new Set(
          choque?.malla.filter((x) => x.sinAlternativa).flatMap((x) => [x.a, x.b]),
        );
        return {
          protegido: bloquesProtegidos.includes(id),
          choque,
          grave: graves.size > 0,
          clases: (porBloque.get(id) ?? [])
            .sort((x, y) => (x.paralelo < y.paralelo ? -1 : x.paralelo > y.paralelo ? 1 : 0))
            .map((entrada) => {
              const asignatura = asignaturaDe.get(entrada.paralelo) ?? entrada.paralelo;
              return {
                entrada,
                actividad: nombreActividad(entrada.actividad),
                sala: salaConReplica(catalogo.entradas, entrada),
                // Sin nombre en las listas, el texto de la celda dice más: «RESERVADO DECANATO».
                nombre: nombres.get(asignatura) || entrada.texto,
                color: tono(asignatura),
                deMalla: graves.has(entrada.paralelo),
                profesores: entrada.profesores
                  .map((n) => marcados.get(nombreComparable(n)))
                  .filter((p) => p !== undefined)
                  .map((p) => p.sigla || p.nombre)
                  .join(' · '),
              };
            }),
        };
      }),
    }));
  });

  constructor() {
    // La clase elegida queda a la vista: bajo el detalle en celular, o lejos si se llegó por un enlace.
    afterRenderEffect(() => {
      const clase = this.elegida();
      if (clase) this.boton(clase)?.scrollIntoView?.({ block: 'nearest' });
    });
  }

  /** Pone el foco en una clase. `false` si no está a la vista. */
  enfocar(clase: Entrada): boolean {
    const boton = this.boton(clase);
    boton?.focus();
    return !!boton && document.activeElement === boton;
  }

  private boton({ fila, columna }: Entrada): HTMLElement | null {
    return this.elemento.nativeElement.querySelector(`[data-celda="${fila}-${columna}"]`);
  }
}
