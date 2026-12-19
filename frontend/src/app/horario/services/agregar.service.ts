import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription, from, mergeMap, tap } from 'rxjs';
import {
  Candidato,
  Escenario,
  EstimacionAgregar,
  Falla,
  SalaLibre,
  SimulacionAgregar,
} from '../../escenario/interfaces/escenario';
import { EscenarioService } from '../../escenario/services/escenario.service';
import { textoPendiente } from '../../escenario/utils/cambio';
import {
  armarDestinosAgregar,
  bloquesPosibles,
  matriculaDe,
  primeraActividad,
} from '../utils/agregar';
import { CambiosService } from './cambios.service';
import { PanelService } from './panel.service';

/** Bloques cuyas salas se preguntan a la vez. */
const SALAS_A_LA_VEZ = 4;
/** El paralelo ya no se puede agregar como se veía: el horario cambió. */
const YA_NO_ESTA = new Set(['paralelo_desconocido', 'paralelo_excluido']);
/** La API dice que en ese bloque no se puede: es una respuesta, no un error. */
const NO_SE_PUEDE = new Set(['sin_sala_libre', 'movimiento_invalido', 'sala_no_disponible']);

/** Lo que se aplicó, con la simulación con la que se decidió. */
export interface Agregada {
  paralelo: string;
  destino: number;
  simulacion: SimulacionAgregar;
  /** Los pendientes nuevos, en palabras. */
  texto: string;
}

/**
 * El modo Asignar: el paralelo al que se le agrega una clase, el tipo, sus destinos y el elegido
 * (specs/interfaz-agregar). Lo provee la página del horario. No calcula: pregunta y junta las
 * respuestas, como `MoverService`.
 *
 * Las simulaciones van de a una (el servidor calcula en un solo proceso) y la del destino elegido
 * pasa adelante. Cambiar de paralelo o de tipo corta lo que está en curso: una respuesta atrasada
 * no pisa a la nueva.
 */
@Injectable()
export class AgregarService {
  private readonly servicio = inject(EscenarioService);
  private readonly panel = inject(PanelService);
  private readonly cambios = inject(CambiosService);

  /** El paralelo al que se le agrega una clase. `null` fuera del modo. */
  readonly candidato = signal<Candidato | null>(null);
  /** El tipo de la clase: `CATEDRA`, `AYUDANTIA`, `TALLER` o `LABORATORIO`. */
  readonly actividad = signal('CATEDRA');
  readonly estimacion = signal<EstimacionAgregar | null>(null);
  readonly falla = signal<Falla | null>(null);

  readonly destino = signal<number | null>(null);
  /** Desde 1. `null` mientras no se elige. */
  readonly sala = signal<number | null>(null);

  private readonly salas = signal<ReadonlyMap<number, SalaLibre[]>>(new Map());
  readonly fallaSalas = signal(false);
  /** Del tipo elegido, por bloque. */
  private readonly simulaciones = signal<ReadonlyMap<number, SimulacionAgregar>>(new Map());
  private readonly rechazados = signal<ReadonlyMap<number, Falla>>(new Map());
  readonly fallaSimular = signal<Falla | null>(null);
  /** El bloque que se simula ahora. */
  readonly simulando = signal<number | null>(null);
  /** «Verificar todos»: cuántos van y cuántos son. */
  readonly tanda = signal<{ hechos: number; total: number } | null>(null);

  /** Otra versión, o el paralelo ya no está: lo que se ve no es lo guardado. */
  readonly cambiado = signal(false);
  /** La API dice que la fotografía no está al día. */
  readonly vencida = signal(false);

  private cola: { bloque: number; deTanda: boolean }[] = [];
  private consultas = new Subscription();
  private simulacion?: Subscription;

  /** La matrícula (Est.) de una clase del paralelo en la grilla. Uno sin clases no la tiene. */
  readonly matricula = computed(() => {
    const candidato = this.candidato();
    const entradas = this.panel.escenario()?.catalogo.entradas ?? [];
    return candidato ? matriculaDe(candidato.paralelo, entradas) : null;
  });

  readonly destinos = computed(() => {
    const candidato = this.candidato();
    const escenario = this.panel.escenario();
    if (!candidato || !escenario) return [];
    return armarDestinosAgregar(candidato.paralelo, escenario.catalogo.entradas, {
      estimacion: this.estimacion(),
      salas: this.salas(),
      simulaciones: this.simulaciones(),
      rechazados: this.rechazados(),
    });
  });
  readonly elegido = computed(
    () => this.destinos().find((d) => d.bloque === this.destino()) ?? null,
  );
  readonly salasLibres = computed(() => this.salas().get(this.destino() ?? -1) ?? null);
  readonly porVerificar = computed(() =>
    this.destinos().filter((d) => d.tipo === 'libre' && !d.verificado),
  );
  /** El bloque elegido es de clave protegida: se avisa, no se bloquea (la API lo deja). */
  readonly protegido = computed(() => {
    const destino = this.destino();
    return destino !== null && !!this.panel.escenario()?.bloquesProtegidos.includes(destino);
  });

  readonly puedeAplicar = computed(
    () =>
      this.elegido()?.tipo === 'libre' &&
      !!this.elegido()?.verificado &&
      this.sala() !== null &&
      !this.cambios.haciendo() &&
      !this.cambios.conflicto() &&
      !this.cambiado() &&
      !this.vencida() &&
      this.cambios.falla()?.codigo !== 'fotografia_desactualizada',
  );

  constructor() {
    inject(DestroyRef).onDestroy(() => this.cortar());
  }

  entrar(candidato: Candidato): void {
    this.cerrar();
    this.candidato.set(candidato);
    this.actividad.set(primeraActividad(candidato));
    this.pedir();
  }

  cerrar(): void {
    this.cortar();
    this.candidato.set(null);
    this.cambiado.set(false);
    this.vencida.set(false);
    this.borrar();
    this.soltar();
  }

  /** Otro tipo: las simulaciones eran del anterior. La estimación y las salas no dependen de él. */
  cambiarActividad(actividad: string): void {
    if (actividad === this.actividad() || this.cambios.haciendo()) return;
    this.cortarSimulaciones();
    this.actividad.set(actividad);
    this.simulaciones.set(new Map());
    this.fallaSimular.set(null);
    this.cambios.falla.set(null);
    this.reintentar();
  }

  /** Pide la estimación de la semana y, con ella, las salas libres de cada bloque. */
  pedir(): void {
    const candidato = this.candidato();
    const escenario = this.panel.escenario();
    if (!candidato || !escenario) return;
    this.cortar();
    this.borrar();
    this.consultas.add(
      this.servicio.estimacionAgregar(escenario.escenarioId, candidato.paralelo).subscribe((r) => {
        if (!r.ok) return this.falla.set(this.revisar(r.falla));
        if (this.esDeOtra(r.valor.version, escenario)) return;
        this.estimacion.set(r.valor);
        this.pedirSalas();
        const destino = this.destino();
        if (destino !== null) this.encolar(destino);
      }),
    );
  }

  /** Las salas de los bloques que faltan, con la matrícula para saber si cabe. */
  pedirSalas(): void {
    const candidato = this.candidato();
    const escenario = this.panel.escenario();
    if (!candidato || !escenario) return;
    const bloques = bloquesPosibles(
      candidato.paralelo,
      escenario.catalogo.entradas,
      this.estimacion(),
    ).filter((b) => !this.salas().has(b) && !this.rechazados().has(b));
    this.fallaSalas.set(false);
    this.consultas.add(
      from(bloques)
        .pipe(
          mergeMap(
            (bloque) =>
              this.servicio
                .salasLibres(escenario.escenarioId, bloque, undefined, this.matricula())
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
    this.sala.set(null);
    this.fallaSimular.set(null);
    this.cambios.falla.set(null);
  }

  /** Verifica el destino elegido, si falta. */
  reintentar(): void {
    const destino = this.destino();
    if (destino !== null) this.encolar(destino);
  }

  verificarTodos(): void {
    const faltan = this.porVerificar();
    if (this.tanda() || !faltan.length) return;
    this.fallaSimular.set(null);
    this.tanda.set({ hechos: 0, total: faltan.length });
    this.cola.push(...faltan.map((d) => ({ bloque: d.bloque, deTanda: true })));
    this.seguir();
  }

  /** Detiene «Verificar todos». El que se está calculando termina. */
  detener(): void {
    this.cola = this.cola.filter((x) => !x.deTanda);
    this.tanda.set(null);
  }

  /** Agrega la clase. `listo` recibe lo aplicado; después se sale del modo. */
  aplicar(listo: (agregada: Agregada) => void): void {
    const candidato = this.candidato();
    const elegido = this.elegido();
    const sala = this.sala();
    if (!this.puedeAplicar() || !candidato || !elegido?.verificado || sala === null) return;
    const simulacion = elegido.verificado;
    this.detener();
    this.cambios.agregar(
      candidato.paralelo,
      this.actividad(),
      elegido.bloque,
      sala,
      (antes, ahora) => {
        this.cerrar();
        const texto = ahora.edicion.pendientes
          .slice(antes.edicion.pendientes.length)
          .map(textoPendiente)
          .join('. ');
        listo({ paralelo: candidato.paralelo, destino: elegido.bloque, simulacion, texto });
      },
    );
  }

  /**
   * Como en mover: si se conoce la matrícula, la primera que la API ordena si cabe y tiene
   * capacidad. Sin matrícula no se propone, porque la primera sería la más chica.
   */
  private proponerSala(): void {
    if (this.sala() !== null) return;
    const [primera] = this.salasLibres() ?? [];
    if (this.matricula() !== null && primera?.cabe && primera.capacidad !== null)
      this.sala.set(primera.columna);
  }

  private encolar(bloque: number): void {
    this.fallaSimular.set(null);
    this.cola = this.cola.filter((x) => x.deTanda);
    this.cola.unshift({ bloque, deTanda: false });
    this.seguir();
  }

  private seguir(): void {
    if (this.simulacion) return;
    const candidato = this.candidato();
    const escenario = this.panel.escenario();
    const pedido = this.cola.shift();
    if (!pedido || !candidato || !escenario) {
      this.simulando.set(null);
      this.tanda.set(null);
      return;
    }
    const { bloque, deTanda } = pedido;
    const contar = () => {
      if (deTanda) this.tanda.update((t) => t && { ...t, hechos: t.hechos + 1 });
    };
    if (this.simulaciones().has(bloque) || this.rechazados().has(bloque)) {
      contar();
      return this.seguir();
    }
    this.simulando.set(bloque);
    this.simulacion = this.servicio
      .simularAgregar(escenario.escenarioId, candidato.paralelo, this.actividad(), bloque)
      .subscribe((r) => {
        this.simulacion = undefined;
        if (r.ok) {
          if (this.esDeOtra(r.valor.version, escenario)) return this.cortar();
          this.simulaciones.update((m) => new Map(m).set(bloque, r.valor));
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

  /** Corta la simulación en curso y la cola; la estimación y las salas siguen. */
  private cortarSimulaciones(): void {
    this.simulacion?.unsubscribe();
    this.simulacion = undefined;
    this.cola = [];
    this.simulando.set(null);
    this.tanda.set(null);
  }

  private cortar(): void {
    this.consultas.unsubscribe();
    this.consultas = new Subscription();
    this.cortarSimulaciones();
  }

  private borrar(): void {
    this.estimacion.set(null);
    this.falla.set(null);
    this.salas.set(new Map());
    this.fallaSalas.set(false);
    this.simulaciones.set(new Map());
    this.rechazados.set(new Map());
    this.fallaSimular.set(null);
  }
}
