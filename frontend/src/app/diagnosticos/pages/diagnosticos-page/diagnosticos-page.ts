import {
  Component,
  afterRenderEffect,
  DestroyRef,
  ElementRef,
  computed,
  effect,
  inject,
  input,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { Observable, Subscription } from 'rxjs';
import {
  CambioDistribucion,
  ChoqueMallaAlumnos,
  Combinaciones as RespuestaCombinaciones,
  Diagnosticos,
  Escenario,
  Falla,
  RepartoAsignatura,
  Respuesta,
} from '../../../escenario/interfaces/escenario';
import { EdicionesService } from '../../../escenario/services/ediciones.service';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { enviarCambio, textoPendiente } from '../../../escenario/utils/cambio';
import { BarraEdicion } from '../../components/barra-edicion/barra-edicion';
import { ChoquesMalla, clavePar } from '../../components/choques-malla/choques-malla';
import { Combinaciones } from '../../components/combinaciones/combinaciones';
import { Fuera, Marcados } from '../../components/fuera/fuera';
import { Horas } from '../../components/horas/horas';
import { Profesores } from '../../components/profesores/profesores';
import { Reparto } from '../../components/reparto/reparto';
import { Salas, SugerenciaPropia } from '../../components/salas/salas';
import { Consulta } from '../../interfaces/consulta';
import { AvisoEdicion, Haciendo } from '../../interfaces/edicion';
import { fueraDeLaLista } from '../../utils/diagnosticos';
import { SinEscenario } from '../../../shared/components/sin-escenario/sin-escenario';
import { SesionService } from '../../../shared/services/sesion.service';

/** Una entrada del índice: la sección, su cifra y su color. */
interface Entrada {
  id: string;
  titulo: string;
  cifra: string;
  tono: 'roja' | 'ocre' | 'neutra' | 'cero';
}

/**
 * Pantalla `/diagnosticos?escenario=<id>`: los diagnósticos de todo el escenario y dos consultas
 * (combinaciones y reparto). Todo sale de la API; aquí solo se filtra y se cuenta lo que llega
 * (specs/interfaz-diagnosticos). Desde la 16f3 aplica las sugerencias de salas y borra lo que está
 * fuera de la planilla, con su deshacer (specs/interfaz-diagnosticos-edicion).
 */
@Component({
  selector: 'app-diagnosticos',
  imports: [
    BarraEdicion,
    ChoquesMalla,
    Combinaciones,
    Fuera,
    Horas,
    Profesores,
    Reparto,
    RouterLink,
    Salas,
    SinEscenario,
  ],
  templateUrl: './diagnosticos-page.html',
  styleUrl: './diagnosticos-page.css',
})
export class DiagnosticosPage {
  private readonly servicio = inject(EscenarioService);
  /** Un lector solo mira (specs/interfaz-ingreso). */
  protected readonly editable = inject(SesionService).puedeEditar;
  private readonly ediciones = inject(EdicionesService);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  /** El id, desde la dirección (`withComponentInputBinding`). */
  readonly escenario = input<string>();

  protected readonly datos = signal<Escenario | null>(null);
  protected readonly diagnosticos = signal<Diagnosticos | null>(null);
  protected readonly falla = signal<Falla | null>(null);
  /** Una respuesta trajo otra versión: el horario cambió en otra ventana. */
  protected readonly cambiado = signal(false);
  protected readonly carreras = signal<string[]>([]);
  protected readonly actualizando = signal(false);
  protected readonly alumnosMalla = signal<Record<string, Consulta<ChoqueMallaAlumnos>>>({});
  protected readonly combinaciones = signal<Consulta<RespuestaCombinaciones> | null>(null);
  protected readonly repartoElegido = signal('');
  protected readonly reparto = signal<Consulta<RepartoAsignatura> | null>(null);
  protected readonly haciendo = signal<Haciendo | null>(null);
  protected readonly aviso = signal<AvisoEdicion | null>(null);

  private readonly barra = viewChild(BarraEdicion);

  private pedidos: Subscription[] = [];
  private pedidoCombinaciones?: Subscription;
  private pedidoDiagnosticos?: Subscription;

  protected readonly conPrediccion = computed(() => this.diagnosticos()?.replicas != null);
  /** Los cambios exigen la fotografía (409 `sin_fotografia`). */
  protected readonly conFotografia = computed(() => !!this.datos()?.fotografia);
  /**
   * Los botones de las secciones no envían nada: falta la fotografía, se espera o cambió. Tampoco si
   * la lista que se ve es de otra versión (falló el pedido que sigue a un cambio: revisión de
   * planificación de la 16f3): sus sugerencias pueden ya no valer.
   */
  protected readonly edicionBloqueada = computed(
    () =>
      !this.editable() ||
      !this.conFotografia() ||
      !!this.haciendo() ||
      this.actualizando() ||
      this.cambiado() ||
      this.diagnosticos()?.version !== this.datos()?.version,
  );
  protected readonly carrerasDisponibles = computed(() =>
    [...new Set(this.datos()?.asignaturas.flatMap((a) => a.carreras) ?? [])].sort(),
  );
  /** Las asignaturas que tienen paralelos en el horario. */
  protected readonly conParalelos = computed(() => {
    const d = this.datos();
    return d ? d.asignaturas.filter((a) => d.catalogo.cursoParalelos[a.asignatura]?.length) : [];
  });
  protected readonly conVariosParalelos = computed(() => {
    const d = this.datos();
    return d
      ? d.asignaturas.filter((a) => (d.catalogo.cursoParalelos[a.asignatura]?.length ?? 0) > 1)
      : [];
  });

  protected readonly indice = computed<Entrada[]>(() => {
    const d = this.diagnosticos();
    if (!d) return [];
    const entrada = (
      id: string,
      titulo: string,
      n: number,
      problema: 'roja' | 'ocre' | 'neutra',
    ): Entrada => ({ id, titulo, cifra: String(n), tono: n ? problema : 'cero' });
    const clasesA3 = d.a3.reduce((t, b) => t + b.clases.length, 0);
    const lista = d.filtro ? d.filtro.dudosos.length + fueraDeLaLista(d).length : 0;
    return [
      entrada(
        'malla',
        'Choques de malla',
        d.malla.length,
        d.malla.some((x) => x.sinAlternativa) ? 'roja' : 'ocre',
      ),
      entrada(
        'profesores',
        'Profesores',
        d.profesores.length,
        d.profesores.some((p) => p.dobles.length) ? 'roja' : 'ocre',
      ),
      entrada('a3', 'Sala A3', clasesA3, d.a3.some((b) => b.clases.length > 1) ? 'roja' : 'neutra'),
      entrada('propias', 'Salas propias', d.salasPropias.sugerencias.length, 'neutra'),
      entrada('distribucion', 'Sobrecupo', d.distribucion.sobrecupo.clases, 'roja'),
      entrada(
        'fuera',
        'Fuera de la planilla',
        d.fuera.grupos.length + d.fuera.reservas.length,
        'neutra',
      ),
      entrada('horas', 'Horas', d.horas.length + d.paralelosSinClases.length, 'ocre'),
      d.filtro
        ? entrada('lista', 'Lista del semestre', lista, 'neutra')
        : { id: 'lista', titulo: 'Lista del semestre', cifra: 'sin lista', tono: 'cero' },
    ];
  });

  readonly seccion = input<string>();
  constructor() {
    let anterior = '';
    afterRenderEffect(() => {
      const destino = this.seccion();
      const clave = this.escenario() + '-' + destino;
      if (
        this.diagnosticos() &&
        destino &&
        ['malla', 'profesores', 'distribucion'].includes(destino) &&
        clave !== anterior
      ) {
        anterior = clave;
        this.irA(destino);
      }
    });
    effect(() => {
      const id = this.escenario();
      untracked(() => this.cargar(id));
    });
    inject(DestroyRef).onDestroy(() => this.cortar());
  }

  /** Lee el escenario y sus diagnósticos de nuevo, desde cero. */
  protected cargar(id = this.escenario()): void {
    this.cortar();
    this.datos.set(null);
    this.diagnosticos.set(null);
    this.falla.set(null);
    this.cambiado.set(false);
    this.alumnosMalla.set({});
    this.combinaciones.set(null);
    this.reparto.set(null);
    this.repartoElegido.set('');
    this.haciendo.set(null);
    this.aviso.set(null);
    if (!id) return;
    this.pedir(this.servicio.leer(id), (escenario) => {
      this.datos.set(escenario);
      this.pedirDiagnosticos();
    });
  }

  /** Pide los diagnósticos con las carreras elegidas; mientras tanto se ven los anteriores. */
  protected pedirDiagnosticos(): void {
    const d = this.datos();
    if (!d) return;
    this.falla.set(null);
    this.actualizando.set(true);
    // Solo vale el último pedido: uno anterior que llegue después mostraría otras carreras.
    this.pedidoDiagnosticos?.unsubscribe();
    this.pedidoDiagnosticos = this.pedir(
      this.servicio.diagnosticos(d.escenarioId, this.carreras()),
      (diag) => {
        this.actualizando.set(false);
        this.diagnosticos.set(diag);
      },
      (falla) => {
        this.actualizando.set(false);
        this.falla.set(falla);
      },
    );
  }

  protected filtrarCarreras(carreras: string[]): void {
    this.carreras.set(carreras);
    this.pedirDiagnosticos();
  }

  protected verAlumnos(par: { a: string; b: string }): void {
    const d = this.datos();
    if (!d) return;
    const clave = clavePar(par);
    const poner = (c: Consulta<ChoqueMallaAlumnos>) =>
      this.alumnosMalla.update((m) => ({ ...m, [clave]: c }));
    poner({ estado: 'cargando' });
    this.pedir(
      this.servicio.mallaAlumnos(d.escenarioId, par.a, par.b),
      (valor) => poner({ estado: 'listo', valor }),
      (falla) => poner({ estado: 'falla', falla }),
    );
  }

  protected revisarCombinaciones(asignaturas: string[]): void {
    const d = this.datos();
    if (!d) return;
    this.pedidoCombinaciones?.unsubscribe();
    this.combinaciones.set({ estado: 'cargando' });
    this.pedidoCombinaciones = this.pedir(
      this.servicio.combinaciones(d.escenarioId, asignaturas),
      (valor) => this.combinaciones.set({ estado: 'listo', valor }),
      (falla) => this.combinaciones.set({ estado: 'falla', falla }),
    );
  }

  protected cancelarCombinaciones(): void {
    this.pedidoCombinaciones?.unsubscribe();
    this.combinaciones.set(null);
  }

  protected verReparto(asignatura: string): void {
    const d = this.datos();
    if (!d) return;
    this.repartoElegido.set(asignatura);
    this.reparto.set({ estado: 'cargando' });
    this.pedir(
      this.servicio.reparto(d.escenarioId, asignatura),
      (valor) => {
        if (this.repartoElegido() === asignatura) this.reparto.set({ estado: 'listo', valor });
      },
      (falla) => {
        if (this.repartoElegido() === asignatura) this.reparto.set({ estado: 'falla', falla });
      },
    );
  }

  protected aplicarPropia(s: SugerenciaPropia): void {
    const { paralelo, bloque, columna } = s.e;
    this.editar('aplicar', (e) =>
      this.ediciones.cambiarSala(e, { paralelo, bloque, columna }, s.sala.columna),
    );
  }

  /** Mover a una sala libre es un cambio de sala; si no, las dos clases intercambian. */
  protected aplicarDistribucion(o: CambioDistribucion): void {
    const { a, b } = o;
    this.editar('aplicar', (e) =>
      b
        ? this.ediciones.intercambiar(
            e,
            o.id,
            { paralelo: a.e.paralelo, columna: a.de },
            { paralelo: b.e.paralelo, columna: b.de },
          )
        : this.ediciones.cambiarSala(
            e,
            { paralelo: a.e.paralelo, bloque: o.id, columna: a.de },
            a.a + 1,
          ),
    );
  }

  protected eliminarFuera(m: Marcados): void {
    this.editar('aplicar', (e) => this.ediciones.eliminarVarios(e, m.fuera, m.reservas));
  }

  protected deshacer(): void {
    this.editar('deshacer', (e) => this.ediciones.deshacer(e));
  }

  /**
   * Manda un cambio con la versión que se ve y, si sale bien, pone el escenario nuevo y pide sus
   * diagnósticos. La respuesta se lee como en el horario (`enviarCambio`, A11): una versión vieja es
   * «el horario cambió», sin respuesta no se sabe si quedó, y lo demás es el mensaje de la API.
   */
  private editar(
    accion: Haciendo,
    pedido: (e: Escenario) => Observable<Respuesta<Escenario>>,
  ): void {
    const antes = this.datos();
    if (!antes || this.edicionBloqueada()) return;
    this.haciendo.set(accion);
    this.aviso.set(null);
    this.barra()?.enfocar();
    enviarCambio(pedido(antes), this.datos, (r) => {
      this.haciendo.set(null);
      if (r.tipo === 'conflicto') {
        if (r.conflicto === 'version') this.cambiado.set(true);
        else this.aviso.set({ tipo: 'incierto' });
      } else if (r.tipo === 'falla') {
        this.aviso.set({ tipo: 'falla', accion, mensaje: r.falla.mensaje });
      } else if (r.escenario.version === antes.version) {
        this.aviso.set({ tipo: 'sinCambio' });
      } else {
        this.aviso.set(avisoDe(accion, antes, r.escenario));
        this.ponerEscenario(r.escenario);
      }
    });
  }

  /**
   * El escenario de una edición: lo que se consultó era de la versión anterior y se cierra. La
   * respuesta del cambio es la versión vigente: si una consulta hecha mientras se aplicaba ya traía
   * esa versión y marcó «cambió», el aviso se quita (revisión de la 16f3).
   */
  private ponerEscenario(e: Escenario): void {
    this.cortar();
    this.cambiado.set(false);
    this.pedidoCombinaciones?.unsubscribe();
    this.alumnosMalla.set({});
    this.combinaciones.set(null);
    this.reparto.set(null);
    this.repartoElegido.set('');
    this.datos.set(e);
    this.pedirDiagnosticos();
  }

  /** Lleva a una sección y deja el foco en su título. */
  protected irA(id: string): void {
    const titulo = this.host.nativeElement.querySelector<HTMLElement>(`#titulo-${id}`);
    titulo?.scrollIntoView?.({ block: 'start' });
    titulo?.focus({ preventScroll: true });
  }

  /**
   * Hace un pedido. Una respuesta de otra versión no se muestra: el horario cambió. Una falla va a
   * `alFallar` o, si no hay, a la de la página.
   */
  private pedir<T extends { version: number }>(
    pedido: Observable<Respuesta<T>>,
    alResponder: (valor: T) => void,
    alFallar?: (falla: Falla) => void,
  ): Subscription {
    const s = pedido.subscribe((r) => {
      const version = this.datos()?.version;
      if (r.ok && version !== undefined && r.valor.version !== version) {
        this.actualizando.set(false);
        this.cambiado.set(true);
        this.dejarDeEsperar();
      } else if (r.ok) {
        alResponder(r.valor);
      } else if (alFallar) {
        alFallar(r.falla);
      } else {
        this.falla.set(r.falla);
      }
    });
    this.pedidos.push(s);
    return s;
  }

  /** Tras otra versión, nada sigue diciendo que trabaja: lo pendiente se corta. */
  private dejarDeEsperar(): void {
    this.cortar();
    if (this.combinaciones()?.estado === 'cargando') this.combinaciones.set(null);
    if (this.reparto()?.estado === 'cargando') this.reparto.set(null);
    this.alumnosMalla.update((m) =>
      Object.fromEntries(Object.entries(m).filter(([, c]) => c.estado !== 'cargando')),
    );
  }

  private cortar(): void {
    this.pedidos.forEach((s) => s.unsubscribe());
    this.pedidos = [];
  }
}

/** El aviso de un cambio: el texto del pendiente que se agregó o, al deshacer, del que se quitó. */
function avisoDe(accion: Haciendo, antes: Escenario, ahora: Escenario): AvisoEdicion {
  if (accion === 'aplicar') {
    const ultimo = ahora.edicion.pendientes.at(-1);
    const nuevo = ultimo && textoPendiente(ultimo);
    return { tipo: 'aplicado', texto: nuevo ?? 'el cambio quedó en el horario.' };
  }
  const quitado =
    ahora.edicion.pendientes.length < antes.edicion.pendientes.length
      ? antes.edicion.pendientes.map(textoPendiente).at(-1)
      : undefined;
  return { tipo: 'deshecho', texto: quitado ?? 'el último cambio.' };
}
