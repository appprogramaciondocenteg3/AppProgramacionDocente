import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable } from 'rxjs';
import { Entrada, Escenario, Falla, Respuesta } from '../../escenario/interfaces/escenario';
import { EdicionesService, Excepcion } from '../../escenario/services/ediciones.service';
import { ConflictoCambio, enviarCambio } from '../../escenario/utils/cambio';
import { PanelService } from './panel.service';

/**
 * `editar`: sala, tipo, A3 o invertir profesores, al momento; `profesor`: corregir quién dicta una
 * actividad (16i). `eliminar` y `agregar` reparten a todos, como mover.
 */
export type Accion =
  'mover' | 'agregar' | 'deshacer' | 'regenerar' | 'editar' | 'eliminar' | 'profesor';

/** Una disponibilidad que se acepta al mover. */
export interface Aceptada {
  sigla: string;
  nombre: string;
}

/**
 * Aplica los cambios del horario de a uno y deja en el panel el escenario que responde la API. Lo
 * provee la página del horario.
 */
@Injectable()
export class CambiosService {
  private readonly ediciones = inject(EdicionesService);
  private readonly panel = inject(PanelService);

  /** Lo que se está haciendo: mientras dura, no se pide otra cosa. */
  readonly haciendo = signal<Accion | null>(null);
  readonly falla = signal<(Falla & { accion: Accion }) | null>(null);
  readonly conflicto = signal<ConflictoCambio | null>(null);

  readonly porDeshacer = computed(() => this.panel.escenario()?.edicion.porDeshacer ?? 0);

  /**
   * Acepta las disponibilidades, una por una, y mueve la clase: cada pedido lleva la versión que
   * devolvió el anterior. Si uno falla, los anteriores ya quedaron guardados y `alAceptar` lo sabe.
   */
  mover(
    clase: Entrada,
    destino: number,
    sala: number,
    aceptadas: Aceptada[],
    listo: (antes: Escenario, ahora: Escenario) => void,
    alAceptar: (nombres: string[]) => void,
    excepcion?: Excepcion,
  ): void {
    const inicial = this.panel.escenario();
    if (!inicial) return;
    const paso = (base: Escenario, i: number) => {
      const falta = aceptadas[i];
      this.pedir(
        'mover',
        falta
          ? this.ediciones.disponibilidad(base, falta.sigla, destino)
          : this.ediciones.mover(base, clase, destino, sala, excepcion),
        (e) => {
          if (falta) paso(e, i + 1);
          else {
            this.poner(e);
            listo(inicial, e);
          }
        },
        () => {
          if (!i) return;
          this.poner(base);
          alAceptar(aceptadas.slice(0, i).map((a) => a.nombre));
        },
      );
    };
    if (!this.haciendo()) paso(inicial, 0);
  }

  /**
   * Una edición de la clase elegida (specs/interfaz-otras-ediciones). Si la clase cambia de sala,
   * `columna` es la de su celda nueva, para que siga elegida; al eliminarla, el detalle se cierra.
   */
  editar(
    accion: 'editar' | 'eliminar' | 'profesor',
    pedido: (e: Escenario) => Observable<Respuesta<Escenario>>,
    listo: (antes: Escenario, ahora: Escenario) => void,
    columna?: number,
  ): void {
    const base = this.panel.escenario();
    if (!base || this.haciendo()) return;
    this.pedir(accion, pedido(base), (e) => {
      this.poner(e, columna);
      listo(base, e);
    });
  }

  /** Agrega una clase (specs/interfaz-agregar). Ninguna clase queda elegida. */
  agregar(
    paralelo: string,
    actividad: string,
    destino: number,
    sala: number,
    listo: (antes: Escenario, ahora: Escenario) => void,
  ): void {
    const base = this.panel.escenario();
    if (!base || this.haciendo()) return;
    this.pedir('agregar', this.ediciones.agregar(base, paralelo, actividad, destino, sala), (e) => {
      this.poner(e);
      listo(base, e);
    });
  }

  deshacer(listo: () => void): void {
    this.simple('deshacer', (e) => this.ediciones.deshacer(e), listo);
  }

  regenerar(listo: () => void): void {
    this.simple('regenerar', (e) => this.ediciones.regenerar(e), listo);
  }

  /** Al cargar un escenario: lo que pasó con el anterior ya no importa. */
  limpiar(): void {
    this.haciendo.set(null);
    this.falla.set(null);
    this.conflicto.set(null);
  }

  private simple(
    accion: Accion,
    pedido: (e: Escenario) => Observable<Respuesta<Escenario>>,
    listo: () => void,
  ): void {
    const base = this.panel.escenario();
    if (!base || this.haciendo()) return;
    this.pedir(accion, pedido(base), (e) => {
      this.poner(e);
      listo();
    });
  }

  /**
   * El horario nuevo, con la misma clase elegida si sigue en su celda (o en `columna`, si se pasó).
   * Si cambió de sala (al deshacer un cambio de sala), la sigue cuando es la única del paralelo en
   * ese bloque.
   */
  private poner(e: Escenario, columna?: number): void {
    const antes = this.panel.elegida();
    this.panel.escenario.set(e);
    if (!antes) return;
    const mismas = e.catalogo.entradas.filter(
      (x) => x.paralelo === antes.paralelo && x.fila === antes.fila && !x.replica,
    );
    const donde = columna ?? antes.columna;
    this.panel.elegida.set(
      mismas.find((x) => x.columna === donde) ??
        (columna === undefined && mismas.length === 1 ? mismas[0] : null),
    );
  }

  /** No se cancela al salir: el servidor lo aplica igual. Si ya se ve otro escenario, no lo toca. */
  private pedir(
    accion: Accion,
    pedido: Observable<Respuesta<Escenario>>,
    bien: (e: Escenario) => void,
    mal: () => void = () => undefined,
  ): void {
    this.haciendo.set(accion);
    this.falla.set(null);
    enviarCambio(pedido, this.panel.escenario, (r) => {
      this.haciendo.set(null);
      if (r.tipo === 'bien') return bien(r.escenario);
      mal();
      if (r.tipo === 'conflicto') this.conflicto.set(r.conflicto);
      else this.falla.set({ ...r.falla, accion });
    });
  }
}
