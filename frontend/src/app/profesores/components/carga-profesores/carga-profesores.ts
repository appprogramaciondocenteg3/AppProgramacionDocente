import { Component, computed, input } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { CargaProfesores } from '../../../escenario/interfaces/escenario';
import { EnlaceClase } from '../../../shared/components/enlace-clase/enlace-clase';

const TIPO: Record<string, string> = { PLANTA: 'Planta', AGREGADO: 'Agregado' };

/**
 * La tabla de carga (V-19): bloques semanales de cátedra, taller y laboratorio de cada profesor y
 * sus horas, tal como las entrega la API (sin ayudantías ni réplicas). Cada paralelo abre su clase.
 */
@Component({
  selector: 'app-carga-profesores',
  imports: [DecimalPipe, EnlaceClase],
  templateUrl: './carga-profesores.html',
  styleUrl: './carga-profesores.css',
})
export class CargaProfesoresTabla {
  readonly escenario = input.required<string>();
  readonly carga = input.required<CargaProfesores>();

  protected readonly filas = computed(() =>
    this.carga().carga.map((f) => ({ ...f, tipoTexto: TIPO[f.tipo] ?? '' })),
  );
}
