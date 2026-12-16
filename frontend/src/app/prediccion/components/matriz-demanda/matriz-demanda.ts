import { formatNumber } from '@angular/common';
import { Component, LOCALE_ID, computed, inject, input } from '@angular/core';
import { EtiquetaPrediccion, ResumenPrediccion } from '../../../escenario/interfaces/escenario';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';

/**
 * Los totales y la matriz de la predicción, lo que la app de Sheets escribía en PREDICCION desde la
 * columna E. Las cifras llegan calculadas y por réplica: aquí solo se les da formato.
 * Origen: Prediccion.gs › escribirResumen_
 */
@Component({
  selector: 'app-matriz-demanda',
  imports: [CifraPipe],
  templateUrl: './matriz-demanda.html',
  styleUrl: './matriz-demanda.css',
})
export class MatrizDemanda {
  private readonly idioma = inject(LOCALE_ID);

  readonly etiquetas = input.required<EtiquetaPrediccion[]>();
  readonly resumen = input.required<ResumenPrediccion>();

  /** Los textos de la matriz, hechos una vez: con la malla real son miles de celdas. */
  protected readonly celdas = computed(() =>
    this.resumen().matriz.map((fila) => fila.map((parte) => this.proporcion(parte))),
  );

  /**
   * De 0 a 1, con dos decimales. «≈0» si redondea a 0 sin serlo, como las demás cifras, y «≈1» si
   * redondea a 1 sin serlo: la leyenda dice que 1 son todos.
   */
  private proporcion(parte: number): string {
    const texto = formatNumber(parte, this.idioma, '1.0-2');
    const redondeada = (texto === '0' && parte > 0) || (texto === '1' && parte < 1);
    return redondeada ? `≈${texto}` : texto;
  }
}
