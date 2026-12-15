import { DecimalPipe } from '@angular/common';
import { Component, computed, input, linkedSignal } from '@angular/core';
import { Aviso, Informe, Resumen } from './informe';

const NOMBRES_NIVEL: Record<string, string> = {
  error: 'Impide cargar',
  salto_fila: 'Fila no cargada',
  salto_clase: 'Clase no cargada',
  advertencia: 'Para revisar',
};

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
 * El informe de validación. Solo agrupa, filtra y cuenta los avisos que entrega la API.
 * Los textos vienen del archivo importado: van siempre interpolados, nunca con `innerHTML`.
 */
@Component({
  selector: 'app-informe-vista',
  imports: [DecimalPipe],
  templateUrl: './informe-vista.html',
  styleUrl: './informe-vista.css',
})
export class InformeVista {
  readonly informe = input.required<Informe>();
  readonly resumen = input<Resumen>();

  /** Nivel elegido en el filtro; `null` muestra todos. Vuelve a `null` con cada informe. */
  protected readonly filtro = linkedSignal<Informe, string | null>({
    source: this.informe,
    computation: () => null,
  });

  protected readonly avisos = computed(() => [...this.informe().errores, ...this.informe().avisos]);

  protected readonly niveles = computed(() => {
    const conteo = new Map<string, number>();
    for (const { nivel } of this.avisos()) conteo.set(nivel, (conteo.get(nivel) ?? 0) + 1);
    return [...conteo].map(([nivel, cantidad]) => ({ nivel, cantidad }));
  });

  /** Avisos por hoja, en el orden en que la API los entrega. */
  protected readonly grupos = computed(() => {
    const filtro = this.filtro();
    const porHoja = new Map<string, Aviso[]>();
    for (const aviso of this.avisos()) {
      if (filtro !== null && aviso.nivel !== filtro) continue;
      const grupo = porHoja.get(aviso.hoja);
      if (grupo) grupo.push(aviso);
      else porHoja.set(aviso.hoja, [aviso]);
    }
    return [...porHoja].map(([hoja, avisos]) => ({ hoja, avisos }));
  });

  protected readonly cifras = computed(() => {
    const resumen = this.resumen();
    return resumen ? CIFRAS.map(([campo, nombre]) => ({ nombre, valor: resumen[campo] })) : [];
  });

  protected nombreNivel(nivel: string): string {
    return NOMBRES_NIVEL[nivel] ?? nivel;
  }
}
