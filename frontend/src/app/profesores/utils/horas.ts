/**
 * Lo escrito en «Horas por bloque», para enviarlo: si se lee como número (con coma o punto
 * decimal, también con signo menos), como número; si no, tal como se escribió. No decide si vale: el error es el `mensaje`
 * del 422 de la API (specs/interfaz-ajustes, punto 5; 13h, pedido 4).
 */
export function leerHoras(texto: string): number | string {
  const limpio = texto.trim();
  if (!/^-?\d+([.,]\d+)?$/.test(limpio)) return limpio;
  const n = Number(limpio.replace(',', '.'));
  // Muy largo, Number da Infinity, que JSON envía como null («no cambiar» para la API): va como texto.
  return Number.isFinite(n) ? n : limpio;
}
