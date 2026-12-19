import { Entrada, EstimacionAgregar, SalaLibre } from '../../escenario/interfaces/escenario';
import {
  armarDestinosAgregar,
  bloquesPosibles,
  listaCandidatos,
  matriculaDe,
  primeraActividad,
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
const estimacion = (bloques: EstimacionAgregar['bloques']): EstimacionAgregar => ({
  version: 2,
  replicas: 7,
  paralelo: 'AAA1001-02',
  existente: true,
  bloques,
});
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
      salas: new Map(),
      simulaciones: new Map(),
      rechazados: new Map(),
    };
    expect(armarDestinosAgregar('AAA1001-02', ENTRADAS, c)).toEqual([]);
  });

  it('la estimación ya viene dividida: no se vuelve a dividir; los suyos van bloqueados', () => {
    const destinos = armarDestinosAgregar('AAA1001-02', ENTRADAS, {
      estimacion: estimacion([
        { bloque: 0, alumnos: 0.55 },
        { bloque: 1, alumnos: 0 },
        { bloque: 2, alumnos: 3 },
      ]),
      salas: new Map([
        [0, [libre(4)]],
        [1, []],
        [2, [libre(4, false), libre(9, false)]],
      ]),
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
    const destinos = armarDestinosAgregar('AAA1001-02', ENTRADAS, {
      estimacion: estimacion(null),
      salas: new Map(),
      simulaciones: new Map(),
      rechazados: new Map([[5, { codigo: 'movimiento_invalido', mensaje: 'No está en la hoja.' }]]),
    });
    // Los 35 menos los dos que ya ocupa, y después esos dos.
    expect(destinos.length).toBe(35);
    const libres = destinos.filter((d) => d.tipo === 'libre');
    expect(libres.length).toBe(32);
    expect(libres.every((d) => d.sinEstimar)).toBe(true);
    expect(destinos.find((d) => d.bloque === 5)).toMatchObject({
      tipo: 'bloqueado',
      motivo: 'No está en la hoja.',
    });
  });
});

describe('bloquesPosibles', () => {
  it('con estimación, los que trae; sin ella, todos menos los suyos', () => {
    expect(
      bloquesPosibles('AAA1001-02', ENTRADAS, estimacion([{ bloque: 7, alumnos: 0 }])),
    ).toEqual([7]);
    const todos = bloquesPosibles('AAA1001-02', ENTRADAS, estimacion(null));
    expect(todos.length).toBe(33);
    expect(todos).not.toContain(10);
    expect(todos).toContain(3); // otro paralelo ahí no lo impide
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
