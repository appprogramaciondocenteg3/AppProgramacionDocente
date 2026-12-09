// Formato de cifras y colores, copiados del código antiguo (que ya es JavaScript).

/**
 * Cifra por semestre con un decimal y coma: 2.35 → «2,4»; 25700.5 → «25.700,5». «≈0» distingue
 * «casi nada» de «nada». Origen: PF_Todo.gs › pfFmt_ (R-MET-07)
 */
export function fmt(x: unknown): string {
  const n = Number(x) || 0;
  if (n === 0) return '0';
  // Simétrico: Math.round(-23.5) da -23, y -2,35 debe verse como -2,4 igual que 2,35 como 2,4.
  const r = ((n < 0 ? -1 : 1) * Math.round(Math.abs(n) * 10)) / 10;
  if (r === 0) return '≈0';
  const partes = String(Math.abs(r)).split('.');
  return (r < 0 ? '-' : '') + miles(partes[0]) + (partes[1] ? ',' + partes[1] : '');
}

/** «25700» → «25.700». Origen: PF_Todo.gs › pfMiles_ */
export function miles(n: string | number): string {
  return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

/** Con signo: «+1,5», «-0,3», «0». Origen: PF_App.html › signo */
export function signo(x: number): string {
  const t = fmt(x);
  return x > 0 && t !== '≈0' ? '+' + t : t;
}

export const TONOS = [
  '#cfdcf3', '#d3ead0', '#f5d5c6', '#e2d3f0', '#f1e2b3', '#c8e7e4',
  '#f2cddb', '#dde3c2', '#d7d9e6', '#f0d9c4', '#c9e0f0', '#e8d0c9',
];

/** Color de una asignatura (R-UI-04). Origen: PF_App.html › tono */
export function tono(curso: string): string {
  let h = 0;
  for (let i = 0; i < curso.length; i++) h = (h * 31 + curso.charCodeAt(i)) % 9973;
  return TONOS[h % TONOS.length];
}
