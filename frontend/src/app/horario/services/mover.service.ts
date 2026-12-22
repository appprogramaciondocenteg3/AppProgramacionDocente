import { Objetivo } from '../utils/objetivos';
import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription, from, mergeMap, tap } from 'rxjs';
import {
  AlumnosEnComun,
  Entrada,
  Escenario,
  Falla,
  SalaLibre,
  Simulacion,
  Sugerencias,
} from '../../escenario/interfaces/escenario';
import { EscenarioService } from '../../escenario/services/escenario.service';
import { armarDestinos, claveSimulacion, comunesPorBloque } from '../utils/destinos';
import { nombreComparable } from '../utils/filtros';
import { CambiosService } from './cambios.service';
import { PanelService } from './panel.service';

type Forma = Simulacion['forma'];

/** Bloques cuyas salas se preguntan a la vez. */
const SALAS_A_LA_VEZ = 4;
/** La clase ya no está donde se veía: el horario cambió. */
const YA_NO_ESTA = new Set(['paralelo_desconocido', 'paralelo_excluido', 'sin_clase_en_bloque']);
/** La API dice que a ese bloque no se puede: es una respuesta, no un error. */
const NO_SE_PUEDE = new Set(['sin_sala_libre', 'movimiento_invalido']);

/**
 * El modo mover: la clase que se mueve, sus destinos, el elegido y sus simulaciones. Lo provee la
 * página del horario. No calcula: pregunta y junta las respuestas.
 *
 * Las simulaciones van de a una, porque el servidor calcula en un solo proceso: pedir 30 a la vez
 * haría esperar por todas antes de ver la del destino elegido, que aquí pasa adelante.
 */
@Injectable()
export class MoverService {
  readonly objetivo = signal<Objetivo>('choques');
  readonly sinChoqueInicial = signal(false);
  private readonly servicio = inject(EscenarioService);
  private readonly panel = inject(PanelService);
  private readonly cambios = inject(CambiosService);

  /** La clase que se mueve. `null` fuera del modo. */
  readonly clase = signal<Entrada | null>(null);
  readonly sugerencias = signal<Sugerencias | null>(null);
  readonly falla = signal<Falla | null>(null);
  /** Con qué otras clases comparte alumnos. No espera a las sugerencias: responde al instante. */
  readonly enComun = signal<AlumnosEnComun | null>(null);
  readonly fallaEnComun = signal(false);
  /** Quién dictaría una clase sin profesor: una hipótesis para revisar los destinos. */
  readonly supuesto = signal('');

  readonly destino = signal<number | null>(null);
  readonly forma = signal<Forma>('repartir');
  /** Desde 1. `null` mientras no se elige. */
  readonly sala = signal<number | null>(null);
  readonly acepta = signal(false);
  /** Se confirmó la excepción de la clave protegida, con su motivo opcional. */
  readonly confirmaExcepcion = signal(false);
  readonly motivo = signal('');
  /** Las disponibilidades que sí quedaron guardadas aunque mover falló. */
  readonly guardadas = signal<string[]>([]);

  private readonly salas = signal<ReadonlyMap<number, SalaLibre[]>>(new Map());
  readonly fallaSalas = signal(false);
  private readonly simulaciones = signal<ReadonlyMap<string, Simulacion>>(new Map());
  private readonly rechazados = signal<ReadonlyMap<number, Falla>>(new Map());
  readonly fallaSimular = signal<Falla | null>(null);
  /** El bloque que se simula ahora. */
  readonly simulando = signal<number | null>(null);
  /** «Verificar todos»: cuántos van y cuántos son. */
  readonly tanda = signal<{ hechos: number; total: number } | null>(null);

  /** Otra versión, o la clase ya no está: lo que se ve no es lo guardado. */
  readonly cambiado = signal(false);
  /** La API dice que la fotografía no está al día. */
  readonly vencida = signal(false);

  private cola: { bloque: number; forma: Forma; deTanda: boolean }[] = [];
  private consultas = new Subscription();
  private simulacion?: Subscription;
  /** El de `alumnos-en-comun`, aparte de `consultas`: lo corta otra clase, no otro profesor. */
  private pedidoEnComun?: Subscription;

  readonly destinos = computed(() => {
    const clase = this.clase();
    const sugerencias = this.sugerencias();
    const escenario = this.panel.escenario();
    if (!clase || !escenario) return [];
    return armarDestinos(clase, escenario.catalogo.entradas, {
      sugerencias: sugerencias ?? { version: 0, replicas: 1, externo: false, sugerencias: [] },
      salas: this.salas(),
      simulaciones: this.simulaciones(),
      rechazados: this.rechazados(),
    });
  });
  /** Las clases de cada bloque que comparten alumnos con la que se mueve, ya divididas por R. */
  readonly comunes = computed(() => {
    const enComun = this.enComun();
    const escenario = this.panel.escenario();
    return enComun && escenario ? comunesPorBloque(escenario.catalogo.entradas, enComun) : null;
  });
  readonly elegido = computed(
    () => this.destinos().find((d) => d.bloque === this.destino()) ?? null,
  );
  readonly salasLibres = computed(() => this.salas().get(this.destino() ?? -1) ?? null);
  /** La simulación del destino elegido, en la forma elegida. */
  readonly vista = computed(() => {
    const destino = this.destino();
    return destino === null
      ? null
      : (this.simulaciones().get(claveSimulacion(destino, this.forma())) ?? null);
  });

  /** Las clases que se mueven: un laboratorio en dos salas va con las dos. */
  private readonly queSeMueven = computed(() => {
    const clase = this.clase();
    return (this.panel.escenario()?.catalogo.entradas ?? []).filter(
      (e) => e.paralelo === clase?.paralelo && e.bloque === clase.bloque && !e.replica,
    );
  });
  readonly enVariasSalas = computed(() => this.queSeMueven().length > 1);
  readonly sinProfesor = computed(() =>
    this.queSeMueven().every((e) => !e.profesores.length && e.actividad !== 'AYUDANTIA'),
  );

  /** A quiénes hay que agregar el bloque elegido. El supuesto no cuenta: la clase no es suya. */
  readonly porAceptar = computed(() => {
    const tabla = this.panel.escenario()?.profesores ?? [];
    if (this.sinProfesor()) return [];
    return (this.elegido()?.avisos ?? []).map(({ profesor = '', texto }) => ({
      nombre: profesor,
      texto,
      sigla: tabla.find((p) => nombreComparable(p.nombre) === nombreComparable(profesor))?.sigla,
    }));
  });

  readonly puedeAplicar = computed(
    () =>
      this.elegido()?.tipo === 'libre' &&
      !!this.elegido()?.verificado &&
      (!this.elegido()?.excepcion || this.confirmaExcepcion()) &&
      this.sala() !== null &&
      (!this.porAceptar().length || (this.acepta() && this.porAceptar().every((p) => p.sigla))) &&
      !this.cambios.haciendo() &&
      !this.cambios.conflicto() &&
      !this.cambiado() &&
      !this.vencida() &&
      this.cambios.falla()?.codigo !== 'fotografia_desactualizada',
  );

  constructor() {
    inject(DestroyRef).onDestroy(() => {
      this.cortar();
      this.pedidoEnComun?.unsubscribe();
    });
  }

  entrar(clase: Entrada): void {
    this.cerrar();
    this.clase.set(clase);
    this.pedir();
  }

  cerrar(): void {
    this.cortar();
    this.clase.set(null);
    this.supuesto.set('');
    this.guardadas.set([]);
    this.cambiado.set(false);
    this.vencida.set(false);
    this.borrar();
    this.olvidarEnComun();
    this.soltar();
  }

  /**
   * Revisa los destinos con otro profesor. Los alumnos en común no dependen del profesor: no se
   * vuelven a pedir y las clases en rojo siguen a la vista.
   */
  suponer(profesor: string): void {
    this.supuesto.set(profesor);
    this.soltar();
    this.pedirDestinos();
  }

  /** Pide los alumnos en común, los destinos y, con ellos, las salas libres de cada bloque. */
  pedir(): void {
    if (!this.clase() || !this.panel.escenario()) return;
    this.olvidarEnComun();
    this.pedirEnComun();
    this.pedirDestinos();
  }

  /** Los destinos y, con ellos, las salas libres de cada bloque. */
  private pedirDestinos(): void {
    const clase = this.clase();
    const escenario = this.panel.escenario();
    if (!clase || !escenario) return;
    this.cortar();
    this.borrar();
    this.consultas.add(
      this.servicio
        .sugerencias(escenario.escenarioId, clase, this.supuesto() || undefined)
        .subscribe((r) => {
          if (!r.ok) return this.falla.set(this.revisar(r.falla));
          if (this.esDeOtra(r.valor.version, escenario)) return;
          this.sugerencias.set(r.valor);
          this.pedirSalas();
          // Si ya había uno elegido (al reintentar después de aceptar), se verifica de nuevo.
          const destino = this.destino();
          if (destino !== null) this.encolar(destino);
        }),
    );
  }

  /**
   * Con qué clases comparte alumnos. Va aparte de las sugerencias, que tardan: no las espera, y
   * tiene su propio pedido, que `suponer` no corta.
   */
  pedirEnComun(): void {
    const clase = this.clase();
    const escenario = this.panel.escenario();
    if (!clase || !escenario) return;
    this.pedidoEnComun?.unsubscribe();
    this.fallaEnComun.set(false);
    this.pedidoEnComun = this.servicio
      .alumnosEnComun(escenario.escenarioId, clase.paralelo)
      .subscribe((r) => {
        if (!r.ok) return this.fallaEnComun.set(true);
        if (!this.esDeOtra(r.valor.version, escenario)) this.enComun.set(r.valor);
      });
  }

  /** Corta el pedido de alumnos en común y borra la respuesta: otra clase u otra versión. */
  private olvidarEnComun(): void {
    this.pedidoEnComun?.unsubscribe();
    this.pedidoEnComun = undefined;
    this.enComun.set(null);
    this.fallaEnComun.set(false);
  }

  /** Las salas de los bloques que faltan. */
  pedirSalas(): void {
    const clase = this.clase();
    const escenario = this.panel.escenario();
    const bloques = this.destinos()
      .filter((d) => d.tipo === 'libre' && !this.salas().has(d.bloque))
      .map((d) => d.bloque);
    if (!clase || !escenario) return;
    this.fallaSalas.set(false);
    this.consultas.add(
      from(bloques)
        .pipe(
          mergeMap(
            (bloque) =>
              this.servicio
                .salasLibres(escenario.escenarioId, bloque, clase.columna, clase.est)
                .pipe(
                  tap((r) => {
                    if (!r.ok) {
                      // La planilla puede no traer todos los bloques.
                      if (NO_SE_PUEDE.has(r.falla.codigo)) this.rechazar(bloque, r.falla);
                      else this.fallaSalas.set(true);
                    } else if (!this.esDeOtra(r.valor.version, escenario)) {
                      this.salas.update((m) => new Map(m).set(bloque, r.valor.salas));
                      if (bloque === this.destino()) this.proponerSala();
                    }
                  }),
                ),
            SALAS_A_LA_VEZ,
          ),
        )
        .subscribe(),
    );
  }

  elegir(bloque: number): void {
    if (this.cambios.haciendo()) return;
    this.soltar();
    this.destino.set(bloque);
    this.proponerSala();
    this.encolar(bloque);
  }

  /** Vuelve a la lista de destinos. Lo ya verificado se conserva. */
  soltar(): void {
    this.cola = this.cola.filter((x) => x.deTanda);
    this.destino.set(null);
    this.forma.set('repartir');
    this.sala.set(null);
    this.acepta.set(false);
    this.confirmaExcepcion.set(false);
    this.motivo.set('');
    this.fallaSimular.set(null);
    this.cambios.falla.set(null);
  }

  cambiarForma(forma: Forma): void {
    this.forma.set(forma);
    this.reintentar();
  }

  /** Verifica el destino elegido, si falta. Aplicar siempre reparte a todos: esa también hace falta. */
  reintentar(): void {
    const destino = this.destino();
    if (destino !== null) this.encolar(destino);
  }

  verificarTodos(): void {
    const faltan = this.porVerificar();
    if (this.tanda() || !faltan.length) return;
    this.fallaSimular.set(null);
    this.tanda.set({ hechos: 0, total: faltan.length });
    this.cola.push(
      ...faltan.map((d) => ({ bloque: d.bloque, forma: 'repartir' as const, deTanda: true })),
    );
    this.seguir();
  }

  readonly porVerificar = computed(() =>
    this.destinos().filter((d) => d.tipo === 'libre' && !d.verificado),
  );

  /** Detiene «Verificar todos». El que se está calculando termina. */
  detener(): void {
    this.cola = this.cola.filter((x) => !x.deTanda);
    this.tanda.set(null);
  }

  /** Aplica el movimiento. `listo` recibe la simulación con la que se decidió. */
  aplicar(listo: (simulacion: Simulacion, clase: Entrada, destino: number, pasos: number) => void) {
    const clase = this.clase();
    const elegido = this.elegido();
    const sala = this.sala();
    if (!this.puedeAplicar() || !clase || !elegido?.verificado || sala === null) return;
    const simulacion = elegido.verificado;
    this.detener();
    this.guardadas.set([]);
    this.cambios.mover(
      clase,
      elegido.bloque,
      sala,
      this.porAceptar().map((p) => ({ sigla: p.sigla!, nombre: p.nombre })),
      (antes, ahora) => {
        this.cerrar();
        const pasos = ahora.edicion.porDeshacer - antes.edicion.porDeshacer;
        listo(simulacion, clase, elegido.bloque, pasos);
      },
      (nombres) => {
        // El horario ya es otro: los destinos se piden con la versión nueva.
        this.guardadas.set(nombres);
        this.clase.set(this.panel.elegida());
        this.pedir();
      },
      elegido.excepcion ? { motivo: this.motivo().trim() } : undefined,
    );
  }

  /**
   * La misma sala, si está libre. Si no, y se conoce la matrícula, la primera que la API ordena
   * (de la más justa a la más holgada), si cabe y tiene capacidad: la API cuenta como que «cabe» una
   * sala sin capacidad y la deja al final de esas. Sin matrícula no se propone, porque la primera
   * sería la más chica.
   */
  private proponerSala(): void {
    if (this.sala() !== null) return;
    const salas = this.salasLibres() ?? [];
    const [primera] = salas;
    const cabeSeguro = this.clase()?.est != null && primera?.cabe && primera.capacidad !== null;
    const propuesta = salas.find((s) => s.misma) ?? (cabeSeguro ? primera : null);
    if (propuesta) this.sala.set(propuesta.columna);
  }

  private encolar(bloque: number): void {
    this.fallaSimular.set(null);
    this.cola = this.cola.filter((x) => x.deTanda);
    const formas: Forma[] = this.forma() === 'afectados' ? ['afectados', 'repartir'] : ['repartir'];
    this.cola.unshift(...formas.map((forma) => ({ bloque, forma, deTanda: false })));
    this.seguir();
  }

  private seguir(): void {
    if (this.simulacion) return;
    const clase = this.clase();
    const escenario = this.panel.escenario();
    const pedido = this.cola.shift();
    if (!pedido || !clase || !escenario) {
      this.simulando.set(null);
      this.tanda.set(null);
      return;
    }
    const { bloque, forma, deTanda } = pedido;
    const clave = claveSimulacion(bloque, forma);
    const contar = () => {
      if (deTanda) this.tanda.update((t) => t && { ...t, hechos: t.hechos + 1 });
    };
    if (this.simulaciones().has(clave) || this.rechazados().has(bloque)) {
      contar();
      return this.seguir();
    }
    this.simulando.set(bloque);
    this.simulacion = this.servicio
      .simular(escenario.escenarioId, clase, bloque, forma, this.supuesto() || undefined)
      .subscribe((r) => {
        this.simulacion = undefined;
        if (r.ok) {
          if (this.esDeOtra(r.valor.version, escenario)) return this.cortar();
          this.simulaciones.update((m) => new Map(m).set(clave, r.valor));
        } else if (NO_SE_PUEDE.has(r.falla.codigo)) {
          this.rechazar(bloque, r.falla);
        } else {
          this.fallaSimular.set(this.revisar(r.falla));
          this.cola = [];
        }
        contar();
        this.seguir();
      });
  }

  private rechazar(bloque: number, falla: Falla): void {
    this.rechazados.update((m) => new Map(m).set(bloque, falla));
  }

  private esDeOtra(version: number, escenario: Escenario): boolean {
    if (version === escenario.version) return false;
    this.cambiado.set(true);
    return true;
  }

  private revisar(falla: Falla): Falla {
    if (YA_NO_ESTA.has(falla.codigo)) this.cambiado.set(true);
    if (falla.codigo === 'fotografia_desactualizada') this.vencida.set(true);
    return falla;
  }

  private cortar(): void {
    this.consultas.unsubscribe();
    this.consultas = new Subscription();
    this.simulacion?.unsubscribe();
    this.simulacion = undefined;
    this.cola = [];
    this.simulando.set(null);
    this.tanda.set(null);
  }

  private borrar(): void {
    this.sugerencias.set(null);
    this.falla.set(null);
    this.salas.set(new Map());
    this.fallaSalas.set(false);
    this.simulaciones.set(new Map());
    this.rechazados.set(new Map());
    this.fallaSimular.set(null);
  }
}
