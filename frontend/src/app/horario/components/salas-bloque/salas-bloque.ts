import { Component, ElementRef, computed, input, output, viewChild } from '@angular/core';
import {
  Diagnosticos,
  Entrada,
  Escenario,
  SalasLibres,
} from '../../../escenario/interfaces/escenario';
import { Carga } from '../../services/panel.service';
import { nombreActividad, nombreBloque } from '../../../shared/utils/bloques';
import { salasDelBloque } from '../../utils/salas-bloque';

/** Las salas de un bloque: qué clase ocupa cada una, cuáles están libres y cuáles reservadas. */
@Component({
  selector: 'app-salas-bloque',
  templateUrl: './salas-bloque.html',
  styleUrl: './salas-bloque.css',
})
export class SalasBloque {
  readonly escenario = input.required<Escenario>();
  readonly bloque = input.required<number>();
  readonly libres = input.required<Carga<SalasLibres>>();
  /** De aquí salen las reservas. */
  readonly diagnosticos = input.required<Carga<Diagnosticos>>();
  /** El horario guardado ya no es el que se ve: no hay respuesta que esperar. */
  readonly cambiado = input(false);
  readonly elegir = output<Entrada>();
  readonly reintentar = output<void>();
  readonly cerrar = output<void>();

  protected readonly nombreBloque = nombreBloque;
  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');

  protected readonly falla = computed(() => this.libres().falla ?? this.diagnosticos().falla);
  protected readonly listas = computed(() => !!this.libres().valor && !!this.diagnosticos().valor);
  protected readonly protegido = computed(() =>
    this.escenario().bloquesProtegidos.includes(this.bloque()),
  );
  protected readonly salas = computed(() =>
    salasDelBloque(
      this.escenario(),
      this.bloque(),
      this.libres().valor,
      this.diagnosticos().valor,
    ).map((s) => ({
      ...s,
      datos: [
        s.sala.genesis ? 'Génesis' : s.sala.pool && 'se pide',
        s.sala.capacidad ? `capacidad ${s.sala.capacidad}` : 'sin capacidad en la planilla',
      ]
        .filter(Boolean)
        .join(' · '),
    })),
  );
  /** Sin clase ni reserva, una sala que no está libre y no es réplica: tiene algo que no se lee. */
  protected readonly algunaNoDisponible = computed(() =>
    this.salas().some((s) => s.libre === false && !s.real),
  );

  /**
   * Quien usa el teclado o un lector de pantalla llega a las salas sin recorrer la semana. Lo pide la
   * página al elegir un bloque: si las salas vuelven con «Panel» o «Ampliar», el foco no se mueve.
   */
  enfocar(): void {
    this.titulo().nativeElement.focus();
  }

  protected corta(clase: Entrada): string {
    return nombreActividad(clase.actividad).slice(0, 3).toLowerCase();
  }

  protected alReintentar(): void {
    this.enfocar(); // el botón desaparece
    this.reintentar.emit();
  }
}
