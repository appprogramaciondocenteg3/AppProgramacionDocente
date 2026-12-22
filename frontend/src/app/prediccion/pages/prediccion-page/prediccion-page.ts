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
import {
  Falla,
  ParametrosEscritos,
  PrediccionGuardada,
} from '../../../escenario/interfaces/escenario';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import {
  ErrorDeCampo,
  FormularioParametros,
} from '../../components/formulario-parametros/formulario-parametros';
import { SinEscenario } from '../../../shared/components/sin-escenario/sin-escenario';
import { SesionService } from '../../../shared/services/sesion.service';
import { MatrizDemanda } from '../../components/matriz-demanda/matriz-demanda';
import { aEscritos, campoDelError } from '../../utils/parametros';

/**
 * Pantalla `/prediccion?escenario=<id>`: cambiar los parámetros de la predicción, generarla de nuevo
 * y ver su resumen y su matriz (specs/interfaz-prediccion).
 */
@Component({
  selector: 'app-prediccion',
  imports: [FormularioParametros, MatrizDemanda, RouterLink, SinEscenario],
  templateUrl: './prediccion-page.html',
  styleUrl: './prediccion-page.css',
})
export class PrediccionPage {
  private readonly servicio = inject(EscenarioService);
  /** Un lector solo mira (specs/interfaz-ingreso). */
  protected readonly editable = inject(SesionService).puedeEditar;

  /** El id, desde la dirección (`withComponentInputBinding`). */
  readonly escenario = input<string>();

  /** Lo guardado: los parámetros y la predicción que generaron. */
  protected readonly datos = signal<PrediccionGuardada | null>(null);
  protected readonly fallaAlLeer = signal<Falla | null>(null);
  /** Lo que hay en el formulario. */
  protected readonly valores = signal<ParametrosEscritos | null>(null);
  protected readonly generando = signal(false);
  protected readonly fallaAlGenerar = signal<Falla | null>(null);
  /** La predicción a la vista se generó en esta visita. */
  protected readonly recienGenerada = signal(false);

  /** El error de la API, si nombra un campo del formulario: se muestra junto a él. */
  protected readonly errorDeCampo = computed((): ErrorDeCampo | null => {
    const falla = this.fallaAlGenerar();
    const datos = this.datos();
    if (falla?.codigo !== 'parametros_invalidos' || !datos) return null;
    const campo = campoDelError(falla.mensaje, Object.keys(datos.parametros.INGRESOS));
    return campo === null ? null : { campo, mensaje: falla.mensaje };
  });

  protected readonly aEscritos = aEscritos;

  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');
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
    const enviados = this.valores();
    if (!this.editable() || !datos || !enviados || this.generando()) return;
    this.generando.set(true);
    this.fallaAlGenerar.set(null);
    this.recienGenerada.set(false);
    this.prediccion = this.servicio
      .predecir(datos.escenarioId, datos.version, enviados)
      .subscribe((r) => {
        this.generando.set(false);
        if (!r.ok) {
          this.fallaAlGenerar.set(r.falla);
          return;
        }
        this.datos.set(r.valor);
        this.recienGenerada.set(true);
        // Lo que la persona cambió mientras esperaba no se pisa.
        if (this.valores() === enviados) this.valores.set(aEscritos(r.valor.parametros));
      });
  }

  private leer(id: string | undefined): Subscription | undefined {
    this.datos.set(null);
    this.valores.set(null);
    this.fallaAlLeer.set(null);
    this.fallaAlGenerar.set(null);
    this.generando.set(false);
    this.recienGenerada.set(false);
    if (!id) return undefined;
    return this.servicio.leerPrediccion(id).subscribe((r) => {
      if (!r.ok) {
        this.fallaAlLeer.set(r.falla);
        return;
      }
      this.datos.set(r.valor);
      this.valores.set(aEscritos(r.valor.parametros));
    });
  }
}
