import { Injectable, computed, effect, inject, signal, untracked } from '@angular/core';
import { Subscription } from 'rxjs';
import { AlumnosConClase, Falla, GenesisLibres } from '../../escenario/interfaces/escenario';
import { EscenarioService } from '../../escenario/services/escenario.service';
import { ConClase, conClaseEnAlumnos, genesisPorBloque } from '../utils/capas';
import { PanelService } from './panel.service';
import { VistaService } from './vista.service';

/** Lo que se espera sin cambios en las asignaturas antes de pedir «Alumnos con clase». */
export const ESPERA_CON_CLASE = 300;

/** Por qué «Alumnos con clase» no se ve, o que se está pidiendo. */
export type EstadoConClase =
  'apagado' | 'sin-prediccion' | 'vencida' | 'sin-asignaturas' | 'cargando' | 'listo' | 'falla';

/**
 * Las dos casillas de la semana (specs/interfaz-diagnosticos-semana): «Génesis libres» y «Alumnos
 * con clase». Pide a la API solo con la casilla marcada, una vez por versión y, la segunda, por
 * asignaturas. Lo provee la página del horario.
 * Origen: PF_App.html › pintarGrilla (`vista.verGenesis`, `vista.verOcupados`) y alumnosConClase
 */
@Injectable()
export class CapasService {
  private readonly servicio = inject(EscenarioService);
  private readonly vista = inject(VistaService);
  private readonly panel = inject(PanelService);

  /** Las asignaturas de «Alumnos con clase»: las marcadas o las de la combinación. Las pone la página. */
  readonly asignaturas = signal<readonly string[]>([]);

  private readonly genesisRespuesta = signal<GenesisLibres | null>(null);
  readonly fallaGenesis = signal<Falla | null>(null);
  private readonly conClaseRespuesta = signal<AlumnosConClase | null>(null);
  readonly fallaConClase = signal<Falla | null>(null);
  /** Una respuesta trajo otra versión: el horario guardado ya no es el que se ve. */
  readonly cambiado = signal(false);
  private readonly intento = signal(0);

  /** Salas Génesis libres por bloque, o `null` sin la casilla o mientras llegan. */
  readonly genesis = computed(() => {
    const r = this.genesisRespuesta();
    return this.vista.genesis() && r ? genesisPorBloque(r) : null;
  });

  private readonly pedidoGenesis = computed(
    () => {
      const e = this.panel.escenario();
      return this.vista.genesis() && e ? { id: e.escenarioId, version: e.version } : null;
    },
    { equal: (a, b) => a?.id === b?.id && a?.version === b?.version },
  );

  private readonly pedidoConClase = computed(
    () => {
      const e = this.panel.escenario();
      const asignaturas = [...this.asignaturas()].sort();
      if (!this.vista.conClase() || !e?.fotografia || this.panel.vencida() || !asignaturas.length)
        return null;
      return { id: e.escenarioId, version: e.version, asignaturas, clave: asignaturas.join() };
    },
    {
      equal: (a, b) => a?.id === b?.id && a?.version === b?.version && a?.clave === b?.clave,
    },
  );

  /** «Alumnos con clase» ya dividido por las réplicas, o `null` sin datos. */
  readonly conClase = computed<ConClase | null>(() => {
    const r = this.conClaseRespuesta();
    return this.pedidoConClase() && r ? conClaseEnAlumnos(r) : null;
  });

  readonly estadoConClase = computed<EstadoConClase>(() => {
    const e = this.panel.escenario();
    if (!this.vista.conClase()) return 'apagado';
    if (!e?.fotografia) return 'sin-prediccion';
    if (this.panel.vencida()) return 'vencida';
    if (!this.asignaturas().length) return 'sin-asignaturas';
    if (this.fallaConClase()) return 'falla';
    return this.conClase() ? 'listo' : 'cargando';
  });

  constructor() {
    effect((alCambiar) => {
      const pedido = this.pedidoGenesis();
      this.intento();
      this.genesisRespuesta.set(null);
      this.fallaGenesis.set(null);
      if (!pedido) return;
      const consulta = untracked(() =>
        this.servicio.genesisLibres(pedido.id).subscribe((r) => {
          if (r.ok && r.valor.version === pedido.version) this.genesisRespuesta.set(r.valor);
          else if (r.ok) this.cambiado.set(true);
          else this.fallaGenesis.set(r.falla);
        }),
      );
      alCambiar(() => consulta.unsubscribe());
    });

    effect((alCambiar) => {
      const pedido = this.pedidoConClase();
      this.intento();
      this.conClaseRespuesta.set(null);
      this.fallaConClase.set(null);
      if (!pedido) return;
      let consulta: Subscription | undefined;
      const espera = setTimeout(() => {
        consulta = this.servicio.alumnosConClase(pedido.id, pedido.asignaturas).subscribe((r) => {
          if (r.ok && r.valor.version === pedido.version) this.conClaseRespuesta.set(r.valor);
          else if (r.ok) this.cambiado.set(true);
          else this.fallaConClase.set(r.falla);
        });
      }, ESPERA_CON_CLASE);
      alCambiar(() => {
        clearTimeout(espera);
        consulta?.unsubscribe();
      });
    });
  }

  /** Vuelve a pedir lo que falló. */
  reintentar(): void {
    this.intento.update((n) => n + 1);
  }

  /** Al cargar el escenario de nuevo. */
  limpiar(): void {
    this.cambiado.set(false);
  }
}
