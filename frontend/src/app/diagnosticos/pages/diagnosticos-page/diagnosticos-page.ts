import {
  Component,
  DestroyRef,
  ElementRef,
  computed,
  effect,
  inject,
  input,
  signal,
  untracked,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { Observable, Subscription } from 'rxjs';
import {
  ChoqueMallaAlumnos,
  Combinaciones as RespuestaCombinaciones,
  Diagnosticos,
  Escenario,
  Falla,
  RepartoAsignatura,
  Respuesta,
} from '../../../escenario/interfaces/escenario';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { ChoquesMalla, clavePar } from '../../components/choques-malla/choques-malla';
import { Combinaciones } from '../../components/combinaciones/combinaciones';
import { Fuera } from '../../components/fuera/fuera';
import { Horas } from '../../components/horas/horas';
import { Profesores } from '../../components/profesores/profesores';
import { Reparto } from '../../components/reparto/reparto';
import { Salas } from '../../components/salas/salas';
import { Consulta } from '../../interfaces/consulta';
import { fueraDeLaLista } from '../../utils/diagnosticos';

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
 * (specs/interfaz-diagnosticos).
 */
@Component({
  selector: 'app-diagnosticos',
  imports: [ChoquesMalla, Combinaciones, Fuera, Horas, Profesores, Reparto, RouterLink, Salas],
  templateUrl: './diagnosticos-page.html',
  styleUrl: './diagnosticos-page.css',
})
export class DiagnosticosPage {
  private readonly servicio = inject(EscenarioService);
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

  private pedidos: Subscription[] = [];
  private pedidoCombinaciones?: Subscription;
  private pedidoDiagnosticos?: Subscription;

  protected readonly conPrediccion = computed(() => this.diagnosticos()?.replicas != null);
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

  constructor() {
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
