import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable } from 'rxjs';
import { Entrada, Escenario, Falla, Respuesta } from '../../escenario/interfaces/escenario';
import { EdicionesService } from '../../escenario/services/ediciones.service';
import { PanelService } from './panel.service';

export type Accion = 'mover' | 'deshacer' | 'regenerar';

/** Por qué hay que cargar el horario de nuevo: lo cambió otra persona, o se perdió la respuesta. */
export type Conflicto = 'version' | 'incierto';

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
  readonly conflicto = signal<Conflicto | null>(null);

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
  ): void {
    const inicial = this.panel.escenario();
    if (!inicial) return;
    const paso = (base: Escenario, i: number) => {
      const falta = aceptadas[i];
      this.pedir(
        'mover',
        falta
          ? this.ediciones.disponibilidad(base, falta.sigla, destino)
          : this.ediciones.mover(base, clase, destino, sala),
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

  /** El horario nuevo, con la misma clase elegida si sigue en su celda. */
  private poner(e: Escenario): void {
    const antes = this.panel.elegida();
    this.panel.escenario.set(e);
    this.panel.elegida.set(
      (antes &&
        e.catalogo.entradas.find(
          (x) =>
            x.paralelo === antes.paralelo && x.fila === antes.fila && x.columna === antes.columna,
        )) ??
        null,
    );
  }

  /** No se cancela al salir: el servidor lo aplica igual. Si ya se ve otro escenario, no lo toca. */
  private pedir(
    accion: Accion,
    pedido: Observable<Respuesta<Escenario>>,
    bien: (e: Escenario) => void,
    mal: () => void = () => undefined,
  ): void {
    const de = this.panel.escenario();
    this.haciendo.set(accion);
    this.falla.set(null);
    pedido.subscribe((r) => {
      if (this.panel.escenario() !== de) return;
      this.haciendo.set(null);
      if (r.ok) return bien(r.valor);
      mal();
      if (r.falla.codigo === 'version_desactualizada') this.conflicto.set('version');
      else if (!r.falla.codigo) this.conflicto.set('incierto');
      else this.falla.set({ ...r.falla, accion });
    });
  }
}
