/** Los 12 colores de la app de Sheets (PF_App.html › TONOS). Todos llevan texto en `--tinta`. */
const TONOS = [
  '#cfdcf3',
  '#d3ead0',
  '#f5d5c6',
  '#e2d3f0',
  '#f1e2b3',
  '#c8e7e4',
  '#f2cddb',
  '#dde3c2',
  '#d7d9e6',
  '#f0d9c4',
  '#c9e0f0',
  '#e8d0c9',
];

/** Color de una asignatura, el mismo que en la app de Sheets (R-UI-04). Origen: PF_App.html › tono */
export function tono(asignatura: string): string {
  let h = 0;
  for (let i = 0; i < asignatura.length; i++) h = (h * 31 + asignatura.charCodeAt(i)) % 9973;
  return TONOS[h % TONOS.length];
}
