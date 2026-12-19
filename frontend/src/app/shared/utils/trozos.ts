import { ChoqueMallaAlumnos } from '../../escenario/interfaces/escenario';

/**
 * La frase de un choque de malla en trozos, con los `resaltados` marcados. Un resaltado que no
 * está en la frase no se marca.
 */
export function trozos(
  malla: Pick<ChoqueMallaAlumnos, 'texto' | 'resaltados'>,
): { texto: string; destacado: boolean; peor: boolean }[] {
  const salida: { texto: string; destacado: boolean; peor: boolean }[] = [];
  let resto = malla.texto;
  for (const r of malla.resaltados) {
    const i = r.texto ? resto.indexOf(r.texto) : -1;
    if (i < 0) continue;
    if (i > 0) salida.push({ texto: resto.slice(0, i), destacado: false, peor: false });
    salida.push({ texto: r.texto, destacado: true, peor: r.clase === 'peor' });
    resto = resto.slice(i + r.texto.length);
  }
  if (resto) salida.push({ texto: resto, destacado: false, peor: false });
  return salida;
}
