import { Buscador } from '../../components/buscador/buscador';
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
import { Router, RouterLink } from '@angular/router';
import { Observable, Subscription } from 'rxjs';
import {
  Candidato,
  Choques,
  Entrada,
  Escenario,
  Falla,
  Respuesta,
} from '../../../escenario/interfaces/escenario';
import { EdicionesService } from '../../../escenario/services/ediciones.service';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { textoPendiente } from '../../../escenario/utils/cambio';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { nombreBloque } from '../../../shared/utils/bloques';
import { ListaAvisos } from '../../../shared/components/lista-avisos/lista-avisos';
import { BarraSemana } from '../../components/barra-semana/barra-semana';
import { BarraCifras } from '../../components/barra-cifras/barra-cifras';
import {
  BarraCombinacion,
  EstadoCombinacion,
} from '../../components/barra-combinacion/barra-combinacion';
import { DetalleClase } from '../../components/detalle-clase/detalle-clase';
import { Exportar } from '../../components/exportar/exportar';
import { EditarClase } from '../../components/editar-clase/editar-clase';
import { ProfesorActividad } from '../../components/profesor-actividad/profesor-actividad';
import {
  Filtros,
  SIN_FILTROS,
  alternar,
  asignaturasPorParalelo,
  carrerasDisponibles,
  clasesDeCombinacion,
  clasesVisibles,
  compararSemestres,
  filtrosIniciales,
  nombreComparable,
  profesoresConClases,
} from '../../utils/filtros';
import { PanelDiagnostico } from '../../components/panel-diagnostico/panel-diagnostico';
import { SalasBloque } from '../../components/salas-bloque/salas-bloque';
import { ListaLateral, Pestana } from '../../components/lista-lateral/lista-lateral';
import { BarraAgregar } from '../../components/agregar/barra-agregar/barra-agregar';
import { PanelAgregar } from '../../components/agregar/panel-agregar/panel-agregar';
import { BarraMover } from '../../components/mover/barra-mover/barra-mover';
import { Movida, PanelMover } from '../../components/mover/panel-mover/panel-mover';
import { Semana } from '../../components/semana/semana';
import {
  a3Repetida,
  asignaturasDeParalelos,
  buscarCombinacion,
  leerCombinacion,
} from '../../utils/capas';
import { SinEscenario } from '../../../shared/components/sin-escenario/sin-escenario';
import { SesionService } from '../../../shared/services/sesion.service';
import { Agregada, AgregarService } from '../../services/agregar.service';
import { CambiosService } from '../../services/cambios.service';
import { CapasService } from '../../services/capas.service';
import { ExportarService } from '../../services/exportar.service';
import { MoverService } from '../../services/mover.service';
import { PanelService } from '../../services/panel.service';
import { VistaService } from '../../services/vista.service';

/** Lo último que pasó: una clase movida, agregada o eliminada, un deshacer o una regeneración. */
type Hecho = Movida | Agregada | { eliminada: string } | 'deshecho' | 'regenerado';

/** Lo que se espera sin cambios en lo visible antes de pedir sus choques. */
export const ESPERA_CHOQUES = 300;

/** El mismo aviso del V4 para «Solo lectura». */
const SOLO_LECTURA = 'Tu cuenta es de lector: puedes ver el horario, pero no cambiarlo.';

/** Los 409 de lo que necesita la fotografía al día. */
const SIN_PREDICCION_AL_DIA = new Set(['sin_fotografia', 'fotografia_desactualizada']);

/**
 * Pantalla `/horario?escenario=<id>`: las cifras, la lista para elegir qué se ve, la semana y, a la
 * derecha, el detalle de una clase, el diagnóstico del escenario o las salas de un bloque
 * (specs/interfaz-semana, specs/interfaz-lista-detalle y specs/interfaz-panel-diagnostico).
 */
@Component({
  selector: 'app-horario',
  imports: [
    Buscador,
    BarraAgregar,
    BarraCifras,
    BarraCombinacion,
    BarraMover,
    BarraSemana,
    CifraPipe,
    DetalleClase,
    EditarClase,
    Exportar,
    ProfesorActividad,
    ListaAvisos,
    ListaLateral,
    PanelAgregar,
    PanelDiagnostico,
    PanelMover,
    RouterLink,
    SalasBloque,
    Semana,
    SinEscenario,
  ],
  providers: [
    AgregarService,
    CambiosService,
    CapasService,
    ExportarService,
    MoverService,
    PanelService,
    VistaService,
  ],
  templateUrl: './horario-page.html',
  styleUrl: './horario-page.css',
  // Se registra antes que el del detalle, que está dentro: por eso este Esc va primero.
  host: {
    '(document:keydown.escape)': 'alEscapar($event)',
    '(document:keydown)': 'alTeclear($event)',
  },
})
export class HorarioPage {
  private readonly servicio = inject(EscenarioService);
  /** Un lector solo mira (specs/interfaz-ingreso). */
  private readonly sesion = inject(SesionService);
  protected readonly editable = this.sesion.puedeEditar;
  private readonly ediciones = inject(EdicionesService);
  private readonly inyector = inject(Injector);
  private readonly router = inject(Router);
  protected readonly capas = inject(CapasService);
  protected readonly vista = inject(VistaService);
  protected readonly panel = inject(PanelService);
  protected readonly cambios = inject(CambiosService);
  protected readonly mover = inject(MoverService);
  protected readonly agregar = inject(AgregarService);
  protected readonly nombreBloque = nombreBloque;

  /** El id, desde la dirección (`withComponentInputBinding`). */
  readonly escenario = input<string>();
  /**
   * Enlace profundo `?clase=<paralelo>&bloque=<id>` (HANDOFF §9.3): al abrir el escenario se elige
   * esa clase, como con `irA`. Lo usa la pantalla Diagnósticos.
   */
  readonly clase = input<string>();
  readonly bloque = input<number | undefined, string | undefined>(undefined, {
    transform: (v) =>
      v !== undefined && /^\d+$/.test(v) && Number(v) <= 34 ? Number(v) : undefined,
  });
  /** `&columna=<índice desde 0>`: la sala de la clase, si el paralelo está en dos (O1). */
  readonly columna = input<number | undefined, string | undefined>(undefined, {
    transform: (v) => (v !== undefined && /^\d+$/.test(v) ? Number(v) : undefined),
  });

  /**
   * Modo Combinación (R-UI-01): `?combinacion=A-01,B-02`, los paralelos de una de las mejores
   * combinaciones de Diagnósticos. Solo viajan los paralelos: el número, los choques y las ventanas
   * se piden de nuevo (specs/interfaz-diagnosticos-semana, propuesta 1).
   */
  readonly combinacion = input<string>();

  protected readonly datos = this.panel.escenario;
  /** Se mueve o se agrega una clase: la semana muestra destinos. */
  protected readonly enModo = computed(() => !!this.mover.clase() || !!this.agregar.candidato());
  protected readonly fallaAlLeer = signal<Falla | null>(null);
  protected readonly generando = signal(false);
  protected readonly fallaAlGenerar = signal<Falla | null>(null);

  protected readonly filtros = signal<Filtros>(SIN_FILTROS);
  /** El escenario de esos filtros: al cargarlo de nuevo se conservan. */
  private filtrosDe?: string;
  /** Con poco ancho, la lista parte plegada. */
  protected readonly listaAbierta = signal(false);
  /** La pestaña de la lista: «Ver en la semana» abre la de Profesores. */
  protected readonly pestanaLista = signal<Pestana>('Asignaturas');

  protected readonly elegida = this.panel.elegida;
  /** Las clases de lo marcado en la lista. */
  private readonly marcadas = computed(() => {
    const datos = this.datos();
    return datos ? clasesVisibles(datos.catalogo, this.filtros()) : [];
  });
  /** Los paralelos de la combinación que se ve. Al mover, la semana vuelve a lo marcado. */
  protected readonly paralelosCombinacion = computed(() =>
    this.enModo() ? [] : leerCombinacion(this.combinacion()),
  );
  /** La combinación según la API: su número, sus choques y sus ventanas. */
  protected readonly combinacionVista = signal<EstadoCombinacion>({ estado: 'cargando' });
  private readonly pedidoCombinacion = computed(
    () => {
      const datos = this.datos();
      const paralelos = leerCombinacion(this.combinacion());
      if (!datos || !paralelos.length) return null;
      const asignaturas = asignaturasDeParalelos(datos.catalogo, paralelos);
      return { id: datos.escenarioId, version: datos.version, paralelos, asignaturas };
    },
    {
      equal: (a, b) =>
        a?.id === b?.id && a?.version === b?.version && a?.paralelos.join() === b?.paralelos.join(),
    },
  );

  /** Las de la semana: también las del paralelo elegido, aunque no pase los filtros. */
  protected readonly visibles = computed(() => {
    const datos = this.datos();
    if (!datos) return [];
    const elegido = this.elegida()?.paralelo;
    const combinacion = this.paralelosCombinacion();
    return combinacion.length
      ? clasesDeCombinacion(datos.catalogo, this.filtros(), new Set(combinacion), elegido)
      : clasesVisibles(datos.catalogo, this.filtros(), elegido);
  });
  /** Los bloques donde más de una clase pide A3. */
  protected readonly a3 = computed(() => a3Repetida(this.panel.diagnosticos().valor));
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
      !this.enModo() && this.profesores().some((p) => p.noPuede.length) && 'rayado donde no pueden',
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
  /** La versión en la que un 409 de la fotografía dijo que no está al día (O2). */
  private readonly vencidaEn = signal<number | null>(null);

  /** Por qué las cifras no están al día. */
  protected readonly motivoVencida = signal('');
  private readonly intentoVigencia = signal(0);
  /** Lo último que se aplicó o se deshizo, hasta hacer otra cosa. */
  protected readonly hecho = signal<Hecho | null>(null);
  /** El texto de la última edición de la clase elegida, que sigue abierta (specs/interfaz-otras-ediciones). */
  protected readonly aplicado = signal('');
  /** Por qué no se puede mover la clase elegida. Vacío si se puede. */
  protected readonly sinMover = computed(() => {
    if (!this.editable()) return SOLO_LECTURA;
    if (!this.datos()?.fotografia) return 'Para mover una clase hace falta la predicción.';
    if (this.prediccionVencida()) return 'Regenera la fotografía para poder mover clases.';
    if (this.cambiado() || this.cambios.conflicto())
      return 'Carga el horario de nuevo para moverla.';
    if (this.cambios.haciendo() || this.generando())
      return 'Espera a que termine lo que está en curso.';
    return '';
  });

  /** Por qué no se puede agregar una clase (specs/interfaz-agregar). Vacío si se puede. */
  protected readonly sinAgregar = computed(() => {
    if (!this.editable()) return SOLO_LECTURA;
    if (!this.datos()?.fotografia) return 'Para agregar una clase hace falta la predicción.';
    if (this.prediccionVencida()) return 'Regenera la fotografía para poder agregar clases.';
    if (this.cambiado() || this.cambios.conflicto())
      return 'Carga el horario de nuevo para agregar clases.';
    if (this.cambios.haciendo() || this.generando())
      return 'Espera a que termine lo que está en curso.';
    return '';
  });

  /** Por qué no se puede editar la clase elegida (sala, tipo, A3, profesores). Vacío si se puede. */
  protected readonly sinEditar = computed(() => {
    if (!this.editable()) return SOLO_LECTURA;
    if (!this.datos()?.fotografia) return 'Para editar una clase hace falta la predicción.';
    if (this.cambiado() || this.cambios.conflicto())
      return 'Carga el horario de nuevo para editarla.';
    if (this.cambios.haciendo() || this.generando())
      return 'Espera a que termine lo que está en curso.';
    return '';
  });
  /** Eliminar reparte a todos, como mover: también necesita la fotografía al día. */
  protected readonly sinEliminar = computed(
    () =>
      this.sinEditar() ||
      (this.prediccionVencida() ? 'Regenera la fotografía para poder eliminar clases.' : ''),
  );
  /** El texto de la última corrección de un profesor de la clase elegida. */
  protected readonly aplicadoProfesor = signal('');
  /** El `mensaje` de la API si falló corregir un profesor. */
  protected readonly fallaProfesor = computed(() => {
    const f = this.cambios.falla();
    return f?.accion === 'profesor' ? f.mensaje : '';
  });
  /** El `mensaje` de la API si falló una edición del detalle. */
  protected readonly fallaEdicion = computed(() => {
    const f = this.cambios.falla();
    return f && (f.accion === 'editar' || f.accion === 'eliminar') ? f.mensaje : '';
  });

  /** Otra persona cambió el horario o su predicción: lo que se ve ya no es lo guardado. */
  protected readonly cambiado = signal(false);

  /** Lo que informó la importación: sin esto, la semana se vería incompleta sin decirlo. */
  protected readonly importacion = computed(() => {
    const informe = this.datos()?.informe;
    const avisos = informe ? [...informe.errores, ...informe.avisos] : [];
    return { avisos, sinCargar: avisos.filter((a) => a.nivel.startsWith('salto_')).length };
  });

  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');
  private readonly semana = viewChild(Semana);
  private readonly lista = viewChild(ListaLateral);
  private readonly detalle = viewChild(DetalleClase);
  private readonly diagnostico = viewChild(PanelDiagnostico);
  private readonly salas = viewChild(SalasBloque);
  private readonly botonDiagnostico = viewChild<ElementRef<HTMLElement>>('botonDiagnostico');
  private readonly cifras = viewChild<ElementRef<HTMLElement>>('cifras');
  private readonly mensajeHecho = viewChild<ElementRef<HTMLElement>>('mensajeHecho');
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
            this.prediccionVencida.set(
              r.valor.replicas === null || untracked(this.vencidaEn) === pedido.version,
            );
          } else if (r.ok || r.falla.codigo === 'clase_desconocida') this.cambiado.set(true);
          else this.fallaChoques.set(r.falla);
        });
      }, ESPERA_CHOQUES);
      alCambiar(() => {
        clearTimeout(espera);
        consulta?.unsubscribe();
      });
    });

    // Al salir del modo Asignar sin agregar, sus botones desaparecen: el foco vuelve al «Asignar» del
    // paralelo (con Cancelar o Esc, también en la hoja: `salirDeAgregar`) o, si no se ve, a
    // «Diagnóstico».
    let asignando: string | null = null;
    effect(() => {
      const paralelo = this.agregar.candidato()?.paralelo ?? null;
      const salio = asignando;
      asignando = paralelo;
      if (paralelo || !salio || untracked(this.hecho)) return;
      this.devolverFoco(() => {
        this.diagnostico()?.enfocarAsignar(salio);
        if (document.activeElement === document.body)
          this.botonDiagnostico()?.nativeElement.focus();
      });
    });

    // Lo que el panel derecho supo del horario vale también para el resto de la página.
    effect(() => {
      if (this.panel.cambiado() || this.capas.cambiado()) this.cambiado.set(true);
      // Un 409 de «Alumnos con clase» o de `/malla` dice que la fotografía no está al día: vale para
      // esta versión aunque los choques digan otra cosa (O2). Al marcarla, esos pedidos se borran.
      const version = this.datos()?.version ?? null;
      const conClase = this.capas.fallaConClase()?.codigo;
      if (this.panel.mallaVencida() || (conClase && SIN_PREDICCION_AL_DIA.has(conClase)))
        this.vencidaEn.set(version);
      const choques = this.panel.choques().valor;
      if (version !== null && this.vencidaEn() === version) this.prediccionVencida.set(true);
      else if (choques) this.prediccionVencida.set(choques.replicas === null);
      if (this.mover.cambiado() || this.agregar.cambiado()) this.cambiado.set(true);
    });

    // La cuenta pasó a lector con la pantalla abierta, o entró otra en otra pestaña: no queda a medio
    // mover ni a medio asignar, y lo que confirmó una persona no lo aplica otra. Lo que ya se mandó
    // termina antes: su respuesta todavía necesita el panel.
    const quien = computed(() => this.sesion.actual()?.correo);
    let anterior = untracked(quien);
    effect(() => {
      const ahora = quien();
      if (this.cambios.haciendo() || (this.editable() && ahora === anterior)) return;
      anterior = ahora;
      untracked(() => {
        this.mover.cerrar();
        this.agregar.cerrar();
      });
    });

    // Lo que necesita la fotografía al día no se pide con ella vencida (409).
    effect(() => this.panel.vencida.set(this.prediccionVencida()));
    // «Alumnos con clase» cuenta las asignaturas marcadas o, en el modo Combinación, las suyas.
    effect(() => {
      const datos = this.datos();
      const combinacion = this.paralelosCombinacion();
      this.capas.asignaturas.set(
        datos && combinacion.length
          ? asignaturasDeParalelos(datos.catalogo, combinacion)
          : [...this.filtros().asignaturas],
      );
    });

    effect((alCambiar) => {
      const pedido = this.pedidoCombinacion();
      this.combinacionVista.set({ estado: 'cargando' });
      if (!pedido) return;
      // Con menos de dos asignaturas conocidas (paralelos que ya no existen) no es una combinación:
      // la API respondería 422 y la barra diría que no reconoce la respuesta.
      if (pedido.asignaturas.length < 2) return this.combinacionVista.set({ estado: 'fuera' });
      const consulta = untracked(() =>
        this.servicio.combinaciones(pedido.id, pedido.asignaturas).subscribe((r) => {
          if (!r.ok) return this.combinacionVista.set({ estado: 'falla', falla: r.falla });
          if (r.valor.version !== pedido.version) return this.cambiado.set(true);
          const hallada = buscarCombinacion(r.valor, pedido.paralelos);
          this.combinacionVista.set(
            hallada ? { estado: 'listo', ...hallada } : { estado: 'fuera' },
          );
        }),
      );
      alCambiar(() => consulta.unsubscribe());
    });

    // El estado de la fotografía (R-VIG), una vez por versión, y de nuevo si otra ruta avisa que venció.
    const porVigencia = computed(
      () => {
        const d = this.datos();
        return d?.fotografia ? { id: d.escenarioId, version: d.version } : null;
      },
      { equal: (a, b) => a?.id === b?.id && a?.version === b?.version },
    );
    effect((alCambiar) => {
      const pedido = porVigencia();
      this.intentoVigencia();
      this.motivoVencida.set('');
      if (!pedido) return;
      const consulta = untracked(() =>
        this.servicio.vigencia(pedido.id).subscribe((r) => {
          if (!r.ok) return; // los choques también dicen si venció
          if (r.valor.version !== pedido.version) return this.cambiado.set(true);
          this.prediccionVencida.set(!r.valor.alDia);
          this.motivoVencida.set(r.valor.motivo);
        }),
      );
      alCambiar(() => consulta.unsubscribe());
    });
    effect(() => {
      const vencida =
        this.mover.vencida() ||
        this.agregar.vencida() ||
        this.cambios.falla()?.codigo === 'fotografia_desactualizada';
      if (!vencida) return;
      this.prediccionVencida.set(true);
      untracked(() => this.intentoVigencia.update((n) => n + 1));
    });
  }

  protected cargarDeNuevo(): void {
    this.titulo().nativeElement.focus(); // el botón desaparece: que no se pierda el foco del teclado
    this.intento.update((n) => n + 1);
  }

  /** Sale del modo Combinación: quita `combinacion` de la dirección. */
  protected verTodos(): void {
    this.titulo().nativeElement.focus(); // el botón desaparece
    this.salirDeCombinacion();
  }

  private salirDeCombinacion(): void {
    void this.router.navigate([], {
      queryParams: { combinacion: null },
      queryParamsHandling: 'merge',
      replaceUrl: true,
    });
  }

  /**
   * Marca a ese profesor (sin desmarcar a los demás) y abre la pestaña Profesores de la lista, como
   * `verProfesor` de la app antigua. Con la lista plegada (bajo 1280 px) la abre y cierra la hoja de
   * abajo, que la taparía; el botón desaparece con ella, así que el foco va a la casilla del profesor
   * (specs/interfaz-ajustes, revisión R2).
   * Origen: PF_App.html › verProfesor
   */
  protected verProfesor(nombre: string): void {
    const clave = nombreComparable(nombre);
    this.filtros.update((f) => ({ ...f, profesores: new Set(f.profesores).add(clave) }));
    if (this.combinacion()) this.salirDeCombinacion();
    this.pestanaLista.set('Profesores');
    if (this.vista.ancha()) {
      this.vista.ampliada.set(false);
      this.vista.lista.set(true);
      return;
    }
    this.listaAbierta.set(true);
    this.elegida.set(null);
    this.panel.bloque.set(null);
    this.panel.hoja.set(false);
    afterNextRender(() => this.lista()?.enfocarProfesor(clave), { injector: this.inyector });
  }

  protected readonly totalClases = computed(
    () => this.datos()?.catalogo.entradas.filter((e) => !e.replica).length ?? 0,
  );
  protected mostrarTodo() {
    const datos = this.datos();
    if (datos)
      this.cambiarFiltros({
        ...SIN_FILTROS,
        asignaturas: new Set(Object.keys(datos.catalogo.cursoParalelos)),
      });
  }

  /** Lo que se marca en la lista. Como en la app antigua, cambiarlo sale del modo Combinación. */
  protected cambiarFiltros(filtros: Filtros): void {
    this.filtros.set(filtros);
    if (this.combinacion()) this.salirDeCombinacion();
  }

  protected reintentarChoques(): void {
    this.titulo().nativeElement.focus(); // el botón desaparece
    this.intentoChoques.update((n) => n + 1);
  }

  protected buscando = signal(false);
  protected compararClase(clase: Entrada) {
    this.buscando.set(false);
    if (this.sinMover()) return;
    this.irAClase(clase);
    this.entrarAMover();
  }
  protected entrarAMover(sinChoque = false): void {
    this.mover.sinChoqueInicial.set(sinChoque);
    const clase = this.elegida();
    if (!clase || this.sinMover()) return;
    this.hecho.set(null);
    this.aplicado.set('');
    this.aplicadoProfesor.set('');
    this.vista.mostrarPanel();
    this.mover.entrar(clase);
  }

  /** Entra al modo Asignar con ese paralelo: la semana pasa a mostrar dónde agregarle la clase. */
  protected entrarAAgregar(candidato: Candidato): void {
    if (this.sinAgregar()) return;
    this.hecho.set(null);
    this.aplicado.set('');
    this.aplicadoProfesor.set('');
    this.mover.cerrar();
    this.elegida.set(null);
    this.panel.bloque.set(null);
    this.panel.hoja.set(false);
    this.vista.mostrarPanel();
    this.agregar.entrar(candidato);
  }

  /**
   * Cancelar o Esc: sale del modo Asignar sin agregar. Bajo 1280 px, la hoja del diagnóstico, que
   * se cerró al entrar, vuelve a abrirse para seguir con otro paralelo; el foco va a su «Asignar».
   */
  protected salirDeAgregar(): void {
    if (this.cambios.haciendo()) return;
    this.agregar.cerrar();
    if (!this.vista.ancha()) this.panel.hoja.set(true);
  }

  protected alAgregar(agregada: Agregada): void {
    this.avisarHecho(agregada);
  }

  protected alMover(movida: Movida): void {
    this.elegida.set(null);
    this.avisarHecho(movida);
  }

  protected deshacer(): void {
    if (!this.puedeDeshacer()) return;
    this.hecho.set(null);
    this.aplicado.set('');
    this.aplicadoProfesor.set('');
    this.cambios.deshacer(() => this.avisarHecho('deshecho'));
  }

  protected cambiarSala(columna: number): void {
    // La clase sigue elegida en su celda nueva: la columna de la sala, desde 0.
    this.editar('editar', (e, c) => this.ediciones.cambiarSala(e, c, columna), columna - 1);
  }

  protected cambiarTipo(actividad: string): void {
    this.editar('editar', (e, c) => this.ediciones.cambiarActividad(e, c, actividad));
  }

  protected alternarA3(): void {
    this.editar('editar', (e, c) => this.ediciones.alternarA3(e, c));
  }

  protected invertir(): void {
    this.editar('editar', (e, c) => this.ediciones.invertirProfesores(e, c.paralelo));
  }

  protected eliminar(): void {
    this.editar('eliminar', (e, c) => this.ediciones.eliminar(e, c));
  }

  /** Corrige quién dicta una actividad del paralelo elegido (specs/interfaz-profesores). */
  protected corregirProfesor({
    actividad,
    profesores,
  }: {
    actividad: string;
    profesores: string[];
  }) {
    this.editar('profesor', (e, c) =>
      this.ediciones.corregirProfesor(e, c.paralelo, actividad, profesores),
    );
  }

  /**
   * Aplica una edición a la clase elegida y dice qué cambió, con el texto de los pendientes nuevos
   * (eliminar la última clase de un paralelo agrega dos). Al eliminarla, el detalle se cierra y el
   * aviso va sobre la semana, como al mover; si no, queda en el detalle, que sigue abierto.
   */
  private editar(
    accion: 'editar' | 'eliminar' | 'profesor',
    pedido: (e: Escenario, clase: Entrada) => Observable<Respuesta<Escenario>>,
    columna?: number,
  ): void {
    const clase = this.elegida();
    if (!clase || (accion === 'eliminar' ? this.sinEliminar() : this.sinEditar())) return;
    this.hecho.set(null);
    this.aplicado.set('');
    this.aplicadoProfesor.set('');
    this.cambios.editar(
      accion,
      (e) => pedido(e, clase),
      (antes, ahora) => {
        const texto =
          ahora.edicion.pendientes
            .slice(antes.edicion.pendientes.length)
            .map(textoPendiente)
            .join('. ') || 'El cambio quedó en el horario.';
        this.cambiado.set(false); // una respuesta con la versión nueva pudo llegar antes
        if (accion === 'eliminar') {
          this.elegida.set(null);
          this.avisarHecho({ eliminada: texto });
        } else if (accion === 'profesor') {
          this.aplicadoProfesor.set(texto);
        } else {
          this.aplicado.set(texto);
        }
      },
      columna,
    );
  }

  protected readonly eliminada = (h: Hecho) =>
    typeof h === 'object' && 'eliminada' in h ? h.eliminada : null;
  protected readonly movida = (h: Hecho) =>
    typeof h === 'object' && 'clase' in h ? (h as Movida) : null;
  protected readonly agregada = (h: Hecho) =>
    typeof h === 'object' && 'texto' in h ? (h as Agregada) : null;

  protected readonly puedeDeshacer = computed(
    () =>
      this.editable() &&
      this.cambios.porDeshacer() > 0 &&
      !this.enModo() &&
      !this.cambios.haciendo() &&
      !this.cambios.conflicto() &&
      !this.cambiado() &&
      !this.generando(),
  );

  /** El diálogo «Exportar» está abierto. */
  protected readonly exportando = signal(false);
  /** Exportar solo lee, pero espera a que el horario que se ve sea el guardado. */
  protected readonly puedeExportar = computed(
    () =>
      !this.enModo() &&
      !this.cambios.haciendo() &&
      !this.cambios.conflicto() &&
      !this.cambiado() &&
      !this.generando(),
  );

  protected regenerar(): void {
    if (!this.editable() || this.generando() || this.cambios.haciendo()) return;
    this.mover.cerrar();
    this.agregar.cerrar();
    this.hecho.set(null);
    this.cambios.regenerar(() => {
      this.prediccionVencida.set(false);
      this.avisarHecho('regenerado');
    });
  }

  /** El botón que se pulsó pudo desaparecer: el foco va al mensaje, si no está en otra parte. */
  private avisarHecho(hecho: Hecho): void {
    this.cambiado.set(false); // una respuesta con la versión nueva pudo llegar antes: no era ajena
    this.hecho.set(hecho);
    afterNextRender(
      () => {
        if (document.activeElement === document.body) this.mensajeHecho()?.nativeElement.focus();
      },
      { injector: this.inyector },
    );
  }

  /** Ctrl + Z deshace, salvo al escribir: ahí deshace lo escrito. */
  protected alTeclear(evento: KeyboardEvent): void {
    if (!(evento.ctrlKey || evento.metaKey) || evento.shiftKey || evento.altKey) return;
    if (evento.key?.toLowerCase() !== 'z' || evento.repeat) return;
    if ((evento.target as Element).matches?.('input, textarea, select, [contenteditable]')) return;
    if (!this.puedeDeshacer()) return;
    evento.preventDefault();
    this.deshacer();
  }

  protected elegir(clase: Entrada): void {
    // Mientras se elimina (reparte, segundos), como al mover: otra clase mostraría esa espera como
    // suya y su detalle se cerraría al llegar la respuesta (revisión de la 16e).
    if (this.cambios.haciendo() === 'eliminar' || this.cambios.haciendo() === 'agregar') return;
    if (this.agregar.candidato()) this.agregar.cerrar();
    this.hecho.set(null);
    if (clase !== this.elegida()) {
      this.aplicado.set('');
      this.aplicadoProfesor.set('');
    }
    // Era de la clase anterior.
    if (this.fallaEdicion() || this.fallaProfesor()) this.cambios.falla.set(null);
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
    if (this.mover.clase()) {
      evento.preventDefault(); // el detalle vuelve, y este Esc no lo cierra
      if (!this.cambios.haciendo()) this.mover.cerrar();
      return;
    }
    if (this.agregar.candidato()) {
      evento.preventDefault();
      this.salirDeAgregar();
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
   * Elige la clase de ese paralelo en ese bloque y esa sala (o la primera del bloque, o la primera de
   * la semana).
   * Origen: PF_App.html › irAClase y primerBloque
   */
  protected irA({
    paralelo,
    bloque,
    columna,
  }: {
    paralelo: string;
    bloque?: number;
    columna?: number;
  }): void {
    const delBloque = this.datos()
      ?.catalogo.entradas.filter(
        (e) => e.paralelo === paralelo && !e.replica && (bloque ?? e.bloque) === e.bloque,
      )
      .sort((a, b) => a.bloque - b.bloque);
    const clase = delBloque?.find((e) => e.columna === columna) ?? delBloque?.[0];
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
    if (!datos || !this.editable() || this.generando() || this.cambios.haciendo()) return;
    this.mover.cerrar();
    this.agregar.cerrar();
    this.hecho.set(null);
    this.generando.set(true);
    this.fallaAlGenerar.set(null);
    this.prediccion = this.servicio.predecir(datos.escenarioId, datos.version).subscribe((r) => {
      this.generando.set(false);
      if (r.ok) {
        const { version, fotografia, avisos, edicion } = r.valor;
        // El botón desaparece. Si la persona ya se movió a otra parte, el foco queda ahí.
        if (document.activeElement === this.botonGenerar()?.nativeElement) {
          this.cifras()?.nativeElement.focus();
        }
        // Unos choques pedidos antes pudieron volver ya con la versión nueva: eso no era un cambio ajeno.
        this.cambiado.set(false);
        this.prediccionVencida.set(false);
        this.datos.set({ ...datos, version, fotografia, avisos, edicion });
      } else {
        this.fallaAlGenerar.set(r.falla);
      }
    });
  }

  private leer(id: string | undefined): Subscription | undefined {
    this.mover.cerrar();
    this.agregar.cerrar();
    this.cambios.limpiar();
    this.capas.limpiar();
    this.hecho.set(null);
    this.aplicado.set('');
    this.aplicadoProfesor.set('');
    this.datos.set(null);
    this.fallaAlLeer.set(null);
    this.fallaAlGenerar.set(null);
    this.generando.set(false);
    this.elegida.set(null);
    this.panel.bloque.set(null);
    this.cambiado.set(false);
    this.exportando.set(false);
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
      const paralelo = untracked(this.clase);
      if (paralelo) {
        this.irA({ paralelo, bloque: untracked(this.bloque), columna: untracked(this.columna) });
        // Si en ese bloque ya no está, se abre su primera clase.
        if (!this.elegida()) this.irA({ paralelo });
      }
    });
  }
}
