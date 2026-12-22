import {
  CambioDistribucion,
  GrupoFuera,
  RepartoAsignatura,
} from '../../escenario/interfaces/escenario';
import { asignaturaDe, gruposPorTipo, primerasDelBloque, reservasPorTexto } from './diagnosticos';
import { repartoEnAlumnos } from '../../escenario/utils/reparto';
import { trozos } from '../../shared/utils/trozos';

const grupo = (tipo: string, texto: string): GrupoFuera => ({
  tipo,
  texto,
  motivo: '',
  curso: texto,
  celdas: [],
});

describe('Funciones de la pantalla Diagnósticos', () => {
  it('ordena los grupos de fuera como la app antigua y, dentro, por texto', () => {
    const r = gruposPorTipo([
      grupo('Otro tipo', 'X'),
      grupo('Asignaturas que no están en Asignaturas2027-1', 'ZZZ9999-1'),
      grupo('Paralelos que no están en CursosYProfes', 'BBB2002-9'),
      grupo('Paralelos que no están en CursosYProfes', 'AAA1001-3'),
      grupo('Optativos', 'OII1234-1'),
    ]);
    expect(r.map((t) => t.tipo)).toEqual([
      'Paralelos que no están en CursosYProfes',
      'Optativos',
      'Asignaturas que no están en Asignaturas2027-1',
      'Otro tipo',
    ]);
    expect(r[0].grupos.map((g) => g.texto)).toEqual(['AAA1001-3', 'BBB2002-9']);
  });

  it('agrupa las reservas por texto, en el orden en que llegan', () => {
    const r = (texto: string, bloque: number) => ({
      fila: 0,
      columna: 3,
      bloque,
      sala: 'S',
      texto,
    });
    const grupos = reservasPorTexto([
      r('RESERVADO B', 1),
      r('RESERVADO A', 2),
      r('RESERVADO B', 3),
    ]);
    expect(grupos.map((g) => [g.texto, g.celdas.map((c) => c.bloque)])).toEqual([
      ['RESERVADO B', [1, 3]],
      ['RESERVADO A', [2]],
    ]);
  });

  it('dice qué sugerencia de distribución es la primera de su bloque', () => {
    const o = (id: number) => ({ id }) as CambioDistribucion;
    expect(primerasDelBloque([o(6), o(6), o(9), o(6)])).toEqual([true, false, true, false]);
  });

  it('encuentra la asignatura de un paralelo en el catálogo', () => {
    const catalogo = { cursoParalelos: { AAA1001: ['AAA1001-01', 'AAA1001-02'] } };
    expect(asignaturaDe(catalogo as never, 'AAA1001-02')).toBe('AAA1001');
    expect(asignaturaDe(catalogo as never, 'ZZZ9999-01')).toBe('');
  });

  it('marca los resaltados de la frase y salta los que no están', () => {
    expect(
      trozos({
        texto: 'Uno. Dos tiene un solo paralelo. 2 quedan con choque.',
        resaltados: [
          { texto: 'no está', clase: null },
          { texto: 'Dos tiene un solo paralelo.', clase: null },
          { texto: '2 quedan con choque.', clase: 'peor' },
        ],
      }),
    ).toEqual([
      { texto: 'Uno. ', destacado: false, peor: false },
      { texto: 'Dos tiene un solo paralelo.', destacado: true, peor: false },
      { texto: ' ', destacado: false, peor: false },
      { texto: '2 quedan con choque.', destacado: true, peor: true },
    ]);
  });

  it('divide por las réplicas las cifras de alumnos del reparto, no las ventanas', () => {
    const r: RepartoAsignatura = {
      version: 1,
      replicas: 4,
      diagnosticos: {},
      reparto: {
        curso: 'AAA1001',
        total: 40,
        filas: [
          {
            paralelo: 'AAA1001-01',
            numero: '1',
            alumnos: 20,
            chocarian: 8,
            leConviene: 6,
            causas: [{ con: 'BBB2002-01', bloques: ['Lu 1 - 2'], alumnos: 4 }],
            ventanas: 3.5,
          },
        ],
      },
    };
    const f = repartoEnAlumnos(r).reparto!;
    expect(f.total).toBe(10);
    expect(f.filas[0]).toMatchObject({ alumnos: 5, chocarian: 2, leConviene: 1.5, ventanas: 3.5 });
    expect(f.filas[0].causas[0].alumnos).toBe(1);
    expect(r.reparto!.total).toBe(40);
  });
});
