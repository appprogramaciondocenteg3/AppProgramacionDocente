import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';
import { Choques, Entrada, Escenario, Falla } from '../../../escenario/interfaces/escenario';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { ListaAvisos } from '../../../shared/components/lista-avisos/lista-avisos';
import { BarraSemana } from '../../components/barra-semana/barra-semana';
import { BarraCifras } from '../../components/barra-cifras/barra-cifras';
import { DetalleClase } from '../../components/detalle-clase/detalle-clase';
import {
  Filtros,
  SIN_FILTROS,
  alternar,
  asignaturasPorParalelo,
  carrerasDisponibles,
  clasesVisibles,
  compararSemestres,
  filtrosIniciales,
  profesoresConClases,
} from '../../utils/filtros';
import { PanelDiagnostico } from '../../components/panel-diagnostico/panel-diagnostico';
import { SalasBloque } from '../../components/salas-bloque/salas-bloque';
import { ListaLateral } from '../../components/lista-lateral/lista-lateral';
import { Semana } from '../../components/semana/semana';
import { PanelService } from '../../services/panel.service';
import { VistaService } from '../../services/vista.service';
import { nombreBloque, nombreSala } from '../../utils/bloques';

/** Lo que se espera sin cambios en lo visible antes de pedir sus choques. */
export const ESPERA_CHOQUES = 300;

/**
 * Pantalla `/horario?escenario=<id>`: las cifras, la lista para elegir qué se ve, la semana y, a la
 * derecha, el detalle de una clase, el diagnóstico del escenario o las salas de un bloque
 * (specs/interfaz-semana, specs/interfaz-lista-detalle y specs/interfaz-panel-diagnostico).
 */
@Component({
  selector: 'app-horario',
  imports: [
    BarraCifras,
    BarraSemana,
    DetalleClase,
    ListaAvisos,
    ListaLateral,
    PanelDiagnostico,
    RouterLink,
    SalasBloque,
    Semana,
  ],
  providers: [PanelService, VistaService],
  templateUrl: './horario-page.html',
  styleUrl: './horario-page.css',
  // Se registra antes que el del detalle, que está dentro: por eso este Esc va primero.
  host: { '(document:keydown.escape)': 'alEscapar($event)' },
})
export class HorarioPage {
  private readonly servicio = inject(EscenarioService);
  private readonly inyector = inject(Injector);
  protected readonly vista = inject(VistaService);
  protected readonly panel = inject(PanelService);

  /** El id, desde la dirección (`withComponentInputBinding`). */
  readonly escenario = input<string>();

  protected readonly datos = this.panel.escenario;
  protected readonly fallaAlLeer = signal<Falla | null>(null);
  protected readonly generando = signal(false);
  protected readonly fallaAlGenerar = signal<Falla | null>(null);

  protected readonly filtros = signal<Filtros>(SIN_FILTROS);
  /** El escenario de esos filtros: al cargarlo de nuevo se conservan. */
  private filtrosDe?: string;
  /** Con poco ancho, la lista parte plegada. */
  protected readonly listaAbierta = signal(false);

  protected readonly elegida = this.panel.elegida;
  /** Las clases de lo marcado en la lista. */
  private readonly marcadas = computed(() => {
    const datos = this.datos();
    return datos ? clasesVisibles(datos.catalogo, this.filtros()) : [];
  });
  /** Las de la semana: también las del paralelo elegido, aunque no pase los filtros. */
  protected readonly visibles = computed(() => {
    const datos = this.datos();
    return datos ? clasesVisibles(datos.catalogo, this.filtros(), this.elegida()?.paralelo) : [];
  });
  protected readonly profesores = computed(() => {
    const datos = this.datos();
    const marcados = this.filtros().profesores;
    return datos ? profesoresConClases(datos).filter((p) => marcados.has(p.clave)) : [];
  });
  /** Qué se ve, en palabras. Origen: PF_App.html › descripcionVista */
  protected readonly descripcion = computed(() => {
    const datos = this.datos();
    if (!datos) return '';
    const { asignaturas, semestres, carreras, tipos, salas } = this.filtros();
    const n = datos.asignaturas.filter((a) => asignaturas.has(a.asignatura)).length;
    const sems = [...semestres].sort(compararSemestres);
    const deSalas = datos.salas
      .filter((s) => salas.has(s.columna - 1))
      .map((s) => s.nombreVisible)
      .concat(salas.has('A3') ? ['A3★'] : []);
    return [
      n &&
        carreras.size &&
        carrerasDisponibles(datos)
          .filter((c) => carreras.has(c))
          .join(', '),
      n && tipos.has('PROPIA') && 'propias',
      n && tipos.has('PRESTACION') && 'prestación',
      n && tipos.has('OTRAS') && 'a otras escuelas',
      n && sems.length && `${sems.length === 1 ? 'semestre' : 'semestres'} ${sems.join(', ')}`,
      n ? `${n} ${n === 1 ? 'asignatura' : 'asignaturas'}` : 'ninguna asignatura',
      this.profesores().length &&
        `clases de ${this.profesores()
          .map((p) => p.nombre)
          .join(', ')}`,
      deSalas.length && `salas: ${deSalas.join(', ')}`,
      this.visibles().length > this.marcadas().length && `además, ${this.elegida()!.paralelo}`,
    ]
      .filter(Boolean)
      .join(' · ');
  });

  /** Los choques de las clases visibles, o `null` mientras no se conocen. */
  protected readonly choques = signal<Choques | null>(null);
  protected readonly pidiendoChoques = signal(false);
  protected readonly fallaChoques = signal<Falla | null>(null);
  private readonly intentoChoques = signal(0);
  /** Cambia solo si cambian las clases visibles o el horario: otro filtro con lo mismo no pide nada. */
  private readonly pedidoChoques = computed(
    () => {
      const datos = this.datos();
      const clases = this.visibles();
      if (!datos || !clases.length) return null;
      const clave = clases.map((e) => `${e.fila}-${e.columna}`).join();
      return { id: datos.escenarioId, version: datos.version, clases, clave };
    },
    {
      equal: (a, b) => a?.id === b?.id && a?.version === b?.version && a?.clave === b?.clave,
    },
  );

  /**
   * La API avisó, con los últimos choques, que la predicción no es la del horario: hay que generarla
   * otra vez. Se recuerda mientras llegan los de otras clases.
   */
  protected readonly prediccionVencida = signal(false);

  /** Otra persona cambió el horario o su predicción: lo que se ve ya no es lo guardado. */
  protected readonly cambiado = signal(false);

  /** Las celdas que no están en la semana, por la lista del semestre donde faltan. */
  protected readonly excluidas = computed(() => {
    const datos = this.datos();
    if (!datos) return [];
    const celdas = (motivo: string) =>
      datos.catalogo.excluidas
        .filter((x) => x.motivo === motivo)
        .map((x) => ({
          texto: x.texto,
          lugar: [nombreBloque(x.bloque), nombreSala(datos.salas, x.columna)]
            .filter(Boolean)
            .join(', '),
        }));
    return [
      {
        titulo: 'La asignatura no está en la lista del semestre. Aquí quedan las salas reservadas.',
        celdas: celdas('asignatura'),
      },
      { titulo: 'El paralelo no está en CursosYProfes.', celdas: celdas('paralelo') },
    ].filter((g) => g.celdas.length);
  });

  /** Lo que informó la importación: sin esto, la semana se vería incompleta sin decirlo. */
  protected readonly importacion = computed(() => {
    const informe = this.datos()?.informe;
    const avisos = informe ? [...informe.errores, ...informe.avisos] : [];
    return { avisos, sinCargar: avisos.filter((a) => a.nivel.startsWith('salto_')).length };
  });

  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');
  private readonly semana = viewChild(Semana);
  private readonly detalle = viewChild(DetalleClase);
  private readonly diagnostico = viewChild(PanelDiagnostico);
  private readonly salas = viewChild(SalasBloque);
  private readonly botonDiagnostico = viewChild<ElementRef<HTMLElement>>('botonDiagnostico');
  private readonly cifras = viewChild<ElementRef<HTMLElement>>('cifras');
  private readonly botonGenerar = viewChild<ElementRef<HTMLElement>>('botonGenerar');

  private readonly intento = signal(0);
  private prediccion?: Subscription;

  constructor() {
    effect((alCambiar) => {
      const id = this.escenario();
      this.intento();
      const lectura = untracked(() => this.leer(id));
      // Al cambiar de escenario o salir, una respuesta atrasada no debe pisar la pantalla.
      alCambiar(() => {
        lectura?.unsubscribe();
        this.prediccion?.unsubscribe();
      });
    });

    effect((alCambiar) => {
      const pedido = this.pedidoChoques();
      this.intentoChoques();
      // Las cifras anteriores son de otras clases: se borran antes de pedir las nuevas.
      this.choques.set(null);
      this.fallaChoques.set(null);
      this.pidiendoChoques.set(!!pedido);
      if (!pedido) return;
      let consulta: Subscription | undefined;
      const espera = setTimeout(() => {
        consulta = this.servicio.choques(pedido.id, pedido.clases).subscribe((r) => {
          this.pidiendoChoques.set(false);
          if (r.ok && r.valor.version === pedido.version) {
            this.choques.set(r.valor);
            this.prediccionVencida.set(r.valor.replicas === null);
          } else if (r.ok || r.falla.codigo === 'clase_desconocida') this.cambiado.set(true);
          else this.fallaChoques.set(r.falla);
        });
      }, ESPERA_CHOQUES);
      alCambiar(() => {
        clearTimeout(espera);
        consulta?.unsubscribe();
      });
    });

    // Lo que el panel derecho supo del horario vale también para el resto de la página.
    effect(() => {
      if (this.panel.cambiado()) this.cambiado.set(true);
      const choques = this.panel.choques().valor;
      if (choques) this.prediccionVencida.set(choques.replicas === null);
    });
  }

  protected cargarDeNuevo(): void {
    this.titulo().nativeElement.focus(); // el botón desaparece: que no se pierda el foco del teclado
    this.intento.update((n) => n + 1);
  }

  protected reintentarChoques(): void {
    this.titulo().nativeElement.focus(); // el botón desaparece
    this.intentoChoques.update((n) => n + 1);
  }

  protected elegir(clase: Entrada): void {
    this.vista.mostrarPanel();
    this.panel.bloque.set(null);
    this.panel.hoja.set(false);
    if (clase === this.elegida()) {
      // Al detalle, cuando ya esté a la vista: el panel pudo estar plegado.
      afterNextRender(() => this.detalle()?.enfocar(), { injector: this.inyector });
    }
    this.elegida.set(clase);
  }

  /**
   * Esc sale primero de «Ampliar»; el detalle, que también lo escucha, no se cierra con el mismo. Sin
   * una clase elegida, cierra las salas del bloque o el diagnóstico, salvo en la caja de buscar.
   */
  protected alEscapar(evento: Event): void {
    if (this.vista.ampliada()) {
      this.vista.ampliada.set(false);
      evento.preventDefault();
      return;
    }
    if (this.elegida() || (evento.target as Element).matches?.('input[type=search]')) return;
    if (this.panel.bloque() !== null) this.cerrarSalas();
    else if (this.panel.hoja()) this.cerrarDiagnostico();
  }

  protected verSalas(bloque: number): void {
    this.vista.mostrarPanel();
    this.elegida.set(null);
    this.panel.hoja.set(false);
    this.panel.bloque.set(bloque);
    afterNextRender(() => this.salas()?.enfocar(), { injector: this.inyector });
  }

  protected cerrarSalas(): void {
    const bloque = this.panel.bloque();
    this.panel.bloque.set(null);
    if (bloque !== null) this.devolverFoco(() => this.semana()?.enfocarSalas(bloque));
  }

  /** Con poco ancho: abre el diagnóstico en la hoja de abajo, o la cierra. */
  protected alternarDiagnostico(): void {
    if (this.panel.hoja()) return this.cerrarDiagnostico();
    this.elegida.set(null);
    this.panel.bloque.set(null);
    this.panel.hoja.set(true);
    afterNextRender(() => this.diagnostico()?.enfocar(), { injector: this.inyector });
  }

  protected cerrarDiagnostico(): void {
    this.panel.hoja.set(false);
    this.devolverFoco(() => this.botonDiagnostico()?.nativeElement.focus());
  }

  /** El foco vuelve a la clase, salvo que esté en otra parte de la página (al cerrar con Esc). */
  protected cerrarDetalle(): void {
    const clase = this.elegida();
    this.elegida.set(null);
    if (clase) this.devolverFoco(() => this.semana()?.enfocar(clase));
  }

  /** Tras cerrar el panel: si el foco se perdió con él, va a `destino` o, si no está, al título. */
  private devolverFoco(destino: () => void): void {
    afterNextRender(
      () => {
        if (document.activeElement !== document.body) return;
        destino();
        if (document.activeElement === document.body) this.titulo().nativeElement.focus();
      },
      { injector: this.inyector },
    );
  }

  /**
   * Elige la clase de ese paralelo en ese bloque (o la primera de la semana).
   * Origen: PF_App.html › irAClase y primerBloque
   */
  protected irA({ paralelo, bloque }: { paralelo: string; bloque?: number }): void {
    const clase = this.datos()
      ?.catalogo.entradas.filter(
        (e) => e.paralelo === paralelo && !e.replica && (bloque ?? e.bloque) === e.bloque,
      )
      .sort((a, b) => a.bloque - b.bloque)[0];
    if (clase) this.irAClase(clase);
  }

  /** Elige esa clase y, si no estaba a la vista, marca su asignatura. */
  protected irAClase(clase: Entrada): void {
    if (!this.marcadas().includes(clase)) {
      const asignatura = asignaturasPorParalelo(this.datos()!.catalogo).get(clase.paralelo)!;
      this.filtros.update((f) => ({ ...f, asignaturas: alternar(f.asignaturas, asignatura) }));
    }
    this.elegir(clase);
  }

  protected generar(): void {
    const datos = this.datos();
    if (!datos || this.generando()) return;
    this.generando.set(true);
    this.fallaAlGenerar.set(null);
    this.prediccion = this.servicio.predecir(datos.escenarioId, datos.version).subscribe((r) => {
      this.generando.set(false);
      if (r.ok) {
        const { version, fotografia, avisos } = r.valor;
        // El botón desaparece. Si la persona ya se movió a otra parte, el foco queda ahí.
        if (document.activeElement === this.botonGenerar()?.nativeElement) {
          this.cifras()?.nativeElement.focus();
        }
        // Unos choques pedidos antes pudieron volver ya con la versión nueva: eso no era un cambio ajeno.
        this.cambiado.set(false);
        this.prediccionVencida.set(false);
        this.datos.set({ ...datos, version, fotografia, avisos });
      } else {
        this.fallaAlGenerar.set(r.falla);
      }
    });
  }

  private leer(id: string | undefined): Subscription | undefined {
    this.datos.set(null);
    this.fallaAlLeer.set(null);
    this.fallaAlGenerar.set(null);
    this.generando.set(false);
    this.elegida.set(null);
    this.panel.bloque.set(null);
    this.cambiado.set(false);
    this.prediccionVencida.set(false);
    if (!id) return undefined;
    return this.servicio.leer(id).subscribe((r) => {
      if (!r.ok) {
        this.fallaAlLeer.set(r.falla);
        return;
      }
      if (this.filtrosDe !== id) this.filtros.set(filtrosIniciales(r.valor));
      this.filtrosDe = id;
      this.datos.set(r.valor);
    });
  }
}
