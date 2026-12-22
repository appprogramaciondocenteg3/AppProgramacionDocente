import { Injectable, computed, effect, inject, signal, untracked } from '@angular/core';
import { Observable } from 'rxjs';
import {
  ChoqueMallaAlumnos,
  ChoqueMallaTodos,
  Entrada,
  Escenario,
  Falla,
  Respuesta,
} from '../../escenario/interfaces/escenario';
import { SesionService } from '../../shared/services/sesion.service';
import { EscenarioService } from '../../escenario/services/escenario.service';
import { mallaDelParalelo } from '../utils/capas';
import { VistaService } from './vista.service';

/** Una respuesta de la API: todavía no llega (los dos en `null`), llegó o falló. */
export interface Carga<T> {
  valor: T | null;
  falla: Falla | null;
}

/** Los 409 de lo que necesita la fotografía al día. */
const SIN_PREDICCION_AL_DIA = new Set(['sin_fotografia', 'fotografia_desactualizada']);

/** De qué es una respuesta: si algo de esto cambia, hay que pedirla otra vez. */
interface Clave {
  id: string;
  version: number;
  bloque?: number;
  /** La celda de la clase elegida. */
  clase?: Entrada;
}
const igual = (x: Clave | null, y: Clave | null) =>
  x?.id === y?.id &&
  x?.version === y?.version &&
  x?.bloque === y?.bloque &&
  x?.clase?.paralelo === y?.clase?.paralelo &&
  x?.clase?.fila === y?.clase?.fila &&
  x?.clase?.columna === y?.clase?.columna;

/**
 * El panel derecho: la clase elegida y, sin ninguna, el diagnóstico del escenario o las salas de un
 * bloque, y lo que se puede editar de la clase. Lo provee la página del horario. Solo pide lo que se
 * va a ver, una vez por versión.
 */
@Injectable()
export class PanelService {
  private readonly servicio = inject(EscenarioService);
  private readonly editable = inject(SesionService).puedeEditar;
  private readonly vista = inject(VistaService);

  readonly escenario = signal<Escenario | null>(null);
  readonly elegida = signal<Entrada | null>(null);
  /** El bloque del que se ven las salas. */
  readonly bloque = signal<number | null>(null);
  /** Con poco ancho, el diagnóstico se abre con un botón. */
  readonly hoja = signal(false);
  /**
   * La predicción no está al día con el horario: lo que necesita la fotografía (los pares, la
   * malla de la clase) no se pide, porque la API respondería 409. Lo pone la página.
   */
  readonly vencida = signal(false);

  /** Qué se ve sin una clase elegida. `null` si hay una o si el panel está oculto. */
  readonly muestra = computed(() => {
    if (!this.escenario() || this.elegida()) return null;
    const ancha = this.vista.ancha();
    if (ancha && (this.vista.ampliada() || !this.vista.panel())) return null;
    if (this.bloque() !== null) return 'salas';
    return ancha || this.hoja() ? 'diagnostico' : null;
  });

  private readonly horario = computed<Clave | null>(
    () => {
      const e = this.escenario();
      return e && { id: e.escenarioId, version: e.version };
    },
    { equal: igual },
  );

  /** Siempre: la semana marca la A3 repetida y el detalle, los choques de malla de la clase. */
  private readonly pedidoDiagnosticos = this.consultar(
    () => this.horario(),
    ({ id }) => this.servicio.diagnosticos(id),
  );
  /** Para «Horas que faltan» (specs/interfaz-agregar). No necesita la predicción. */
  private readonly pedidoCandidatos = this.consultar(
    () => (this.muestra() === 'diagnostico' ? this.horario() : null),
    ({ id }) => this.servicio.candidatosAgregar(id),
  );
  private readonly pedidoChoques = this.consultar(
    () =>
      this.muestra() === 'diagnostico' && this.escenario()?.fotografia ? this.horario() : null,
    ({ id }) => this.servicio.choques(id),
  );
  private readonly pedidoPares = this.consultar(
    () =>
      this.muestra() === 'diagnostico' && this.escenario()?.fotografia && !this.vencida()
        ? this.horario()
        : null,
    ({ id }) => this.servicio.pares(id),
  );
  private readonly pedidoLibres = this.consultar(
    () => {
      const horario = this.horario();
      const bloque = this.bloque();
      return horario && bloque !== null && this.muestra() ? { ...horario, bloque } : null;
    },
    ({ id, bloque }) => this.servicio.salasLibres(id, bloque!),
  );
  /**
   * Lo que se puede editar de la clase elegida: sus salas en el bloque y si se invierte. Sin la
   * fotografía no se pide: la API no acepta cambios (409 `sin_fotografia`). A un lector no le sirve.
   */
  private readonly pedidoOpciones = this.consultar(
    () => {
      const horario = this.horario();
      const clase = this.elegida();
      return horario && clase && this.escenario()?.fotografia && this.editable()
        ? { ...horario, clase }
        : null;
    },
    ({ id, clase }) => this.servicio.opcionesEdicion(id, clase!),
  );
  /**
   * Quién dicta cada actividad, con su origen (13f): lo muestra el detalle de la clase elegida. Es de
   * todo el horario: se pide una vez por versión. No necesita la predicción.
   */
  private readonly pedidoActividades = this.consultar(
    () => (this.elegida() ? this.horario() : null),
    ({ id }) => this.servicio.profesores(id),
  );
  private readonly pedidos = [
    this.pedidoDiagnosticos,
    this.pedidoCandidatos,
    this.pedidoChoques,
    this.pedidoPares,
    this.pedidoLibres,
    this.pedidoOpciones,
    this.pedidoActividades,
  ];

  readonly diagnosticos = this.pedidoDiagnosticos.carga;
  /** A qué paralelos se les puede agregar una clase. */
  readonly candidatos = this.pedidoCandidatos.carga;
  /** Los de todo el horario, en alumnos simulados. */
  readonly choques = this.pedidoChoques.carga;
  /** Todos los pares con choque, en alumnos simulados. */
  readonly pares = this.pedidoPares.carga;
  readonly libres = this.pedidoLibres.carga;
  readonly opciones = this.pedidoOpciones.carga;
  readonly actividades = this.pedidoActividades.carga;

  /** Los choques de malla de la clase elegida (de `diagnosticos.malla`), sin alternativa primero. */
  readonly malla = computed<ChoqueMallaTodos[]>(() => {
    const clase = this.elegida();
    const d = this.diagnosticos().valor;
    return clase && d ? mallaDelParalelo(d.malla, clase.paralelo) : [];
  });
  /** Qué hace la simulación con quienes llevan los dos de cada uno, por `a|b`. */
  readonly mallaAlumnos = signal<Record<string, Carga<ChoqueMallaAlumnos>>>({});
  private readonly mallaOtraVersion = signal(false);
  private readonly intentoMalla = signal(0);
  private readonly pedidoMalla = computed(
    () => {
      const horario = this.horario();
      const pares = this.malla().map((x) => ({ a: x.a, b: x.b }));
      if (!horario || !pares.length || !this.escenario()?.fotografia || this.vencida()) return null;
      return { ...horario, pares, clave: pares.map((x) => `${x.a}|${x.b}`).join() };
    },
    {
      equal: (x, y) => x?.id === y?.id && x?.version === y?.version && x?.clave === y?.clave,
    },
  );

  /**
   * Los choques dijeron que la predicción estaba al día y los pares, de la misma versión, responden
   * que no (el 409 no trae versión): algo cambió entre los dos pedidos (revisión de la 16c4, O1).
   */
  private readonly paresContradicen = computed(() => {
    const codigo = this.pares().falla?.codigo;
    const choques = this.choques().valor;
    return !!choques && choques.replicas !== null && !!codigo && SIN_PREDICCION_AL_DIA.has(codigo);
  });

  /**
   * Una frase de `/malla` respondió 409 por la fotografía: la predicción no está al día aunque los
   * choques lo dijeran (otra pestaña la cambió entre medio; O2 de interfaz-diagnosticos-semana).
   */
  readonly mallaVencida = computed(() =>
    Object.values(this.mallaAlumnos()).some(
      (c) => !!c.falla && SIN_PREDICCION_AL_DIA.has(c.falla.codigo),
    ),
  );

  /** Una respuesta trajo otra versión: el horario guardado ya no es el que se ve. */
  readonly cambiado = computed(
    () =>
      this.pedidos.some((p) => p.otraVersion()) ||
      this.mallaOtraVersion() ||
      this.paresContradicen(),
  );

  constructor() {
    effect((alCambiar) => {
      const pedido = this.pedidoMalla();
      this.intentoMalla();
      this.mallaAlumnos.set({});
      this.mallaOtraVersion.set(false);
      if (!pedido) return;
      const consultas = untracked(() =>
        pedido.pares.map(({ a, b }) =>
          this.servicio.mallaAlumnos(pedido.id, a, b).subscribe((r) => {
            if (r.ok && r.valor.version !== pedido.version) return this.mallaOtraVersion.set(true);
            const carga = r.ok ? { valor: r.valor, falla: null } : { valor: null, falla: r.falla };
            this.mallaAlumnos.update((m) => ({ ...m, [`${a}|${b}`]: carga }));
          }),
        ),
      );
      alCambiar(() => consultas.forEach((c) => c.unsubscribe()));
    });
  }

  /** Vuelve a pedir lo que falló. */
  reintentar(): void {
    for (const pedido of this.pedidos) if (pedido.carga().falla) pedido.repetir();
    if (Object.values(this.mallaAlumnos()).some((c) => c.falla))
      this.intentoMalla.update((n) => n + 1);
  }

  private consultar<T extends { version: number }>(
    paraQue: () => Clave | null,
    pedir: (clave: Clave) => Observable<Respuesta<T>>,
  ) {
    const clave = computed(paraQue, { equal: igual });
    const ultima = signal<{ clave: Clave; respuesta: Respuesta<T> } | null>(null);
    const intento = signal(0);
    /** La última respuesta, si es de lo que se ve ahora. */
    const vigente = computed(() => {
      const u = ultima();
      return u && igual(u.clave, clave()) ? u.respuesta : null;
    });
    const otraVersion = computed(() => {
      const r = vigente();
      return !!r?.ok && r.valor.version !== clave()?.version;
    });

    effect((alCambiar) => {
      const c = clave();
      intento();
      // Al volver a abrir el panel sin cambios, sirve la respuesta que ya está.
      if (!c || untracked(vigente)?.ok) return;
      ultima.set(null);
      const pedido = untracked(() =>
        pedir(c).subscribe((respuesta) => ultima.set({ clave: c, respuesta })),
      );
      alCambiar(() => pedido.unsubscribe());
    });

    return {
      otraVersion,
      carga: computed<Carga<T>>(() => {
        const r = vigente();
        return {
          valor: r?.ok && !otraVersion() ? r.valor : null,
          falla: r && !r.ok ? r.falla : null,
        };
      }),
      repetir: () => intento.update((n) => n + 1),
    };
  }
}
