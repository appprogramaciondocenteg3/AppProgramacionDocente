import { describe, expect, it } from 'vitest';
import { buscarClases, ordenar, cambio } from './objetivos';
import { Destino } from './destinos';
import { Entrada, Reparto, Diagnosticos } from '../../escenario/interfaces/escenario';
const clase = (paralelo: string, bloque = 1) => ({ paralelo, bloque }) as Entrada;
const destino = (
  bloque: number,
  delta: number,
  deltaVentanas: number,
  deltaDesbalance: number,
  aviso = false,
) =>
  ({
    bloque,
    tipo: 'libre',
    avisos: aviso ? [{}] : [],
    verificado: { delta, deltaVentanas, deltaDesbalance },
  }) as Destino;
describe('Buscar clases y comparar destinos', () => {
  it('prioriza cruces de un bloque, sin duplicar clases ni proponer cursos de servicio', () => {
    const par = (a: string, n: number, multi = false) => ({
      a,
      b: 'MAT-XX',
      servicio: false,
      alumnos: n,
      bloques: [{ idBloque: 1, alumnos: n }, ...(multi ? [{ idBloque: 2, alumnos: n }] : [])],
    });
    const r = buscarClases(
      [clase('A'), clase('B'), clase('MAT-XX')],
      'choques',
      { version: 1, replicas: 20, pares: [par('A', 80, true), par('B', 20), par('B', 30)] },
      null,
      [],
    );
    expect(r.map((c) => [c.clase.paralelo, c.valor])).toEqual([
      ['B', 1.5],
      ['A', 4],
    ]);
  });
  it('separa ventanas de diferencias de matrícula', () => {
    const r = {
      filas: [
        { paralelo: 'A', alumnos: 30, ventanas: 2 },
        { paralelo: 'B', alumnos: 12, ventanas: 5 },
      ],
    } as Reparto;
    const es = [clase('A'), clase('B')];
    expect(buscarClases(es, 'ventanas', null, null, [r])[0].clase.paralelo).toBe('B');
    expect(buscarClases(es, 'equilibrio', null, null, [r]).map((c) => c.valor)).toEqual([18]);
  });
  it('busca la clase en el bloque de indisponibilidad', () => {
    const d = {
      profesores: [
        { nombre: 'Docente', dobles: [], noDisp: [{ id: 2, clases: [{ paralelo: 'A' }] }] },
      ],
    } as unknown as Diagnosticos;
    expect(
      buscarClases([clase('A'), clase('A', 2)], 'docente', null, d, []).map((c) => c.clase.bloque),
    ).toEqual([2]);
  });
  it('ordena por la meta elegida sin alterar la lista ni confundir datos pendientes con ceros', () => {
    const ds = [
      destino(1, -1, 2, 1),
      destino(2, 0, -1, 3),
      destino(3, 0, 0, -1),
      destino(4, -3, -3, -3, true),
    ];
    expect(ordenar(ds, 'choques')[0].bloque).toBe(1);
    expect(ordenar(ds, 'ventanas')[0].bloque).toBe(2);
    expect(ordenar(ds, 'equilibrio')[0].bloque).toBe(3);
    expect(ordenar(ds, 'docente').at(-1)?.bloque).toBe(4);
    expect(cambio({ ...ds[0], verificado: null }, 'ventanas')).toBeNull();
    expect(ds.map((d) => d.bloque)).toEqual([1, 2, 3, 4]);
  });
});
