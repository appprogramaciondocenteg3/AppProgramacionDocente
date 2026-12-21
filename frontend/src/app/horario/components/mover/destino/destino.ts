import { Component, computed, input, output } from '@angular/core';
import { CifraPipe } from '../../../../shared/pipes/cifra.pipe';
import { Comun, Destino, Verificacion, diferencia, efecto } from '../../../utils/destinos';

/** Un bloque de la semana en el modo mover: qué pasaría si la clase se moviera ahí. */
@Component({
  selector: 'app-destino',
  imports: [CifraPipe],
  templateUrl: './destino.html',
  styleUrl: './destino.css',
})
export class CeldaDestino {
  /** `null` mientras no se conoce. */
  readonly destino = input.required<Destino<Verificacion> | null>();
  /** Los paralelos que se ven en el bloque, sin los de `comunes`. */
  readonly paralelos = input<string[]>([]);
  /** Las clases del bloque que comparten alumnos con la que se mueve, se vean o no. */
  readonly comunes = input<Comun[]>([]);
  readonly elegido = input(false);
  /** Se está verificando. */
  readonly simulando = input(false);
  /**
   * Al agregar, el bloqueado también dice los impedimentos del profesor: la línea del panel los
   * cuenta (revisión de la 16j, R1). Al mover no: ahí son bloques que ni siquiera están en la grilla.
   */
  readonly avisosSiBloqueado = input(false);
  readonly elegir = output<number>();

  protected readonly efecto = computed(() => {
    const d = this.destino();
    return d && efecto(d);
  });
  protected readonly diferencia = diferencia;

  /** Al mover solo llega `no_disponible`; al agregar, también `ocupado` (avisa, no bloquea). */
  protected tieneAviso(codigo: string): boolean {
    return !!this.destino()?.avisos.some((a) => a.codigo === codigo);
  }
}
