import {
  Component,
  ElementRef,
  afterRenderEffect,
  computed,
  inject,
  output,
  viewChild,
} from '@angular/core';
import { CifraPipe } from '../../../../shared/pipes/cifra.pipe';
import { nombreActividad, nombreBloque } from '../../../../shared/utils/bloques';
import { Agregada, AgregarService } from '../../../services/agregar.service';
import { CambiosService } from '../../../services/cambios.service';
import { PanelService } from '../../../services/panel.service';
import { ACTIVIDADES } from '../../../utils/agregar';
import { diferencia, efecto } from '../../../utils/destinos';

/** Los destinos que se sugieren. Los demás se eligen en la semana. */
const SUGERIDOS = 4;

/**
 * El panel derecho del modo Asignar: el tipo de clase, los destinos sugeridos y, con uno elegido, qué
 * cambiaría y la sala (specs/interfaz-agregar). Las cifras de la API ya vienen divididas por R.
 *
 * Origen: PF_App.html › pintarDetalleAsig
 */
@Component({
  selector: 'app-panel-agregar',
  imports: [CifraPipe],
  templateUrl: './panel-agregar.html',
  styleUrl: './panel-agregar.css',
})
export class PanelAgregar {
  protected readonly agregar = inject(AgregarService);
  protected readonly cambios = inject(CambiosService);
  private readonly panel = inject(PanelService);

  readonly aplicado = output<Agregada>();

  protected readonly nombreBloque = nombreBloque;
  protected readonly diferencia = diferencia;
  protected readonly efecto = efecto;
  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');

  protected readonly candidato = computed(() => this.agregar.candidato()!);
  protected readonly nombre = computed(
    () =>
      this.panel.escenario()?.asignaturas.find((a) => a.asignatura === this.candidato().asignatura)
        ?.nombre ?? '',
  );
  protected readonly actividad = computed(() =>
    nombreActividad(this.agregar.actividad()).toLowerCase(),
  );
  /** Los cuatro tipos, con lo que falta de cada uno según MALLAS. */
  protected readonly tipos = computed(() =>
    ACTIVIDADES.map((tipo) => ({
      tipo,
      nombre: nombreActividad(tipo),
      faltan: this.candidato().faltan[tipo] ?? 0,
    })),
  );
  protected readonly faltan = computed(() => this.tipos().filter((t) => t.faltan > 0));

  /**
   * Los primeros bloques libres por la estimación, de menor a mayor (en empate, por bloque), con los
   * que avisan que ninguna sala alcanza al final. Solo se ordena para mostrar (SPEC, propuesta 4).
   */
  protected readonly sugeridos = computed(() => {
    const libres = this.agregar
      .destinos()
      .filter((d) => d.tipo === 'libre' && !d.sinEstimar && d.libres !== null)
      .sort((a, b) => Number(a.sinCupo) - Number(b.sinCupo) || a.estimado - b.estimado);
    return libres.slice(0, SUGERIDOS);
  });
  protected readonly leyendoSalas = computed(() =>
    this.agregar.destinos().some((d) => d.tipo === 'libre' && d.libres === null),
  );
  protected readonly bloqueados = computed(() =>
    this.agregar.destinos().filter((d) => d.tipo === 'bloqueado'),
  );

  protected readonly filas = computed(() => {
    const s = this.agregar.elegido()?.verificado;
    if (!s) return [];
    const { antes, despues } = s;
    return [
      ['Alumnos con choque', antes.alumnosConChoque, despues.alumnosConChoque, s.delta],
      // `agregar/simular` no trae la diferencia de choques (SPEC, pedido 2).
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

  /** Las salas libres del destino, en el orden de la API (R-MOV-07). `cabe` lo decide la API. */
  protected readonly salas = computed(() => {
    const todas = this.panel.escenario()?.salas ?? [];
    return (this.agregar.salasLibres() ?? []).map(({ columna, capacidad, cabe, genesis }) => {
      const sala = todas.find((s) => s.columna === columna);
      const cupo = capacidad ?? sala?.capacidad ?? null;
      const noCabe = cabe === false;
      return {
        columna,
        capacidad: cupo,
        noCabe,
        texto: [
          sala?.nombreVisible ?? `Sala ${columna}`,
          (cupo ? `capacidad ${cupo}` : 'sin capacidad en la planilla') +
            (noCabe ? ' (no cabe)' : ''),
          genesis && 'Génesis',
        ]
          .filter(Boolean)
          .join(' · '),
      };
    });
  });
  protected readonly salaElegida = computed(
    () => this.salas().find((s) => s.columna === this.agregar.sala()) ?? null,
  );

  constructor() {
    // Al entrar, al elegir un destino y al volver a la lista, el foco va al comienzo del panel.
    afterRenderEffect(() => {
      this.agregar.candidato();
      this.agregar.destino();
      this.titulo().nativeElement.focus({ preventScroll: true });
      this.titulo().nativeElement.closest('.panel')?.scrollTo?.({ top: 0 });
    });
  }

  protected alElegirTipo(evento: Event): void {
    this.agregar.cambiarActividad((evento.target as HTMLSelectElement).value);
  }

  protected alElegirSala(evento: Event): void {
    this.agregar.sala.set(Number((evento.target as HTMLSelectElement).value) || null);
  }

  protected aplicar(): void {
    this.agregar.aplicar((agregada) => this.aplicado.emit(agregada));
  }
}
