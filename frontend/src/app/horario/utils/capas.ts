import {
  AlumnosConClase,
  Catalogo,
  ChoqueMallaTodos,
  Combinacion,
  Combinaciones,
  Diagnosticos,
  GenesisLibres,
} from '../../escenario/interfaces/escenario';
import { asignaturasPorParalelo } from './filtros';

/**
 * Lo que la semana y el detalle muestran de los diagnósticos (specs/interfaz-diagnosticos-semana).
 * Solo se ordena, se cuenta lo que trae la API y se divide por las réplicas: ninguna cifra nueva.
 */

/**
 * Los bloques donde más de una clase pide A3, con los paralelos que la piden.
 * Origen: PF_App.html › pintarGrilla («A3 pedida n veces»)
 */
export function a3Repetida(diagnosticos: Diagnosticos | null): Map<number, string[]> {
  return new Map(
    (diagnosticos?.a3 ?? [])
      .filter((b) => b.clases.length > 1)
      .map((b) => [b.bloque, b.clases.map((c) => c.paralelo)]),
  );
}

/**
 * Cuántas salas Génesis libres hay en cada bloque. Un bloque que la API no trae (no está en la
 * grilla) tiene 0, como en la app antigua.
 * Origen: PF_App.html › pintarGrilla («Génesis libres»)
 */
export function genesisPorBloque(genesis: GenesisLibres): Map<number, number> {
  return new Map(genesis.bloques.map((b) => [b.bloque, b.salas.length]));
}

/** «Alumnos con clase» en alumnos, con la parte del total que tiene clase en cada bloque. */
export interface ConClase {
  total: number;
  porBloque: Map<number, { alumnos: number; parte: number }>;
}

/**
 * «Alumnos con clase» dividido por las réplicas: **el único lugar donde se divide**. La parte es
 * el cociente de dos cifras de la API y no depende de las réplicas.
 * Origen: PF_App.html › alumnosConClase (la cuenta la hace la API)
 */
export function conClaseEnAlumnos(r: AlumnosConClase): ConClase {
  const total = r.total / r.replicas;
  return {
    total,
    porBloque: new Map(
      r.porBloque.map((b) => [
        b.bloque,
        { alumnos: b.alumnos / r.replicas, parte: r.total ? b.alumnos / r.total : 0 },
      ]),
    ),
  };
}

/**
 * Los choques de malla donde está el paralelo, los que no tienen alternativa primero.
 * Origen: PF_App.html › pintarDetalleClase («¿Coincide en algún bloque con otra asignatura…?»)
 */
export function mallaDelParalelo(malla: ChoqueMallaTodos[], paralelo: string): ChoqueMallaTodos[] {
  const suyos = malla.filter((x) => x.a === paralelo || x.b === paralelo);
  return [...suyos.filter((x) => x.sinAlternativa), ...suyos.filter((x) => !x.sinAlternativa)];
}

/**
 * Los paralelos de una combinación como van en la dirección (`?combinacion=A-01,B-02`), sin
 * vacíos ni repetidos. `[]` si no hay.
 */
export function leerCombinacion(texto: string | undefined): string[] {
  return [
    ...new Set(
      (texto ?? '')
        .split(',')
        .map((p) => p.trim())
        .filter(Boolean),
    ),
  ];
}

/** Las asignaturas de esos paralelos, sin repetir, para pedir `/combinaciones`. */
export function asignaturasDeParalelos(catalogo: Catalogo, paralelos: string[]): string[] {
  const asignatura = asignaturasPorParalelo(catalogo);
  return [...new Set(paralelos.map((p) => asignatura.get(p)).filter((a) => a !== undefined))];
}

/**
 * Entre las mejores combinaciones, la que tiene esos mismos paralelos, con su número (desde 1).
 * `null` si ya no está entre ellas.
 */
export function buscarCombinacion(
  r: Combinaciones,
  paralelos: string[],
): { numero: number; combinacion: Combinacion } | null {
  const buscados = new Set(paralelos);
  const i = r.combinaciones.mejores.findIndex(
    (m) => m.paralelos.length === buscados.size && m.paralelos.every((p) => buscados.has(p)),
  );
  return i < 0 ? null : { numero: i + 1, combinacion: r.combinaciones.mejores[i] };
}
