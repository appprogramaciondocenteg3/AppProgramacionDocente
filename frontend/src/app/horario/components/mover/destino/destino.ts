import { Component, computed, input, output } from '@angular/core';
import { CifraPipe } from '../../../../shared/pipes/cifra.pipe';
import { Destino, diferencia, efecto } from '../../../utils/destinos';

/** Un bloque de la semana en el modo mover: qué pasaría si la clase se moviera ahí. */
@Component({
  selector: 'app-destino',
  imports: [CifraPipe],
  templateUrl: './destino.html',
  styleUrl: './destino.css',
})
export class CeldaDestino {
  /** `null` mientras no se conoce. */
  readonly destino = input.required<Destino | null>();
  /** Los paralelos que se ven en el bloque. */
  readonly paralelos = input<string[]>([]);
  readonly elegido = input(false);
  /** Se está verificando. */
  readonly simulando = input(false);
  readonly elegir = output<number>();

  protected readonly efecto = computed(() => {
    const d = this.destino();
    return d && efecto(d);
  });
  protected readonly diferencia = diferencia;
}
