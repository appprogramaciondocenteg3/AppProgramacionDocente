import {
  CambioDistribucion,
  Catalogo,
  ChoqueMallaAlumnos,
  Diagnosticos,
  GrupoFuera,
  RepartoAsignatura,
  Reserva,
} from '../../escenario/interfaces/escenario';

/** El orden de los grupos de «fuera de la planilla» en la app antigua. */
const ORDEN_FUERA = [
  'Paralelos que no están en CursosYProfes',
  'Servicio con otra numeración que CursosYProfes',
  'Optativos',
  'Asignaturas que no están en',
  'Reservas y textos sueltos',
];

/**
 * Los grupos de «fuera de la planilla» por tipo, en el orden de la app antigua; dentro de cada
 * tipo, por texto. Un tipo que no se conoce va al final.
 * Origen: PF_App.html › htmlFueraDePlanilla
 */
export function gruposPorTipo(grupos: GrupoFuera[]): { tipo: string; grupos: GrupoFuera[] }[] {
  const posicion = (tipo: string) => {
    const i = ORDEN_FUERA.findIndex((t) => tipo.startsWith(t));
    return i < 0 ? ORDEN_FUERA.length : i;
  };
  const tipos = [...new Set(grupos.map((g) => g.tipo))].sort(
    (a, b) => posicion(a) - posicion(b) || (a < b ? -1 : a > b ? 1 : 0),
  );
  return tipos.map((tipo) => ({
    tipo,
    grupos: grupos
      .filter((g) => g.tipo === tipo)
      .sort((a, b) => (a.texto < b.texto ? -1 : a.texto > b.texto ? 1 : 0)),
  }));
}

/**
 * Las reservas agrupadas por su texto, en el orden en que llegan: la API las borra por texto
 * (`eliminarVarios`, `reservas`), así que se marcan de a un texto con todas sus celdas.
 */
export function reservasPorTexto(reservas: Reserva[]): { texto: string; celdas: Reserva[] }[] {
  const grupos = new Map<string, Reserva[]>();
  for (const r of reservas) grupos.set(r.texto, [...(grupos.get(r.texto) ?? []), r]);
  return [...grupos].map(([texto, celdas]) => ({ texto, celdas }));
}

/**
 * Si cada sugerencia de distribución es la primera de su bloque. Las siguientes del mismo bloque
 * suponen aplicadas las anteriores (la API las calcula en cadena): solo la primera se aplica sola.
 */
export function primerasDelBloque(sugerencias: CambioDistribucion[]): boolean[] {
  return sugerencias.map((o, i) => sugerencias.findIndex((x) => x.id === o.id) === i);
}

/** Los bloques distintos de una lista, en el orden en que aparecen. */
export function bloquesDistintos(celdas: { bloque: number }[]): number[] {
  return [...new Set(celdas.map((c) => c.bloque))];
}

/** La asignatura de un paralelo, según el catálogo; vacío si no está. */
export function asignaturaDe(catalogo: Catalogo, paralelo: string): string {
  for (const [curso, paralelos] of Object.entries(catalogo.cursoParalelos)) {
    if (paralelos.includes(paralelo)) return curso;
  }
  return '';
}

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

/**
 * Las cifras de alumnos del reparto divididas por las réplicas: es el único lugar de la pantalla
 * donde se dividen. Las ventanas son un promedio por alumno y no se dividen.
 */
export function repartoEnAlumnos(r: RepartoAsignatura): RepartoAsignatura {
  if (!r.reparto) return r;
  const R = r.replicas;
  return {
    ...r,
    reparto: {
      ...r.reparto,
      total: r.reparto.total / R,
      filas: r.reparto.filas.map((f) => ({
        ...f,
        alumnos: f.alumnos / R,
        chocarian: f.chocarian / R,
        leConviene: f.leConviene / R,
        causas: f.causas.map((c) => ({ ...c, alumnos: c.alumnos / R })),
      })),
    },
  };
}

/** Los alumnos que piden una asignatura sin paralelo: vienen en alumnos simulados. */
export function pedidosEnAlumnos(pedidos: number, replicas: number): number {
  return pedidos / replicas;
}

/**
 * Los textos de la grilla que no están en la lista del semestre, sin las reservas, que ya salen
 * como bloqueo de sala.
 */
export function fueraDeLaLista(d: Diagnosticos): string[] {
  const reservas = new Set(d.fuera.reservas.map((r) => r.texto));
  return (d.filtro?.fuera ?? []).filter((t) => !reservas.has(t));
}
