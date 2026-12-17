import {
  Conflicto,
  Entrada,
  Falla,
  SalaLibre,
  Simulacion,
  Sugerencias,
} from '../../escenario/interfaces/escenario';
import { nombreBloque } from '../../shared/utils/bloques';

/** Un bloque de la semana, visto como destino de la clase que se mueve. */
export interface Destino {
  bloque: number;
  nombre: string;
  tipo: 'origen' | 'bloqueado' | 'libre';
  /** Por qué está bloqueado. */
  motivo: string;
  /** La diferencia estimada de alumnos con choque, ya dividida por las réplicas. */
  estimado: number;
  /** La simulación completa, repartiendo a todos. `null` si todavía no se verifica. */
  verificado: Simulacion | null;
  /** Cuántas salas libres tiene. `null` si todavía no se sabe. */
  libres: number | null;
  /** Lo que hay que aceptar para mover ahí: el profesor no está disponible. */
  avisos: Conflicto[];
}

/** Lo que se sabe de los destinos de una clase. */
export interface Conocido {
  sugerencias: Sugerencias;
  salas: ReadonlyMap<number, SalaLibre[]>;
  /** Por `claveSimulacion`. */
  simulaciones: ReadonlyMap<string, Simulacion>;
  /** Los destinos que la API rechazó al simular. */
  rechazados: ReadonlyMap<number, Falla>;
}

export const claveSimulacion = (bloque: number, forma: Simulacion['forma']) => `${bloque}-${forma}`;

/**
 * Los 35 bloques: primero los de la API, en su orden, y después el de origen y los que el paralelo ya
 * ocupa, que la API no trae.
 */
export function armarDestinos(clase: Entrada, entradas: Entrada[], c: Conocido): Destino[] {
  const { replicas, sugerencias } = c.sugerencias;
  const posibles = sugerencias.map((s): Destino => {
    const salas = c.salas.get(s.idHasta);
    const motivo = s.bloqueado
      ? (s.motivo ?? '')
      : (c.rechazados.get(s.idHasta)?.mensaje ??
        (salas?.length === 0 ? 'No hay salas libres' : ''));
    return {
      bloque: s.idHasta,
      nombre: nombreBloque(s.idHasta),
      tipo: s.bloqueado || motivo ? 'bloqueado' : 'libre',
      motivo,
      estimado: s.deltaAlumnosConChoque / replicas,
      verificado: c.simulaciones.get(claveSimulacion(s.idHasta, 'repartir')) ?? null,
      libres: salas?.length ?? null,
      avisos: s.conflictosDetallados.filter((x) => x.codigo === 'no_disponible'),
    };
  });
  const suyos = new Set(entradas.filter((e) => e.paralelo === clase.paralelo).map((e) => e.bloque));
  const propios = [...suyos].map((bloque): Destino => ({
    bloque,
    nombre: nombreBloque(bloque),
    tipo: bloque === clase.bloque ? 'origen' : 'bloqueado',
    motivo: bloque === clase.bloque ? '' : `${clase.paralelo} ya tiene clase aquí`,
    estimado: 0,
    verificado: null,
    libres: null,
    avisos: [],
  }));
  return [...posibles, ...propios];
}

/** La diferencia que se muestra: la verificada o, si no hay, la estimada. */
export const diferencia = (d: Destino) => d.verificado?.delta ?? d.estimado;

/** Como las celdas del V4: los avisos mandan sobre el efecto. Una diferencia que se lee «≈0» es igual. */
export function efecto(d: Destino): 'aviso' | 'mejora' | 'peor' | 'igual' {
  if (d.avisos.length) return 'aviso';
  const delta = diferencia(d);
  if (Math.abs(delta) < 0.05) return 'igual';
  return delta < 0 ? 'mejora' : 'peor';
}
