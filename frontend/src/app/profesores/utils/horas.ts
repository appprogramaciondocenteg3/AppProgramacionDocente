/**
 * Lo escrito en «Horas por bloque», como número: acepta coma o punto decimal. `null` si no es un
 * número mayor que 0: la API lo pide como número y su 422 de validación no trae un mensaje que se
 * pueda mostrar (specs/interfaz-profesores, PROP 3 y pedido 1).
 */
export function leerHoras(texto: string): number | null {
  const limpio = texto.trim();
  if (!/^\d+([.,]\d+)?$/.test(limpio)) return null;
  const n = Number(limpio.replace(',', '.'));
  return n > 0 ? n : null;
}
