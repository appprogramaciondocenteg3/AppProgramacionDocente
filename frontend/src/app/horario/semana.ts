import { Component, computed, input, signal } from '@angular/core';
import { tono } from '../comun/tono';
import { Catalogo, Entrada, Sala } from '../escenario/escenario';

const DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes'];
const BLOQUES = [
  { texto: '1 - 2', horas: '08:50 – 10:00' },
  { texto: '3 - 4', horas: '10:10 – 11:20' },
  { texto: '5 - 6', horas: '11:30 – 12:40' },
  { texto: '7 - 8', horas: '12:50 – 14:00' },
  { texto: '9 - 10', horas: '15:00 – 16:10' },
  { texto: '11 - 12', horas: '16:20 – 17:30' },
  { texto: '13 - 14', horas: '17:40 – 18:50' },
];
const ACTIVIDADES: Record<string, string> = {
  CATEDRA: 'Cátedra',
  AYUDANTIA: 'Ayudantía',
  TALLER: 'Taller',
  LABORATORIO: 'Laboratorio',
};

/** El nombre de un bloque de la API (0 a 34): 8 → «Martes 3 - 4». */
export function nombreBloque(bloque: number): string {
  return `${DIAS[Math.floor(bloque / BLOQUES.length)]} ${BLOQUES[bloque % BLOQUES.length].texto}`;
}

/** El nombre de la sala por su columna; si no está, el texto que traía la celda. */
export function nombreSala(salas: Sala[], columna: number, texto = ''): string {
  return salas.find((s) => s.columna === columna + 1)?.nombre ?? texto;
}

/**
 * La semana de 7 bloques por 5 días (R-UI-01, modo normal). En celular se ve un día a la vez.
 * Los textos vienen del archivo importado: van siempre interpolados.
 *
 * Origen: PF_App.html › pintarGrilla (sin filtros, marcas ni clics: 16c y 16d)
 */
@Component({
  selector: 'app-semana',
  templateUrl: './semana.html',
  styleUrl: './semana.css',
})
export class Semana {
  readonly catalogo = input.required<Catalogo>();
  readonly salas = input.required<Sala[]>();

  protected readonly dias = DIAS;
  /** El día que se ve en celular. En una pantalla ancha se ven los cinco. */
  protected readonly dia = signal(0);

  protected readonly filas = computed(() => {
    const { entradas, cursoParalelos } = this.catalogo();
    const asignaturaDe = new Map<string, string>();
    for (const [asignatura, paralelos] of Object.entries(cursoParalelos)) {
      for (const p of paralelos) asignaturaDe.set(p, asignatura);
    }
    const porBloque = new Map<number, Entrada[]>();
    for (const e of entradas) {
      const clases = porBloque.get(e.bloque);
      if (clases) clases.push(e);
      else porBloque.set(e.bloque, [e]);
    }

    return BLOQUES.map((bloque, b) => ({
      ...bloque,
      celdas: DIAS.map((_, d) =>
        (porBloque.get(d * BLOQUES.length + b) ?? [])
          .sort((x, y) => (x.paralelo < y.paralelo ? -1 : x.paralelo > y.paralelo ? 1 : 0))
          .map((e) => ({
            paralelo: e.paralelo,
            actividad: ACTIVIDADES[e.actividad] ?? e.actividad,
            sala: nombreSala(this.salas(), e.columna, e.sala),
            replica: e.replica,
            color: tono(asignaturaDe.get(e.paralelo) ?? e.paralelo),
          })),
      ),
    }));
  });
}
