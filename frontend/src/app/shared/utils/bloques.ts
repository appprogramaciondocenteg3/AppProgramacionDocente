import { Entrada, Sala } from '../../escenario/interfaces/escenario';

export const DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes'];
export const BLOQUES = [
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

export const diaDe = (bloque: number) => Math.floor(bloque / BLOQUES.length);

/** El nombre de un bloque de la API (0 a 34): 8 → «Martes 3 - 4». */
export function nombreBloque(bloque: number): string {
  return `${DIAS[diaDe(bloque)]} ${BLOQUES[bloque % BLOQUES.length].texto}`;
}

/** «CATEDRA» → «Cátedra». Otra actividad se muestra como viene. */
export function nombreActividad(actividad: string): string {
  return ACTIVIDADES[actividad] ?? actividad;
}

/** El nombre de una sala por su columna desde 0, numerado si se repite. */
export function nombreSala(salas: Sala[], columna: number): string {
  return salas.find((s) => s.columna === columna + 1)?.nombreVisible ?? '';
}

/** La capacidad de la sala de una clase. `null` si la planilla no la trae o si la clase pide A3. */
export function capacidadSala(salas: Sala[], clase: Entrada): number | null {
  if (clase.pideA3) return null;
  return salas.find((s) => s.columna === clase.columna + 1)?.capacidad ?? null;
}

/**
 * La sala de una clase y, si la tiene, su réplica: «IBC 2-C (+2-B)».
 * Origen: PF_App.html › pintarGrilla y salaVisible
 */
export function salaConReplica(entradas: Entrada[], clase: Entrada): string {
  const replica = entradas.find(
    (e) => e.replica && e.fila === clase.fila && e.columnaReal === clase.columna,
  );
  return clase.salaVisible + (replica ? ` (+${replica.salaVisible.replace('IBC ', '')})` : '');
}
