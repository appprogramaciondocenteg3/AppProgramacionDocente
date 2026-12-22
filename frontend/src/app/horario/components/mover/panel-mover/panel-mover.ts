import { SelectorObjetivo } from '../../objetivo/objetivo';
import { cambio, ordenar } from '../../../utils/objetivos';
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
import { Destino } from '../../../utils/destinos';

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
  imports: [CifraPipe, SelectorObjetivo],
  templateUrl: './panel-mover.html',
  styleUrl: './panel-mover.css',
})
export class PanelMover {
  protected readonly mover = inject(MoverService);
  protected readonly cambios = inject(CambiosService);
  private readonly panel = inject(PanelService);

  readonly aplicado = output<Movida>();

  protected readonly nombreBloque = nombreBloque;

  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');

  protected readonly actividad = computed(() =>
    nombreActividad(this.mover.clase()!.actividad).toLowerCase(),
  );
  protected readonly ordenados = computed(() =>
    ordenar(this.mover.destinos(), this.mover.objetivo()),
  );
  protected readonly sugeridos = computed(() => this.ordenados().slice(0, SUGERIDOS));
  protected valor(d: Destino) {
    return cambio(d, this.mover.objetivo());
  }
  protected readonly resumen = computed(() => {
    const libres = this.ordenados();
    const mejores = libres.filter(
      (d) => !d.sinCupo && !d.avisos.length && !d.excepcion && (this.valor(d) ?? 0) < 0,
    );
    return {
      total: libres.length,
      verificados: libres.filter((d) => d.verificado).length,
      mejores: mejores.length,
      disponibles: libres.filter((d) => !d.avisos.length).length,
    };
  });
  protected readonly bloqueados = computed(() =>
    this.mover.destinos().filter((d) => d.tipo === 'bloqueado'),
  );

  protected readonly filas = computed(() => {
    const s = this.mover.vista();
    if (!s) return [];
    const { antes, despues } = s;
    return [
      ['Alumnos con choque', antes.alumnosConChoque, despues.alumnosConChoque, s.delta],
      // Un servidor anterior a la 13e2 no trae esta diferencia: queda vacía.
      ['Choques', antes.choques, despues.choques, s.deltaChoques ?? null],
      ['Ventanas por alumno', antes.ventanasPorAlumno, despues.ventanasPorAlumno, s.deltaVentanas],
      ['Desbalance entre paralelos', antes.desbalance, despues.desbalance, s.deltaDesbalance],
    ].map(([nombre, antes, despues, delta]) => ({
      nombre: nombre as string,
      antes: antes as number,
      despues: despues as number,
      delta: delta as number | null,
    }));
  });

  /**
   * Las salas libres del destino, en el orden de la API (R-MOV-07), con su nombre, su capacidad y
   * si cabe la matrícula. `cabe` lo decide la API: aquí no se compara.
   */
  protected readonly salas = computed(() => {
    const todas = this.panel.escenario()?.salas ?? [];
    return (this.mover.salasLibres() ?? []).map(({ columna, misma, capacidad, cabe }) => {
      const sala = todas.find((s) => s.columna === columna);
      const cupo = capacidad ?? sala?.capacidad ?? null;
      const noCabe = cabe === false;
      return {
        columna,
        capacidad: cupo,
        noCabe,
        // «(no cabe)» junto a la capacidad: al final, la lista lo corta.
        texto: [
          sala?.nombreVisible ?? `Sala ${columna}`,
          (cupo ? `capacidad ${cupo}` : 'sin capacidad en la planilla') +
            (noCabe ? ' (no cabe)' : ''),
          misma && 'la misma de ahora',
        ]
          .filter(Boolean)
          .join(' · '),
      };
    });
  });

  /** La sala elegida, para decir si cabe la matrícula (Est.) de la clase. */
  protected readonly salaElegida = computed(
    () => this.salas().find((s) => s.columna === this.mover.sala()) ?? null,
  );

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
