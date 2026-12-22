import { DecimalPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';
import { Informe } from '../../../escenario/interfaces/informe';
import { Resumen } from '../../../escenario/interfaces/importacion';
import { ListaAvisos } from '../../../shared/components/lista-avisos/lista-avisos';

const CIFRAS: readonly (readonly [keyof Resumen, string])[] = [
  ['clases', 'Clases'],
  ['paralelos', 'Paralelos'],
  ['asignaturas', 'Asignaturas'],
  ['salas', 'Salas'],
  ['bloques', 'Bloques'],
  ['servicio', 'Paralelos de servicio'],
  ['reservas', 'Reservas'],
  ['filasMallas', 'Filas de MALLAS'],
  ['filasAlumnos', 'Filas de ALUMNOS'],
];

/**
 * El informe de validación. No calcula nada: muestra lo que entrega la API.
 * Los textos vienen del archivo importado: van siempre interpolados, nunca con `innerHTML`.
 */
@Component({
  selector: 'app-informe-vista',
  imports: [DecimalPipe, ListaAvisos],
  templateUrl: './informe-vista.html',
  styleUrl: './informe-vista.css',
})
export class InformeVista {
  readonly informe = input.required<Informe>();
  readonly resumen = input<Resumen>();

  protected readonly avisos = computed(() => [...this.informe().errores, ...this.informe().avisos]);

  protected readonly cifras = computed(() => {
    const resumen = this.resumen();
    return resumen ? CIFRAS.map(([campo, nombre]) => ({ nombre, valor: resumen[campo] })) : [];
  });
}
