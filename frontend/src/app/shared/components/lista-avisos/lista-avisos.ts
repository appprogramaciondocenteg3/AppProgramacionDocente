import { DecimalPipe } from '@angular/common';
import { Component, computed, input, linkedSignal } from '@angular/core';
import { Aviso } from '../../../escenario/interfaces/informe';

const NOMBRES_NIVEL: Record<string, string> = {
  error: 'Impide cargar',
  salto_fila: 'Fila no cargada',
  salto_clase: 'Clase no cargada',
  advertencia: 'Para revisar',
};

/**
 * Avisos por hoja, con filtro por nivel: en el informe y en `/horario`. Solo agrupa, filtra y cuenta
 * los que entrega la API. Los textos vienen del archivo importado: van siempre interpolados.
 */
@Component({
  selector: 'app-lista-avisos',
  imports: [DecimalPipe],
  templateUrl: './lista-avisos.html',
  styleUrl: './lista-avisos.css',
})
export class ListaAvisos {
  readonly avisos = input.required<Aviso[]>();

  /** Nivel elegido en el filtro; `null` muestra todos. Vuelve a `null` con cada lista. */
  protected readonly filtro = linkedSignal<Aviso[], string | null>({
    source: this.avisos,
    computation: () => null,
  });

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

  protected nombreNivel(nivel: string): string {
    return NOMBRES_NIVEL[nivel] ?? nivel;
  }
}
