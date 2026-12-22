import {
  AlumnosEnComun,
  Conflicto,
  Entrada,
  Falla,
  SalaLibre,
  Simulacion,
  Sugerencias,
} from '../../escenario/interfaces/escenario';
import { nombreBloque } from '../../shared/utils/bloques';

/** Lo que la semana y el panel leen de una verificación: la de mover o la de agregar. */
export type Verificacion = Pick<
  Simulacion,
  'antes' | 'despues' | 'delta' | 'deltaVentanas' | 'deltaDesbalance'
>;

/** Un bloque de la semana, visto como destino de la clase que se mueve o que se agrega. */
export interface Destino<V extends Verificacion = Simulacion> {
  bloque: number;
  nombre: string;
  tipo: 'origen' | 'bloqueado' | 'libre';
  /** Por qué está bloqueado. */
  motivo: string;
  /** La diferencia estimada de alumnos con choque, ya dividida por las réplicas. */
  estimado: number;
  /**
   * La API no estima este bloque (al agregar a un paralelo sin clases o sin inscritos): `estimado`
   * no vale nada y se dice «sin estimar», nunca 0.
   */
  sinEstimar: boolean;
  /** Cuántos alumnos con choque quedarían, estimado y ya dividido. `null` si la API no lo trae. */
  quedarian: number | null;
  /** La simulación completa, repartiendo a todos. `null` si todavía no se verifica. */
  verificado: V | null;
  /** Cuántas salas libres tiene. `null` si todavía no se sabe. */
  libres: number | null;
  /** Tiene salas libres, pero la API dice que en ninguna cabe la matrícula. Avisa, no bloquea. */
  sinCupo: boolean;
  /** Lo que hay que aceptar para mover ahí: el profesor no está disponible. */
  avisos: Conflicto[];
  /**
   * Lo único que lo impide es la clave protegida, que un administrador puede autorizar: su texto. Se
   * elige como los libres, pero hay que confirmar la excepción (specs/interfaz-ingreso).
   */
  excepcion?: string;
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
    const duros = s.conflictosDetallados.filter((x) => x.tipo === 'duro');
    const excepcion =
      s.bloqueado && duros.length && duros.every((x) => x.codigo === 'clave_protegida')
        ? duros[0].texto
        : undefined;
    const bloqueado = s.bloqueado && !excepcion;
    const motivo = bloqueado
      ? (s.motivo ?? '')
      : (c.rechazados.get(s.idHasta)?.mensaje ??
        (salas?.length === 0 ? 'No hay salas libres' : ''));
    return {
      bloque: s.idHasta,
      nombre: nombreBloque(s.idHasta),
      tipo: bloqueado || motivo ? 'bloqueado' : 'libre',
      motivo,
      estimado: s.deltaAlumnosConChoque / replicas,
      sinEstimar: false,
      quedarian:
        typeof s.alumnosConChoqueDespues === 'number' ? s.alumnosConChoqueDespues / replicas : null,
      verificado: c.simulaciones.get(claveSimulacion(s.idHasta, 'repartir')) ?? null,
      libres: salas?.length ?? null,
      sinCupo: !!salas?.length && salas.every((x) => x.cabe === false),
      avisos: s.conflictosDetallados.filter((x) => x.codigo === 'no_disponible'),
      ...(excepcion && { excepcion }),
    };
  });
  const suyos = new Set(entradas.filter((e) => e.paralelo === clase.paralelo).map((e) => e.bloque));
  const propios = [...suyos].map((bloque): Destino => ({
    bloque,
    nombre: nombreBloque(bloque),
    tipo: bloque === clase.bloque ? 'origen' : 'bloqueado',
    motivo: bloque === clase.bloque ? '' : `${clase.paralelo} ya tiene clase aquí`,
    estimado: 0,
    sinEstimar: false,
    quedarian: null,
    verificado: null,
    libres: null,
    sinCupo: false,
    avisos: [],
  }));
  return [...posibles, ...propios];
}

/** La diferencia que se muestra: la verificada o, si no hay, la estimada. */
export const diferencia = (d: Destino<Verificacion>) => d.verificado?.delta ?? d.estimado;

/** Como las celdas del V4: los avisos mandan sobre el efecto. Una diferencia que se lee «≈0» es igual. */
export function efecto(d: Destino<Verificacion>): 'aviso' | 'mejora' | 'peor' | 'igual' {
  if (d.avisos.length || d.sinCupo || d.excepcion) return 'aviso';
  if (d.sinEstimar && !d.verificado) return 'igual';
  const delta = diferencia(d);
  if (Math.abs(delta) < 0.05) return 'igual';
  return delta < 0 ? 'mejora' : 'peor';
}

/** Una clase que comparte alumnos con la que se mueve. `alumnos`, ya dividido por las réplicas. */
export interface Comun {
  paralelo: string;
  alumnos: number;
}

/**
 * Las clases de cada bloque que comparten alumnos con la que se mueve, en toda la semana: también
 * las que el filtro no muestra. Divide por las réplicas aquí, una sola vez. Las réplicas de sala no
 * se repiten: un paralelo va una vez por bloque.
 *
 * Origen: PF_App.html › pintarGrilla (modo mover, «⚠ n» con `mov.comunes`)
 */
export function comunesPorBloque(
  entradas: Entrada[],
  { comunes, replicas, paralelo }: AlumnosEnComun,
): ReadonlyMap<number, Comun[]> {
  const alumnos = new Map(comunes.map((c) => [c.paralelo, c.alumnos / replicas]));
  const porBloque = new Map<number, Comun[]>();
  for (const e of entradas) {
    const n = alumnos.get(e.paralelo);
    if (n === undefined || e.paralelo === paralelo) continue;
    const lista = porBloque.get(e.bloque) ?? [];
    if (lista.some((c) => c.paralelo === e.paralelo)) continue;
    lista.push({ paralelo: e.paralelo, alumnos: n });
    porBloque.set(e.bloque, lista);
  }
  return porBloque;
}
