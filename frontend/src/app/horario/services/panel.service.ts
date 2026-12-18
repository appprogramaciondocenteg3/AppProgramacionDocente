import { Injectable, computed, effect, inject, signal, untracked } from '@angular/core';
import { Observable } from 'rxjs';
import { Entrada, Escenario, Falla, Respuesta } from '../../escenario/interfaces/escenario';
import { EscenarioService } from '../../escenario/services/escenario.service';
import { VistaService } from './vista.service';

/** Una respuesta de la API: todavía no llega (los dos en `null`), llegó o falló. */
export interface Carga<T> {
  valor: T | null;
  falla: Falla | null;
}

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
  private readonly vista = inject(VistaService);

  readonly escenario = signal<Escenario | null>(null);
  readonly elegida = signal<Entrada | null>(null);
  /** El bloque del que se ven las salas. */
  readonly bloque = signal<number | null>(null);
  /** Con poco ancho, el diagnóstico se abre con un botón. */
  readonly hoja = signal(false);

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

  private readonly pedidoDiagnosticos = this.consultar(
    () => (this.muestra() ? this.horario() : null),
    ({ id }) => this.servicio.diagnosticos(id),
  );
  private readonly pedidoChoques = this.consultar(
    () =>
      this.muestra() === 'diagnostico' && this.escenario()?.fotografia ? this.horario() : null,
    ({ id }) => this.servicio.choques(id),
  );
  private readonly pedidoPares = this.consultar(
    () =>
      this.muestra() === 'diagnostico' && this.escenario()?.fotografia ? this.horario() : null,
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
   * fotografía no se pide: la API no acepta cambios (409 `sin_fotografia`).
   */
  private readonly pedidoOpciones = this.consultar(
    () => {
      const horario = this.horario();
      const clase = this.elegida();
      return horario && clase && this.escenario()?.fotografia ? { ...horario, clase } : null;
    },
    ({ id, clase }) => this.servicio.opcionesEdicion(id, clase!),
  );
  private readonly pedidos = [
    this.pedidoDiagnosticos,
    this.pedidoChoques,
    this.pedidoPares,
    this.pedidoLibres,
    this.pedidoOpciones,
  ];

  readonly diagnosticos = this.pedidoDiagnosticos.carga;
  /** Los de todo el horario, en alumnos simulados. */
  readonly choques = this.pedidoChoques.carga;
  /** Todos los pares con choque, en alumnos simulados. */
  readonly pares = this.pedidoPares.carga;
  readonly libres = this.pedidoLibres.carga;
  readonly opciones = this.pedidoOpciones.carga;

  /** Una respuesta trajo otra versión: el horario guardado ya no es el que se ve. */
  readonly cambiado = computed(() => this.pedidos.some((p) => p.otraVersion()));

  /** Vuelve a pedir lo que falló. */
  reintentar(): void {
    for (const pedido of this.pedidos) if (pedido.carga().falla) pedido.repetir();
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
