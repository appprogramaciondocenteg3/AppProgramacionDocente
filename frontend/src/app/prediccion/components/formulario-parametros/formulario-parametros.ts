import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  model,
  output,
} from '@angular/core';
import { ParametrosEscritos } from '../../../escenario/interfaces/escenario';
import { AVANZADOS, Campo, REPLICAS, idIngresos } from '../../utils/parametros';
import { CampoNumero } from '../campo-numero/campo-numero';

/** Un error de la API sobre un campo. */
export interface ErrorDeCampo {
  /** El id del campo (`campoDelError`). */
  campo: string;
  mensaje: string;
}

/** Los parámetros de la predicción. No revisa nada: los errores son los de la API. */
@Component({
  selector: 'app-formulario-parametros',
  imports: [CampoNumero],
  templateUrl: './formulario-parametros.html',
  styleUrl: './formulario-parametros.css',
})
export class FormularioParametros {
  private readonly elemento = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly inyector = inject(Injector);

  readonly valores = model.required<ParametrosEscritos>();
  readonly error = input<ErrorDeCampo | null>(null);
  readonly generando = input(false);
  readonly generar = output<void>();
  /** Volver a los valores por defecto que entrega la API. No genera. */
  readonly porDefecto = output<void>();

  protected readonly replicas = REPLICAS;
  protected readonly avanzados = AVANZADOS;
  protected readonly idIngresos = idIngresos;
  protected readonly carreras = computed(() => Object.keys(this.valores().INGRESOS));

  constructor() {
    // El campo con error recibe el foco, aunque esté en las opciones plegadas.
    effect(() => {
      if (!this.error()) return;
      afterNextRender(
        () => {
          const campo = this.elemento.nativeElement.querySelector<HTMLElement>('[aria-invalid]');
          campo?.closest('details')?.setAttribute('open', '');
          campo?.focus();
        },
        { injector: this.inyector },
      );
    });
  }

  protected errorDe(campo: string): string | null {
    const error = this.error();
    return error?.campo === campo ? error.mensaje : null;
  }

  protected cambiar(cambio: Partial<ParametrosEscritos>): void {
    this.valores.update((v) => ({ ...v, ...cambio }));
  }

  protected cambiarNumero(campo: Campo, escrito: string): void {
    this.cambiar({ [campo.clave]: escrito });
  }

  protected cambiarIngresos(carrera: string, alumnos: string): void {
    this.cambiar({ INGRESOS: { ...this.valores().INGRESOS, [carrera]: alumnos } });
  }

  protected enviar(evento: Event): void {
    evento.preventDefault();
    if (!this.generando()) this.generar.emit();
  }
}
