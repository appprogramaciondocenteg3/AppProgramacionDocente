import { Valor } from '../interfaces/consulta';

export interface Celda {
  texto: string;
  /** `aparte`: no es un valor de la base, sino lo que la pantalla dice de él. */
  tipo: 'texto' | 'numero' | 'aparte';
}

/**
 * Cómo se escribe un valor de la consola. La pantalla no sabe si un número es una cifra o un
 * identificador: por eso no lleva punto de miles ni se redondea a un decimal, como `| cifra`.
 */
export function celda(valor: Valor): Celda {
  if (valor === null) return { texto: 'sin dato', tipo: 'aparte' };
  if (valor === '') return { texto: '(vacío)', tipo: 'aparte' };
  if (typeof valor !== 'number') return { texto: valor, tipo: 'texto' };
  // Con 15 cifras significativas, 0.1 + 0.2 es 0,3 y no 0,30000000000000004.
  const exacto = Number.isInteger(valor) ? valor : Number(valor.toPrecision(15));
  return { texto: String(exacto).replace('.', ','), tipo: 'numero' };
}
