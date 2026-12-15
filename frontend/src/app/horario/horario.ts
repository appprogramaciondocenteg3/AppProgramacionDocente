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
import { Subscription } from 'rxjs';
import { Escenario, Falla } from '../escenario/escenario';
import { EscenarioService } from '../escenario/escenario.service';
import { ListaAvisos } from '../importar/lista-avisos';
import { BarraCifras } from './barra-cifras';
import { Semana, nombreBloque, nombreSala } from './semana';

/** Pantalla `/horario?escenario=<id>`: la semana y sus cifras (specs/interfaz-semana). */
@Component({
  selector: 'app-horario',
  imports: [BarraCifras, ListaAvisos, RouterLink, Semana],
  templateUrl: './horario.html',
  styleUrl: './horario.css',
})
export class Horario {
  private readonly servicio = inject(EscenarioService);

  /** El id, desde la dirección (`withComponentInputBinding`). */
  readonly escenario = input<string>();

  protected readonly datos = signal<Escenario | null>(null);
  protected readonly fallaAlLeer = signal<Falla | null>(null);
  protected readonly generando = signal(false);
  protected readonly fallaAlGenerar = signal<Falla | null>(null);

  protected readonly excluidas = computed(() => {
    const datos = this.datos();
    if (!datos) return [];
    return datos.catalogo.excluidas.map((x) => ({
      texto: x.texto,
      lugar: [nombreBloque(x.bloque), nombreSala(datos.salas, x.columna)]
        .filter(Boolean)
        .join(', '),
    }));
  });

  /** Lo que informó la importación: sin esto, la semana se vería incompleta sin decirlo. */
  protected readonly importacion = computed(() => {
    const informe = this.datos()?.informe;
    const avisos = informe ? [...informe.errores, ...informe.avisos] : [];
    return { avisos, sinCargar: avisos.filter((a) => a.nivel.startsWith('salto_')).length };
  });

  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');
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
  }

  protected cargarDeNuevo(): void {
    this.titulo().nativeElement.focus(); // el botón desaparece: que no se pierda el foco del teclado
    this.intento.update((n) => n + 1);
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
    if (!id) return undefined;
    return this.servicio.leer(id).subscribe((r) => {
      if (r.ok) this.datos.set(r.valor);
      else this.fallaAlLeer.set(r.falla);
    });
  }
}
