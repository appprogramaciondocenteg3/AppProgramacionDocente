import { Entrada, EstimacionAgregar, SalaLibre } from '../../escenario/interfaces/escenario';
import {
  armarDestinosAgregar,
  impedimentosPorBloque,
  listaCandidatos,
  matriculaDe,
  primeraActividad,
  profesorDeLaClase,
} from './agregar';

// Datos inventados.
const entrada = (paralelo: string, bloque: number, datos: Partial<Entrada> = {}): Entrada => ({
  paralelo,
  bloque,
  actividad: 'CATEDRA',
  profesor: '',
  sala: 'IBC 2-C',
  salaVisible: 'IBC 2-C',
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
const ENTRADAS = [
  entrada('AAA1001-02', 10, { est: null }),
  entrada('AAA1001-02', 10, { replica: true, est: 99 }),
  entrada('AAA1001-02', 15, { est: 20 }),
  entrada('BBB2002-01', 3),
];
const libre = (columna: number, cabe = true): SalaLibre => ({
  columna,
  nombre: `Sala ${columna}`,
  capacidad: 40,
  genesis: false,
  misma: false,
  cabe,
});
const SIN_PROFESOR = { profesores: [], conflictos: [] };
const estimacion = (
  bloques: EstimacionAgregar['bloques'],
  salasLibres: EstimacionAgregar['salasLibres'] = [],
  profesorDeLaClase: EstimacionAgregar['profesorDeLaClase'] = {},
): EstimacionAgregar => ({
  version: 2,
  replicas: 7,
  paralelo: 'AAA1001-02',
  existente: true,
  bloques,
  salasLibres,
  profesorDeLaClase,
});
const ocupado = {
  codigo: 'ocupado',
  tipo: 'duro',
  texto: 'ANA PEREZ ya hace clases en ese bloque (BBB2002-01)',
  profesor: 'ANA PEREZ',
  paralelos: ['BBB2002-01'],
};
const noDisponible = {
  codigo: 'no_disponible',
  tipo: 'blando',
  texto: 'ANA PEREZ no está disponible en ese bloque',
  profesor: 'ANA PEREZ',
};
const PROFESOR = {
  CATEDRA: {
    profesores: ['ANA PEREZ'],
    conflictos: [
      { bloque: 0, conflictos: [ocupado] },
      { bloque: 2, conflictos: [noDisponible] },
      // En un bloque que ya ocupa: la API lo trae, el panel no lo cuenta.
      { bloque: 10, conflictos: [noDisponible] },
    ],
  },
  AYUDANTIA: SIN_PROFESOR,
  TALLER: SIN_PROFESOR,
  LABORATORIO: SIN_PROFESOR,
};
const candidato = (faltan: Record<string, number>, mallas = 'presente') => ({
  paralelo: 'AAA1001-02',
  texto: 'AAA1001-2',
  asignatura: 'AAA1001',
  faltan,
  totalFaltante: 0,
  mallas,
});

describe('armarDestinosAgregar', () => {
  it('sin la estimación todavía, no hay destinos', () => {
    const c = {
      estimacion: null,
      actividad: 'CATEDRA',
      simulaciones: new Map(),
      rechazados: new Map(),
    };
    expect(armarDestinosAgregar('AAA1001-02', ENTRADAS, c)).toEqual([]);
  });

  it('la estimación ya viene dividida: no se vuelve a dividir; los suyos van bloqueados', () => {
    const destinos = armarDestinosAgregar('AAA1001-02', ENTRADAS, {
      estimacion: estimacion(
        [
          { bloque: 0, alumnos: 0.55 },
          { bloque: 1, alumnos: 0 },
          { bloque: 2, alumnos: 3 },
        ],
        [
          { bloque: 0, salas: [libre(4)] },
          { bloque: 1, salas: [] },
          { bloque: 2, salas: [libre(4, false), libre(9, false)] },
        ],
      ),
      actividad: 'CATEDRA',
      simulaciones: new Map(),
      rechazados: new Map(),
    });
    expect(destinos.map((d) => [d.bloque, d.tipo, d.estimado, d.libres, d.motivo])).toEqual([
      [0, 'libre', 0.55, 1, ''],
      [1, 'bloqueado', 0, 0, 'No hay salas libres'],
      [2, 'libre', 3, 2, ''],
      [10, 'bloqueado', 0, null, 'AAA1001-02 ya tiene clase aquí'],
      [15, 'bloqueado', 0, null, 'AAA1001-02 ya tiene clase aquí'],
    ]);
    expect(destinos.every((d) => !d.sinEstimar && d.quedarian === null)).toBe(true);
    expect(destinos[2].sinCupo).toBe(true);
  });

  it('con `bloques: null` cada bloque dice que no se estima, y un rechazo lo bloquea', () => {
    // Los de la grilla que no ocupa (sin el 10, el 15 ni el 20, que la grilla no tiene).
    const enGrilla = Array.from({ length: 35 }, (_, b) => b).filter(
      (b) => ![10, 15, 20].includes(b),
    );
    const destinos = armarDestinosAgregar('AAA1001-02', ENTRADAS, {
      estimacion: estimacion(
        null,
        enGrilla.map((bloque) => ({ bloque, salas: [libre(4)] })),
      ),
      actividad: 'CATEDRA',
      simulaciones: new Map(),
      rechazados: new Map([[5, { codigo: 'sin_sala_libre', mensaje: 'No quedó sala.' }]]),
    });
    // Los 32 de `salasLibres` y después los dos que ya ocupa; el 20 no es destino.
    expect(destinos.length).toBe(34);
    expect(destinos.find((d) => d.bloque === 20)).toBeUndefined();
    const libres = destinos.filter((d) => d.tipo === 'libre');
    expect(libres.length).toBe(31);
    expect(libres.every((d) => d.sinEstimar)).toBe(true);
    expect(destinos.find((d) => d.bloque === 5)).toMatchObject({
      tipo: 'bloqueado',
      motivo: 'No quedó sala.',
    });
  });

  it('los impedimentos del profesor del tipo elegido van como avisos y no bloquean', () => {
    const conocido = (actividad: string) => ({
      estimacion: estimacion(
        [0, 1, 2].map((bloque) => ({ bloque, alumnos: 0 })),
        [0, 1, 2].map((bloque) => ({ bloque, salas: [libre(4)] })),
        PROFESOR,
      ),
      actividad,
      simulaciones: new Map(),
      rechazados: new Map(),
    });
    const catedra = armarDestinosAgregar('AAA1001-02', ENTRADAS, conocido('CATEDRA'));
    expect(catedra.slice(0, 3).map((d) => [d.tipo, d.avisos.map((a) => a.codigo)])).toEqual([
      ['libre', ['ocupado']],
      ['libre', []],
      ['libre', ['no_disponible']],
    ]);
    // Otro tipo, con lo mismo que ya llegó: sin avisos.
    const ayudantia = armarDestinosAgregar('AAA1001-02', ENTRADAS, conocido('AYUDANTIA'));
    expect(ayudantia.every((d) => !d.avisos.length)).toBe(true);
  });
});

describe('profesorDeLaClase', () => {
  const e = estimacion(
    null,
    [0, 1, 2].map((bloque) => ({ bloque, salas: [] })),
    PROFESOR,
  );

  it('nombra al profesor y cuenta los bloques posibles donde no puede o ya hace clases', () => {
    expect(profesorDeLaClase(e, 'CATEDRA')).toEqual({
      profesores: ['ANA PEREZ'],
      noPuede: 1,
      ocupado: 1,
    });
    expect(profesorDeLaClase(e, 'TALLER')).toEqual({ profesores: [], noPuede: 0, ocupado: 0 });
    expect(profesorDeLaClase(null, 'CATEDRA')).toBeNull();
  });

  it('los impedimentos por bloque, del tipo pedido', () => {
    expect(impedimentosPorBloque(e, 'CATEDRA').get(2)).toEqual([noDisponible]);
    expect(impedimentosPorBloque(e, 'TALLER').size).toBe(0);
  });
});

describe('lo que se muestra de un candidato', () => {
  it('el primer tipo que falta, en el orden de la API; si no falta ninguno, cátedra', () => {
    expect(primeraActividad(candidato({ AYUDANTIA: 2, CATEDRA: 2 }))).toBe('AYUDANTIA');
    expect(primeraActividad(candidato({ CATEDRA: 0, LABORATORIO: 2 }))).toBe('LABORATORIO');
    expect(primeraActividad(candidato({}, 'ausente'))).toBe('CATEDRA');
  });

  it('la matrícula es la de su primera clase que la trae, sin contar réplicas', () => {
    expect(matriculaDe('AAA1001-02', ENTRADAS)).toBe(20);
    expect(matriculaDe('ZZZ9999-01', ENTRADAS)).toBeNull();
  });

  it('sin clases primero, después a los que les faltan horas; prestación aparte', () => {
    const lista = listaCandidatos({
      version: 1,
      sinHorario: [{ ...candidato({ CATEDRA: 4, TALLER: 0 }), paralelo: 'BBB2002-02' }],
      faltanHoras: [candidato({ AYUDANTIA: 1.5 })],
      prestacionSinHorario: [{ ...candidato({}, 'ausente'), paralelo: 'PPP9009-01' }],
    });
    expect(lista.propios.map((x) => [x.candidato.paralelo, x.sinClases, x.faltan])).toEqual([
      ['BBB2002-02', true, [{ tipo: 'cátedra', horas: 4 }]],
      ['AAA1001-02', false, [{ tipo: 'ayudantía', horas: 1.5 }]],
    ]);
    expect(lista.prestacion.map((x) => [x.candidato.paralelo, x.faltan])).toEqual([
      ['PPP9009-01', []],
    ]);
  });
});
