import { Component, computed, input, linkedSignal, output } from '@angular/core';
import { Asignatura, Diagnosticos } from '../../../escenario/interfaces/escenario';
import { nombreBloque } from '../../../shared/utils/bloques';
import { bloquesDistintos, gruposPorTipo, reservasPorTexto } from '../../utils/diagnosticos';

/** Lo marcado para borrar: los `texto` de los grupos y de las reservas, como los pide la API. */
export interface Marcados {
  fuera: string[];
  reservas: string[];
}

/**
 * Celdas de la grilla que no entran en la simulación, por tipo (R-DIA-07), y las reservas de
 * sala, que ocupan su sala en ese bloque (V-21). Se marcan y se borran juntas: el botón solo avisa,
 * la página manda el cambio `eliminarVarios` (specs/interfaz-diagnosticos-edicion).
 * Origen: PF_App.html › htmlFueraDePlanilla, alternarFuera, marcarFuera y eliminarFuera
 */
@Component({
  selector: 'app-fuera',
  templateUrl: './fuera.html',
  styleUrls: ['../seccion.css', '../edicion.css'],
})
export class Fuera {
  readonly fuera = input.required<Diagnosticos['fuera']>();
  readonly asignaturas = input.required<Asignatura[]>();
  /** Un lector ve la lista, sin marcar ni eliminar. */
  readonly editable = input.required<boolean>();
  /** Sin predicción, o mientras se aplica algo o se piden los diagnósticos: no se envía. */
  readonly bloqueado = input(false);

  readonly eliminar = output<Marcados>();

  protected readonly tipos = computed(() => gruposPorTipo(this.fuera().grupos));
  protected readonly reservas = computed(() => reservasPorTexto(this.fuera().reservas));
  protected readonly nombres = computed(
    () => new Map(this.asignaturas().map((a) => [a.asignatura, a.nombre])),
  );

  /**
   * Con diagnósticos nuevos quedan marcados solo los textos que siguen en la lista: lo borrado
   * desaparece, y filtrar las carreras no pierde lo marcado.
   */
  private readonly marcados = linkedSignal<Diagnosticos['fuera'], Marcados>({
    source: this.fuera,
    computation: (f, antes) => ({
      fuera: (antes?.value.fuera ?? []).filter((t) => f.grupos.some((g) => g.texto === t)),
      reservas: (antes?.value.reservas ?? []).filter((t) => f.reservas.some((r) => r.texto === t)),
    }),
  });
  protected readonly cuantos = computed(
    () => this.marcados().fuera.length + this.marcados().reservas.length,
  );

  protected readonly bloques = (celdas: { bloque: number }[]) =>
    bloquesDistintos(celdas).map(nombreBloque).join(', ');

  protected marcado(lista: keyof Marcados, texto: string): boolean {
    return this.marcados()[lista].includes(texto);
  }

  protected alternar(lista: keyof Marcados, texto: string): void {
    this.marcados.update((m) => ({
      ...m,
      [lista]: m[lista].includes(texto)
        ? m[lista].filter((t) => t !== texto)
        : [...m[lista], texto],
    }));
  }

  /** Marca todos los de la lista o, si ya están todos, los desmarca. */
  protected marcarTodos(lista: keyof Marcados, textos: string[]): void {
    const todos = this.todos(lista, textos);
    this.marcados.update((m) => ({
      ...m,
      [lista]: todos
        ? m[lista].filter((t) => !textos.includes(t))
        : [...new Set([...m[lista], ...textos])],
    }));
  }

  protected todos(lista: keyof Marcados, textos: string[]): boolean {
    return textos.every((t) => this.marcados()[lista].includes(t));
  }

  protected textos<T extends { texto: string }>(lista: T[]): string[] {
    return lista.map((x) => x.texto);
  }

  protected borrar(): void {
    if (!this.bloqueado() && this.cuantos()) this.eliminar.emit(this.marcados());
  }
}
