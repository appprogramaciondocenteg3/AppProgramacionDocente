import { Entrada } from '../../escenario/interfaces/escenario';
import { comunesPorBloque } from './destinos';

// Datos inventados.
const entrada = (paralelo: string, bloque: number, datos: Partial<Entrada> = {}): Entrada => ({
  paralelo,
  bloque,
  actividad: 'CATEDRA',
  profesor: '',
  sala: 'S',
  salaVisible: 'S',
  pideA3: false,
  profesores: [],
  texto: paralelo,
  fila: 2,
  columna: 3,
  replica: false,
  columnaReal: null,
  est: null,
  ...datos,
});

describe('comunesPorBloque', () => {
  const entradas = [
    entrada('AAA-01', 0),
    entrada('BBB-01', 0),
    entrada('BBB-01', 0, { columna: 4, replica: true, columnaReal: 3 }),
    entrada('BBB-01', 9),
    entrada('CCC-01', 9),
    entrada('DDD-01', 9),
  ];

  it('pone cada clase que comparte alumnos en sus bloques, una vez y dividida por las réplicas', () => {
    const r = comunesPorBloque(entradas, {
      version: 1,
      replicas: 4,
      paralelo: 'AAA-01',
      comunes: [
        { paralelo: 'BBB-01', alumnos: 6 },
        { paralelo: 'DDD-01', alumnos: 4 },
      ],
    });
    expect([...r.entries()]).toEqual([
      [0, [{ paralelo: 'BBB-01', alumnos: 1.5 }]],
      [
        9,
        [
          { paralelo: 'BBB-01', alumnos: 1.5 },
          { paralelo: 'DDD-01', alumnos: 1 },
        ],
      ],
    ]);
  });

  it('no marca la propia clase aunque la API la trajera', () => {
    const r = comunesPorBloque(entradas, {
      version: 1,
      replicas: 1,
      paralelo: 'AAA-01',
      comunes: [{ paralelo: 'AAA-01', alumnos: 3 }],
    });
    expect(r.size).toBe(0);
  });
});
