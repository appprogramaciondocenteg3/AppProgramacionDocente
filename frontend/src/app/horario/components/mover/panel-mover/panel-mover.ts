import {
  Component,
  ElementRef,
  afterRenderEffect,
  computed,
  inject,
  output,
  viewChild,
} from '@angular/core';
import { Entrada, Simulacion } from '../../../../escenario/interfaces/escenario';
import { CifraPipe } from '../../../../shared/pipes/cifra.pipe';
import { nombreActividad, nombreBloque } from '../../../../shared/utils/bloques';
import { CambiosService } from '../../../services/cambios.service';
import { MoverService } from '../../../services/mover.service';
import { PanelService } from '../../../services/panel.service';
import { diferencia, efecto } from '../../../utils/destinos';

/** Los destinos que se sugieren. Los demás se eligen en la semana. */
const SUGERIDOS = 4;

/** Lo que se aplicó, con la simulación con la que se decidió. */
export interface Movida {
  clase: Entrada;
  destino: number;
  simulacion: Simulacion;
  /** Cuántas veces hay que deshacer para volver atrás. */
  pasos: number;
}

/**
 * El panel derecho del modo mover: los destinos sugeridos y, con uno elegido, qué cambiaría, la sala
 * y lo que hay que aceptar. Las cifras de la simulación ya vienen divididas por las réplicas.
 *
 * Origen: PF_App.html › pintarDetalleClase (modo mover) y verificarDestino
 */
@Component({
  selector: 'app-panel-mover',
  imports: [CifraPipe],
  templateUrl: './panel-mover.html',
  styleUrl: './panel-mover.css',
})
export class PanelMover {
  protected readonly mover = inject(MoverService);
  protected readonly cambios = inject(CambiosService);
  private readonly panel = inject(PanelService);

  readonly aplicado = output<Movida>();

  protected readonly nombreBloque = nombreBloque;
  protected readonly diferencia = diferencia;
  protected readonly efecto = efecto;
  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');

  protected readonly actividad = computed(() =>
    nombreActividad(this.mover.clase()!.actividad).toLowerCase(),
  );
  protected readonly sugeridos = computed(() =>
    this.mover
      .destinos()
      .filter((d) => d.tipo === 'libre')
      .slice(0, SUGERIDOS),
  );
  protected readonly bloqueados = computed(() =>
    this.mover.destinos().filter((d) => d.tipo === 'bloqueado'),
  );

  protected readonly filas = computed(() => {
    const s = this.mover.vista();
    if (!s) return [];
    const { antes, despues } = s;
    return [
      ['Alumnos con choque', antes.alumnosConChoque, despues.alumnosConChoque, s.delta],
      // La API no trae esta diferencia.
      ['Choques', antes.choques, despues.choques, null],
      ['Ventanas por alumno', antes.ventanasPorAlumno, despues.ventanasPorAlumno, s.deltaVentanas],
      ['Desbalance entre paralelos', antes.desbalance, despues.desbalance, s.deltaDesbalance],
    ].map(([nombre, antes, despues, delta]) => ({
      nombre: nombre as string,
      antes: antes as number,
      despues: despues as number,
      delta: delta as number | null,
    }));
  });

  /** Las salas libres del destino, con su nombre y su capacidad. */
  protected readonly salas = computed(() => {
    const todas = this.panel.escenario()?.salas ?? [];
    return (this.mover.salasLibres() ?? []).map(({ columna, misma }) => {
      const sala = todas.find((s) => s.columna === columna);
      return {
        columna,
        texto: [
          sala?.nombreVisible ?? `Sala ${columna}`,
          sala?.capacidad ? `capacidad ${sala.capacidad}` : 'sin capacidad en la planilla',
          misma && 'la misma de ahora',
        ]
          .filter(Boolean)
          .join(' · '),
      };
    });
  });

  protected readonly profesores = computed(() =>
    [...(this.panel.escenario()?.profesores ?? [])].sort((a, b) =>
      a.nombre.localeCompare(b.nombre, 'es'),
    ),
  );

  constructor() {
    // Al entrar, al elegir un destino y al volver a la lista, el foco va al comienzo del panel.
    afterRenderEffect(() => {
      this.mover.clase();
      this.mover.destino();
      this.titulo().nativeElement.focus({ preventScroll: true });
      this.titulo().nativeElement.closest('.panel')?.scrollTo?.({ top: 0 });
    });
  }

  protected alElegirSala(evento: Event): void {
    this.mover.sala.set(Number((evento.target as HTMLSelectElement).value) || null);
  }

  protected alSuponer(evento: Event): void {
    this.mover.suponer((evento.target as HTMLSelectElement).value);
  }

  protected aplicar(): void {
    this.mover.aplicar((simulacion, clase, destino, pasos) =>
      this.aplicado.emit({ simulacion, clase, destino, pasos }),
    );
  }
}
