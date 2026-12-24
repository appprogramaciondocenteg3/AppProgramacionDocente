import { DatePipe } from '@angular/common';
import {
  Component,
  DestroyRef,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  effect,
  inject,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';
import { Falla } from '../../../escenario/interfaces/escenario';
import { SesionService } from '../../../shared/services/sesion.service';
import { EditorConsulta } from '../../components/editor-consulta/editor-consulta';
import { PanelEsquema } from '../../components/panel-esquema/panel-esquema';
import { PreguntaIa } from '../../components/pregunta-ia/pregunta-ia';
import { TablaResultado } from '../../components/tabla-resultado/tabla-resultado';
import { Carga } from '../../../escenario/interfaces/carga';
import { Resultado, ScriptIa, Vista } from '../../interfaces/consulta';
import { ConsultasService } from '../../services/consultas.service';

/**
 * Pantalla `/consultas`, solo para administradores: una consulta SQL sobre el histórico y sus filas
 * (V-25, specs/interfaz-consultas), con un script que puede escribir la IA y que solo corre la persona
 * (specs/interfaz-consultas-ia). La pregunta, el SQL y las filas pueden nombrar a alguien (V-26): viven
 * solo aquí, y se borran si cambia la cuenta.
 */
@Component({
  selector: 'app-consultas',
  imports: [DatePipe, EditorConsulta, PanelEsquema, PreguntaIa, RouterLink, TablaResultado],
  templateUrl: './consultas-page.html',
  styleUrl: './consultas-page.css',
})
export class ConsultasPage {
  private readonly servicio = inject(ConsultasService);
  private readonly sesion = inject(SesionService);
  private readonly alDestruir = inject(DestroyRef);
  private readonly inyector = inject(Injector);
  private readonly quien = computed(() => this.sesion.actual()?.correo ?? '');

  protected readonly periodos = signal<Carga[] | null>(null);
  protected readonly fallaPeriodos = signal<Falla | null>(null);
  protected readonly vistas = signal<Vista[] | null>(null);
  protected readonly fallaVistas = signal<Falla | null>(null);

  protected readonly sql = signal('');
  /** La consulta de la que es el resultado. */
  private readonly corrida = signal('');
  protected readonly resultado = signal<Resultado | null>(null);
  protected readonly falla = signal<Falla | null>(null);
  /** Espera una respuesta que se va a mostrar aquí. */
  protected readonly esperando = signal(false);
  /** Hay una consulta en el servidor, de aquí o de antes: no se manda otra. */
  protected readonly ocupado = this.servicio.corriendo;

  protected readonly pregunta = signal('');
  /** Espera un script que se va a mostrar aquí. */
  protected readonly esperandoIa = signal(false);
  protected readonly fallaIa = signal<Falla | null>(null);
  /** El último script de la IA que se puso en el editor. */
  protected readonly script = signal<ScriptIa | null>(null);
  /** El que se borró del editor y el texto que había: con Ctrl+Z, o al pegarlo, vuelve con su aviso. */
  private borrado?: { script: ScriptIa; sql: string };
  /** Uno que no se puso, porque reemplazaría algo que escribió la persona. */
  protected readonly pendiente = signal<ScriptIa | null>(null);
  /** Hay una pregunta en el servidor, de aquí o de antes: no se manda otra. */
  protected readonly preguntando = this.servicio.preguntando;

  protected readonly cambio = computed(() => this.sql() !== this.corrida());

  /**
   * Cambia con la cuenta, y con ella el editor entero es otro. Vaciar el campo no basta: «Rehacer», del
   * navegador, devolvía lo que había escrito la persona anterior.
   */
  protected readonly persona = signal(0);

  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');
  private readonly seccion = viewChild.required<ElementRef<HTMLElement>>('seccion');
  protected readonly editor = viewChild(EditorConsulta);
  private pedidoPeriodos?: Subscription;
  /** Una respuesta de un turno anterior es de otra persona. */
  private turno = 0;
  private turnoIa = 0;

  constructor() {
    this.leerPeriodos();
    this.leerVistas();
    // Otra persona entró en otra pestaña, o ya no hay nadie: Angular no crea la página de nuevo.
    let antes = this.quien();
    effect(() => {
      const ahora = this.quien();
      if (ahora === antes) return;
      antes = ahora;
      untracked(() => this.empezarDeNuevo());
    });
  }

  private empezarDeNuevo(): void {
    // Lo que está en curso no se corta: sigue en el servidor, y hasta que termine no va otra.
    this.turno++;
    this.turnoIa++;
    this.esperandoIa.set(false);
    this.pregunta.set('');
    this.fallaIa.set(null);
    this.script.set(null);
    this.borrado = undefined;
    this.pendiente.set(null);
    this.esperando.set(false);
    this.borrarResultado();
    this.sql.set('');
    this.persona.update((n) => n + 1);
    this.pedidoPeriodos?.unsubscribe();
    this.periodos.set(null);
    // Un lector sale de aquí por los guards.
    if (this.sesion.puedeUsarConsultas()) this.leerPeriodos();
  }

  private borrarResultado(): void {
    this.corrida.set('');
    this.resultado.set(null);
    this.falla.set(null);
  }

  protected leerPeriodosDeNuevo(): void {
    this.titulo().nativeElement.focus(); // el botón desaparece: que no se pierda el foco del teclado
    this.leerPeriodos();
  }

  private leerPeriodos(): void {
    this.fallaPeriodos.set(null);
    this.pedidoPeriodos = this.servicio
      .periodos()
      .pipe(takeUntilDestroyed(this.alDestruir))
      .subscribe((r) => {
        if (r.ok) this.periodos.set(r.valor);
        else this.fallaPeriodos.set(r.falla);
      });
  }

  protected leerVistas(): void {
    this.fallaVistas.set(null);
    this.servicio
      .esquema()
      .pipe(takeUntilDestroyed(this.alDestruir))
      .subscribe((r) => {
        if (r.ok) this.vistas.set(r.valor);
        else this.fallaVistas.set(r.falla);
      });
  }

  protected correr(): void {
    if (this.ocupado()) return;
    // Lo anterior no debe leerse como el resultado de esta.
    this.borrarResultado();
    const sql = this.sql();
    const turno = ++this.turno;
    this.esperando.set(true);
    this.servicio
      .correr(sql)
      .pipe(takeUntilDestroyed(this.alDestruir))
      .subscribe((r) => {
        if (turno !== this.turno) return;
        this.esperando.set(false);
        if (!r.ok) return this.falla.set(r.falla);
        this.corrida.set(sql);
        this.resultado.set(r.valor);
        // Con la tabla ya dibujada: antes, «Faltan filas» quedaba bajo el borde de la pantalla.
        afterNextRender(() => this.seccion().nativeElement.scrollIntoView?.({ block: 'nearest' }), {
          injector: this.inyector,
        });
      });
  }

  /** La persona escribió en el editor, o eligió un ejemplo. */
  protected escribir(sql: string): void {
    const script = this.script();
    if (script && !sql.trim()) this.borrado = { script, sql: this.sql() };
    this.sql.set(sql);
    if (!sql.trim() || this.editor()?.intacto())
      this.script.set(null); // ya no es el de la IA
    else if (!script && sql === this.borrado?.sql) this.script.set(this.borrado.script);
  }

  protected pedirScript(): void {
    if (this.preguntando()) return;
    this.fallaIa.set(null);
    const turno = ++this.turnoIa;
    this.esperandoIa.set(true);
    this.servicio
      .preguntar(this.pregunta())
      .pipe(takeUntilDestroyed(this.alDestruir))
      .subscribe((r) => {
        if (turno !== this.turnoIa) return;
        this.esperandoIa.set(false);
        if (!r.ok) return this.fallaIa.set(r.falla);
        // Se mira ahora y no al pedirlo: mientras tanto se pudo escribir algo.
        if (this.escritoPorLaPersona()) this.pendiente.set(r.valor);
        else this.ponerScript(r.valor);
      });
  }

  private escritoPorLaPersona(): boolean {
    const sql = this.sql();
    return !!sql.trim() && sql !== this.script()?.sql && !this.editor()?.intacto();
  }

  /** En el editor, y nada más: lo corre la persona, después de leerlo (V-25). */
  protected ponerScript(script: ScriptIa): void {
    this.pendiente.set(null);
    this.script.set(script);
    this.sql.set(script.sql);
    this.falla.set(null); // era de la consulta anterior
    // Con el texto ya puesto en el campo.
    afterNextRender(() => this.editor()?.enfocarAlInicio(), { injector: this.inyector });
  }
}
