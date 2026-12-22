import {
  Component,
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
import { Observable, Subscription, forkJoin } from 'rxjs';
import {
  CargaProfesores,
  ConfiguracionGuardada,
  Falla,
  ProfesoresEscenario,
  Respuesta,
} from '../../../escenario/interfaces/escenario';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { EnlaceClase } from '../../../shared/components/enlace-clase/enlace-clase';
import { SinEscenario } from '../../../shared/components/sin-escenario/sin-escenario';
import { SesionService } from '../../../shared/services/sesion.service';
import { CargaProfesoresTabla } from '../../components/carga-profesores/carga-profesores';
import { HorasBloque } from '../../components/horas-bloque/horas-bloque';

/**
 * Pantalla `/profesores?escenario=<id>`: la carga de cada profesor (V-19), cuántas horas vale un
 * bloque y los casos dudosos de quién dicta cada actividad (V-10). Todo sale de la API
 * (specs/interfaz-profesores). El profesor de una actividad se corrige en el detalle de la clase.
 */
@Component({
  selector: 'app-profesores',
  imports: [CargaProfesoresTabla, EnlaceClase, HorasBloque, RouterLink, SinEscenario],
  templateUrl: './profesores-page.html',
  styleUrl: './profesores-page.css',
})
export class ProfesoresPage {
  private readonly servicio = inject(EscenarioService);
  /** Un lector solo mira (specs/interfaz-ingreso). */
  protected readonly editable = inject(SesionService).puedeEditar;
  private readonly titulo = viewChild<ElementRef<HTMLElement>>('titulo');

  /** El id, desde la dirección (`withComponentInputBinding`). */
  readonly escenario = input<string>();

  protected readonly carga = signal<CargaProfesores | null>(null);
  protected readonly profesores = signal<ProfesoresEscenario | null>(null);
  protected readonly falla = signal<Falla | null>(null);
  protected readonly guardando = signal(false);
  protected readonly fallaHoras = signal('');
  /** Las horas se guardaron, pero la carga no se pudo leer de nuevo: el `mensaje` de la API. */
  protected readonly sinReleer = signal('');
  /** Lo último que se pidió fue quitar las horas, no fijarlas (revisión de la 16j, R3). */
  protected readonly quitadas = signal(false);
  /** Otra ventana cambió el escenario: lo que se ve ya no es lo guardado. */
  protected readonly cambiado = signal(false);
  private readonly intento = signal(0);

  /** Las dos lecturas son de la misma versión: si no, algo cambió entre los dos pedidos. */
  protected readonly listo = computed(() => {
    const c = this.carga();
    const p = this.profesores();
    return c && p && c.version === p.version ? { carga: c, profesores: p } : null;
  });

  protected readonly cifras = computed(() => {
    const l = this.listo();
    if (!l) return null;
    // Solo se cuentan filas: una suma de bloques sería una cifra nueva, y esas vienen de la API.
    return { profesores: l.carga.carga.length, dudosos: l.profesores.dudosos.length };
  });

  private pedidoHoras?: Subscription;

  constructor() {
    effect((alCambiar) => {
      const id = this.escenario();
      this.intento();
      this.carga.set(null);
      this.profesores.set(null);
      this.falla.set(null);
      this.fallaHoras.set('');
      this.sinReleer.set('');
      this.cambiado.set(false);
      if (!id) return;
      const pedido = untracked(() =>
        forkJoin([this.servicio.cargaProfesores(id), this.servicio.profesores(id)]).subscribe(
          ([c, p]) => {
            if (!c.ok) return this.falla.set(c.falla);
            if (!p.ok) return this.falla.set(p.falla);
            this.carga.set(c.valor);
            this.profesores.set(p.valor);
            this.cambiado.set(c.valor.version !== p.valor.version);
          },
        ),
      );
      alCambiar(() => {
        pedido.unsubscribe();
        this.pedidoHoras?.unsubscribe();
        this.guardando.set(false);
      });
    });
  }

  /** «Cargar de nuevo» y «Reintentar» desaparecen al pulsarlos: el foco pasa al título. */
  protected cargar(): void {
    this.titulo()?.nativeElement.focus();
    this.intento.update((n) => n + 1);
  }

  /** Guarda las horas tal como se escribieron (el error es el de la API) y vuelve a leer la carga. */
  protected fijarHoras(horas: number | string): void {
    this.guardarHoras(false, (id, version) =>
      this.servicio.fijarHorasPorBloque(id, version, horas),
    );
  }

  /** Quita las horas por bloque: la carga vuelve a verse en bloques. */
  protected quitarHoras(): void {
    this.guardarHoras(true, (id, version) => this.servicio.quitarHorasPorBloque(id, version));
  }

  private guardarHoras(
    quitar: boolean,
    pedir: (id: string, version: number) => Observable<Respuesta<ConfiguracionGuardada>>,
  ): void {
    const id = this.escenario();
    const carga = this.carga();
    if (!id || !carga || this.guardando()) return;
    this.guardando.set(true);
    this.quitadas.set(quitar);
    this.fallaHoras.set('');
    this.sinReleer.set('');
    this.pedidoHoras = pedir(id, carga.version).subscribe((r) => {
      if (!r.ok) {
        this.guardando.set(false);
        if (r.falla.codigo === 'version_desactualizada') this.cambiado.set(true);
        this.fallaHoras.set(r.falla.mensaje);
        return;
      }
      this.pedidoHoras = this.servicio.cargaProfesores(id).subscribe((c) => {
        this.guardando.set(false);
        // Se guardaron: lo que falló es leer la carga de nuevo (revisión de planificación, P2).
        if (!c.ok) return this.sinReleer.set(c.falla.mensaje);
        // Otra ventana cambió el escenario entre los dos pedidos: los dudosos pueden no ser estos.
        if (c.valor.version !== r.valor.version) return this.cambiado.set(true);
        // Las horas no cambian quién dicta qué: los dudosos siguen siendo los mismos.
        this.profesores.update((p) => p && { ...p, version: c.valor.version });
        this.carga.set(c.valor);
      });
    });
  }
}
