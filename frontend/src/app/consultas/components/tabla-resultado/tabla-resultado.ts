import { Component, ElementRef, computed, input, linkedSignal, viewChild } from '@angular/core';
import { Resultado } from '../../interfaces/consulta';
import { celda } from '../../utils/valor';

/** Cuántas filas se dibujan a la vez: 5000 filas de muchas columnas congelan el navegador. */
export const FILAS_POR_PAGINA = 200;

/**
 * Las filas de una consulta, en el orden en que llegaron y por posición: dos columnas pueden
 * llamarse igual. Son datos importados: solo texto. No ordena ni suma, eso va en la consulta.
 */
@Component({
  selector: 'app-tabla-resultado',
  templateUrl: './tabla-resultado.html',
  styleUrl: './tabla-resultado.css',
})
export class TablaResultado {
  readonly resultado = input.required<Resultado>();

  protected readonly pagina = linkedSignal({ source: this.resultado, computation: () => 0 });
  protected readonly total = computed(() => this.resultado().filas.length);
  protected readonly desde = computed(() => this.pagina() * FILAS_POR_PAGINA);
  protected readonly hasta = computed(() =>
    Math.min(this.desde() + FILAS_POR_PAGINA, this.total()),
  );
  protected readonly visibles = computed(() =>
    this.resultado()
      .filas.slice(this.desde(), this.hasta())
      .map((fila) => fila.map(celda)),
  );
  private readonly marco = viewChild.required<ElementRef<HTMLElement>>('marco');

  protected mover(paso: 1 | -1): void {
    if (paso === 1 ? this.hasta() >= this.total() : this.pagina() === 0) return;
    this.pagina.update((p) => p + paso);
    this.marco().nativeElement.scrollTop = 0;
  }
}
