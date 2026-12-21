import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  afterRenderEffect,
  computed,
  inject,
  input,
  linkedSignal,
  output,
  signal,
} from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { BotonSalas } from '../boton-salas/boton-salas';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { tono } from '../../../shared/utils/tono';
import { Choques, Entrada, Escenario } from '../../../escenario/interfaces/escenario';
import {
  BLOQUES,
  DIAS,
  capacidadSala,
  diaDe,
  nombreActividad,
  nombreBloque,
  salaConReplica,
} from '../../../shared/utils/bloques';
import { ConClase } from '../../utils/capas';
import { Comun, Destino, Verificacion } from '../../utils/destinos';
import { CeldaDestino } from '../mover/destino/destino';
import {
  ProfesorConClases,
  asignaturasPorParalelo,
  noPuedenEn,
  nombreComparable,
} from '../../utils/filtros';

/** En la vista Compacta, las clases de un bloque que se ven antes de «+N más». */
export const CLASES_POR_BLOQUE = 3;
/** Lo que mide la ficha rápida, con margen: si no cabe hacia abajo, se abre hacia arriba. */
const ALTO_FICHA = 130;

/**
 * La semana de 7 bloques por 5 días (R-UI-01), con las clases que se le pasan. En el modo mover
 * cada bloque es un destino. En celular se ve un día a la vez. Los textos vienen del archivo importado: van siempre interpolados.
 *
 * Origen: PF_App.html › pintarGrilla (sin el modo asignar: 16e)
 */
@Component({
  selector: 'app-semana',
  imports: [BotonSalas, CeldaDestino, CifraPipe, DecimalPipe],
  templateUrl: './semana.html',
  // Las marcas del bloque (A3 repetida, Génesis libres, alumnos con clase), aparte por tamaño.
  styleUrls: ['./semana.css', './marcas.css'],
  host: { '(document:keydown.escape)': 'fichaOculta.set(true)' },
})
export class Semana {
  readonly escenario = input.required<Escenario>();
  /** Las clases que se ven, sin réplicas. */
  readonly clases = input.required<Entrada[]>();
  /** Los choques entre esas clases, o `null` si no se conocen. */
  readonly choques = input<Choques | null>(null);
  /** Los profesores marcados: sus clases se destacan y los bloques donde no pueden, se rayan. */
  readonly profesores = input<ProfesorConClases[]>([]);
  readonly elegida = input<Entrada | null>(null);
  /** Todas las clases, con su nombre y su profesor. Si no, la vista Compacta. */
  readonly detallada = input(false);
  /** El bloque del que se ven las salas. */
  readonly bloqueElegido = input<number | null>(null);
  /** En el modo mover, los destinos. `null` fuera de él. */
  readonly destinos = input<Destino<Verificacion>[] | null>(null);
  /**
   * Al agregar, los bloques donde el profesor no puede van rayados, como en la app antigua
   * (`pintarGrilla`, modo asignar), y los bloqueados también dicen sus avisos. Al mover no: el
   * destino ya lo avisa.
   */
  readonly rayarNoDisponible = input(false);
  readonly destinoElegido = input<number | null>(null);
  /** El destino que se está verificando. */
  readonly simulando = input<number | null>(null);
  /**
   * En el modo mover, las clases de cada bloque que comparten alumnos con la que se mueve, se vean o
   * no. `null` mientras no se saben.
   */
  readonly comunes = input<ReadonlyMap<number, Comun[]> | null>(null);
  /** Los bloques donde más de una clase pide A3, con sus paralelos. */
  readonly a3 = input<ReadonlyMap<number, string[]>>(new Map());
  /** Salas Génesis libres por bloque, o `null` si no se muestran. */
  readonly genesis = input<ReadonlyMap<number, number> | null>(null);
  /** «Alumnos con clase», ya dividido por las réplicas, o `null` si no se muestra. */
  readonly conClase = input<ConClase | null>(null);
  readonly elegir = output<Entrada>();
  readonly elegirDestino = output<number>();
  readonly verSalas = output<number>();

  protected readonly dias = DIAS;
  /**
   * El día que se ve en celular: al elegir una clase o un bloque, el suyo. En pantalla ancha se ven
   * los cinco.
   */
  protected readonly dia = linkedSignal<{ bloque: number | null; destino: number | null }, number>({
    source: () => ({
      bloque: this.elegida()?.bloque ?? this.bloqueElegido(),
      destino: this.destinoElegido(),
    }),
    computation: ({ bloque, destino }, antes) => {
      if (destino !== null) return diaDe(destino);
      // Al soltar un destino se sigue en su día, para probar otro de ahí.
      const sigue = antes?.source.destino != null && this.destinos();
      return bloque !== null && !sigue ? diaDe(bloque) : (antes?.value ?? 0);
    },
  });
  /** Esc cierra la ficha rápida, hasta pasar a otra clase. */
  protected readonly fichaOculta = signal(false);
  protected readonly fichaHaciaArriba = signal(false);

  private readonly elemento = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly inyector = inject(Injector);

  /** Las clases de cada bloque, en el orden en que se ven. */
  private readonly porBloque = computed(() => {
    const porBloque = new Map<number, Entrada[]>();
    for (const e of this.clases()) {
      const clases = porBloque.get(e.bloque);
      if (clases) clases.push(e);
      else porBloque.set(e.bloque, [e]);
    }
    for (const clases of porBloque.values()) {
      clases.sort((x, y) => (x.paralelo < y.paralelo ? -1 : x.paralelo > y.paralelo ? 1 : 0));
    }
    return porBloque;
  });

  /** Los bloques con «+N más» abierto. El de la clase elegida se abre solo si ella no se vería. */
  private readonly abiertos = linkedSignal<
    { elegida: Entrada | null; porBloque: Map<number, Entrada[]> },
    ReadonlySet<number>
  >({
    source: () => ({ elegida: this.elegida(), porBloque: this.porBloque() }),
    computation: ({ elegida, porBloque }, antes) => {
      const abiertos = antes?.value ?? new Set<number>();
      if (!elegida) return abiertos;
      const lugar = porBloque.get(elegida.bloque)?.indexOf(elegida) ?? -1;
      return lugar < CLASES_POR_BLOQUE ? abiertos : new Set([...abiertos, elegida.bloque]);
    },
  });

  protected readonly clasesPorDia = computed(() =>
    DIAS.map((_, d) => this.clases().filter((e) => diaDe(e.bloque) === d).length),
  );

  /**
   * El destino de cada bloque, las clases que comparten alumnos con la que se mueve (aunque el
   * filtro no las muestre) y los demás paralelos que se ven ahí.
   */
  protected readonly porDestino = computed(() => {
    const destinos = this.destinos();
    if (!destinos) return null;
    const porBloque = new Map(destinos.map((d) => [d.bloque, d]));
    const comunes = this.comunes();
    return Array.from({ length: DIAS.length * BLOQUES.length }, (_, bloque) => {
      const enComun = comunes?.get(bloque) ?? [];
      const rojos = new Set(enComun.map((c) => c.paralelo));
      const visibles = (this.porBloque().get(bloque) ?? []).map((e) => e.paralelo);
      return {
        destino: porBloque.get(bloque) ?? null,
        comunes: enComun,
        paralelos: [...new Set(visibles)].filter((p) => !rojos.has(p)),
      };
    });
  });

  protected readonly noPuedeEnDestino = computed(
    () =>
      new Set(
        this.rayarNoDisponible()
          ? (this.destinos() ?? [])
              .filter((d) => d.avisos.some((a) => a.codigo === 'no_disponible'))
              .map((d) => d.bloque)
          : [],
      ),
  );

  protected readonly filas = computed(() => {
    const { catalogo, asignaturas, bloquesProtegidos, salas } = this.escenario();
    const asignaturaDe = asignaturasPorParalelo(catalogo);
    const nombres = new Map(asignaturas.map((a) => [a.asignatura, a.nombre]));
    const marcados = new Map(this.profesores().map((p) => [p.clave, p]));
    const choques = new Map(this.choques()?.bloques.map((b) => [b.bloque, b]));
    const genesis = this.genesis();
    const conClase = this.conClase();

    return BLOQUES.map((bloque, b) => ({
      ...bloque,
      celdas: DIAS.map((_, d) => {
        const id = d * BLOQUES.length + b;
        const choque = choques.get(id);
        const graves = new Set(
          choque?.malla.filter((x) => x.sinAlternativa).flatMap((x) => [x.a, x.b]),
        );
        const todas = this.porBloque().get(id) ?? [];
        const sobran = this.detallada() ? 0 : Math.max(0, todas.length - CLASES_POR_BLOQUE);
        const abierto = this.abiertos().has(id);
        return {
          id,
          nombre: nombreBloque(id),
          sobran,
          abierto,
          protegido: bloquesProtegidos.includes(id),
          noPueden: noPuedenEn(id, this.profesores()),
          a3: this.a3().get(id) ?? [],
          genesis: genesis && (genesis.get(id) ?? 0),
          conClase: conClase && {
            total: conClase.total,
            ...(conClase.porBloque.get(id) ?? { alumnos: 0, parte: 0 }),
          },
          choque,
          grave: graves.size > 0,
          clases: (sobran && !abierto ? todas.slice(0, CLASES_POR_BLOQUE) : todas).map(
            (entrada) => {
              const asignatura = asignaturaDe.get(entrada.paralelo) ?? entrada.paralelo;
              return {
                entrada,
                dictan: entrada.profesores.join(', '),
                capacidad: capacidadSala(salas, entrada),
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
            },
          ),
        };
      }),
    }));
  });

  constructor() {
    // La clase elegida queda a la vista: bajo el detalle en celular, o lejos si se llegó por un enlace.
    afterRenderEffect(() => {
      const clase = this.elegida();
      const bloque = this.bloqueElegido();
      const destino = this.destinoElegido();
      if (destino !== null) {
        this.botonDestino(destino)?.scrollIntoView?.({ block: 'nearest' });
        return;
      }
      const boton = clase ? this.boton(clase) : bloque !== null ? this.botonSalas(bloque) : null;
      boton?.scrollIntoView?.({ block: 'nearest' });
    });
  }

  /** La ficha rápida vuelve a salir al pasar a otra clase, hacia donde quepa. */
  protected alSenalar(evento: Event): void {
    this.fichaOculta.set(false);
    const clase = (evento.target as Element).closest('.clase');
    if (!clase) return;
    this.fichaHaciaArriba.set(clase.getBoundingClientRect().top + ALTO_FICHA > innerHeight);
  }

  /** «+N más» y «Ver menos». Al abrir, el foco pasa a la primera que aparece: está antes del botón. */
  protected alternarBloque(bloque: number): void {
    const abrir = !this.abiertos().has(bloque);
    const abiertos = new Set(this.abiertos());
    if (abrir) abiertos.add(bloque);
    else abiertos.delete(bloque);
    this.abiertos.set(abiertos);
    const primera = this.porBloque().get(bloque)?.[CLASES_POR_BLOQUE];
    if (abrir && primera) {
      afterNextRender(() => this.enfocar(primera), { injector: this.inyector });
    }
  }

  /** Pone el foco en una clase o, si está escondida, en el «+N más» de su bloque. `false` si no hay dónde. */
  enfocar(clase: Entrada): boolean {
    const boton =
      this.boton(clase) ??
      this.elemento.nativeElement.querySelector<HTMLElement>(`[data-bloque="${clase.bloque}"]`);
    boton?.focus();
    return !!boton && document.activeElement === boton;
  }

  /** Pone el foco en el botón «Salas» de un bloque. */
  enfocarSalas(bloque: number): void {
    this.botonSalas(bloque)?.focus();
  }

  private botonDestino(bloque: number): HTMLElement | null {
    return this.elemento.nativeElement.querySelector(`[data-destino="${bloque}"]`);
  }

  private botonSalas(bloque: number): HTMLElement | null {
    return this.elemento.nativeElement.querySelector(`[data-salas="${bloque}"]`);
  }

  private boton({ fila, columna }: Entrada): HTMLElement | null {
    return this.elemento.nativeElement.querySelector(`[data-celda="${fila}-${columna}"]`);
  }
}
