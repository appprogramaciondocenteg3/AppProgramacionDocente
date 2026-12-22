import { registerLocaleData } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { API_URL } from '../../../shared/api-url';
import { routes } from '../../../app.routes';
import {
  Analisis,
  Asignatura,
  Choques,
  Entrada,
  Escenario,
  Fotografia,
  Profesor,
} from '../../../escenario/interfaces/escenario';
import {
  SIN_FILTROS,
  buscarProfesores,
  carrerasDisponibles,
  filtrosIniciales,
  grupoTipo,
  marcarTipo,
  noPuedenEn,
  nombreComparable,
  profesoresConClases,
  semestresDisponibles,
} from '../../utils/filtros';
import { ESPERA_CHOQUES } from './horario-page';
import { conCuenta } from '../../../shared/pruebas/cuenta';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios/abc123';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados, con la forma de las respuestas a fixtures/importacion-a/planilla.xlsx.
const entrada = (datos: Partial<Entrada>): Entrada => ({
  paralelo: 'AAA1001-01',
  bloque: 0,
  actividad: 'CATEDRA',
  profesor: '',
  sala: 'IBC 2-C',
  fila: 2,
  columna: 3,
  replica: false,
  columnaReal: null,
  est: null,
  salaVisible: 'IBC 2-C',
  pideA3: false,
  profesores: [],
  texto: 'AAA1001-1',
  ...datos,
});
const asignatura = (sigla: string, datos: Partial<Asignatura>): Asignatura => ({
  asignatura: sigla,
  nombre: '',
  semestre: '',
  carreras: ['ICI'],
  tipo: 'NORMAL',
  ...datos,
});

const ANA = { profesores: ['ANA PEREZ'] };
const CCC_MARTES = entrada({
  paralelo: 'CCC3003-01',
  bloque: 8,
  fila: 10,
  profesores: ['EVA LUNA'],
  texto: 'CCC3003-1',
});
const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 1,
  catalogo: {
    entradas: [
      entrada({ ...ANA }),
      entrada({ columna: 8, salaVisible: 'IBC 2-B', replica: true, columnaReal: 3 }),
      entrada({ paralelo: 'AAA1001-02', bloque: 10, fila: 12, profesores: ['Ana  Pérez'] }),
      entrada({ paralelo: 'MAT1002-01', fila: 2, columna: 18, salaVisible: 'PISCIS 1' }),
      entrada({
        paralelo: 'BBB2002-01',
        bloque: 10,
        fila: 12,
        columna: 13,
        actividad: 'LABORATORIO',
        salaVisible: 'A3★',
        pideA3: true,
        profesores: ['ANA PEREZ', 'ZOE SIN SIGLA'],
      }),
      CCC_MARTES,
      entrada({ ...CCC_MARTES, bloque: 11, fila: 13, actividad: 'LABORATORIO' }),
      entrada({
        paralelo: 'EEE5005-01',
        bloque: 8,
        fila: 37,
        columna: 23,
        salaVisible: 'PISCIS 2',
      }),
    ],
    excluidas: [
      {
        paralelo: 'RESERVADO DECANA-TO',
        texto: 'RESERVADO DECANATO',
        curso: 'RESERVADO DECANA',
        bloque: 9,
        fila: 11,
        columna: 23,
        motivo: 'asignatura',
      },
      {
        paralelo: 'AAA1001-03',
        texto: 'AAA1001-3',
        curso: 'AAA1001',
        bloque: 14,
        fila: 16,
        columna: 3,
        motivo: 'paralelo',
      },
    ],
    cursoParalelos: {
      AAA1001: ['AAA1001-01', 'AAA1001-02'],
      MAT1002: ['MAT1002-01'],
      BBB2002: ['BBB2002-01'],
      CCC3003: ['CCC3003-01'],
      EEE5005: ['EEE5005-01'],
    },
  },
  asignaturas: [
    asignatura('AAA1001', { nombre: 'Álgebra Inventada', semestre: '1', carreras: ['INF', 'ICI'] }),
    asignatura('BBB2002', { nombre: 'Base Inventada', semestre: '2' }),
    asignatura('CCC3003', { nombre: 'Cálculo Inventado', semestre: '3' }),
    asignatura('EEE5005', { carreras: [] }),
    asignatura('MAT1002', {
      nombre: 'Matemática Inventada',
      semestre: '2',
      carreras: ['ICI', 'INF'],
      tipo: 'PRESTACION',
    }),
    asignatura('OTR7007', {
      nombre: 'Curso De Otra Escuela',
      semestre: '3',
      carreras: ['IND'],
      tipo: 'OTRAS ESCUELAS',
    }),
  ],
  profesores: [
    { sigla: 'A', nombre: 'ANA PEREZ', tipo: '', noPuede: [] },
    { sigla: 'E', nombre: 'EVA LUNA', tipo: '', noPuede: [] },
  ],
  bloquesProtegidos: [24],
  salas: [
    {
      columna: 4,
      nombre: 'IBC 2-C',
      nombreVisible: 'IBC 2-C',
      capacidad: 40,
      pool: false,
      genesis: false,
      replicaDe: null,
    },
    {
      columna: 9,
      nombre: 'IBC 2-B',
      nombreVisible: 'IBC 2-B',
      capacidad: 30,
      pool: false,
      genesis: false,
      replicaDe: null,
    },
    {
      columna: 14,
      nombre: 'LAB 1',
      nombreVisible: 'LAB 1',
      capacidad: 25,
      pool: false,
      genesis: false,
      replicaDe: null,
    },
    {
      columna: 19,
      nombre: 'PISCIS',
      nombreVisible: 'PISCIS 1',
      capacidad: null,
      pool: true,
      genesis: false,
      replicaDe: null,
    },
    {
      columna: 24,
      nombre: 'PISCIS',
      nombreVisible: 'PISCIS 2',
      capacidad: null,
      pool: true,
      genesis: false,
      replicaDe: null,
    },
  ],
  avisos: [],
  informe: {
    cargada: true,
    errores: [],
    avisos: [],
    hojas: [],
    hojasNoLeidas: [],
    aprobacion: null,
  },
  fotografia: null,
  edicion: { pendientes: [], porDeshacer: 0 },
};

const FOTOGRAFIA: Fotografia = {
  resumen: {
    alumnos: 3,
    alumnosConChoque: 1,
    porcentajeConChoque: 33.3,
    choques: 1,
    ventanasPorAlumno: 4.7,
    desbalance: 0.3,
    choquesTop: [],
  },
  replicas: 20,
  busquedaLocal: true,
};
const CON_PREDICCION: Partial<Escenario> = { version: 2, fotografia: FOTOGRAFIA };

const CHOQUES: Choques = {
  version: 2,
  replicas: 20,
  bloques: [
    { bloque: 8, alumnosConChoque: 25, malla: [] },
    {
      bloque: 10,
      alumnosConChoque: 0,
      malla: [
        {
          a: 'AAA1001-02',
          b: 'BBB2002-01',
          semestre: '2',
          carreras: ['ICI', 'INF'],
          sinAlternativa: true,
        },
      ],
    },
  ],
};

// En alumnos simulados, con 20 réplicas: si no se dividiera, o dos veces, ninguna cifra coincidiría.
const ANALISIS: Analisis = {
  inscritos: 60,
  alumnosConChoque: 25,
  advertencias: ['Ma 3 - 4 es clave protegida de la Escuela.'],
  notaProfesor: 'EVA LUNA no tiene sigla en el diccionario.',
  bloquesParalelo: [
    { idBloque: 8, actividades: ['Cátedra'], actual: true, alumnosConChoque: 25 },
    { idBloque: 11, actividades: ['Laboratorio'], actual: false, alumnosConChoque: 1 },
  ],
  horasMalla: { texto: 'cátedra 2/4 · laboratorio 2/0', faltan: 2, sobran: 2, impar: false },
  conflictos: {
    filas: [{ con: 'EEE5005-01', idBloque: 8, alumnos: 25, tambienEn: [{ idBloque: 11 }] }],
  },
  reparto: {
    curso: 'CCC3003',
    total: 110,
    filas: [
      {
        paralelo: 'CCC3003-01',
        numero: '1',
        alumnos: 60,
        chocarian: 44,
        leConviene: 50,
        causas: [{ con: 'EEE5005-01', bloques: ['Ma 3 - 4'], alumnos: 30 }],
        ventanas: 4,
      },
      {
        paralelo: 'AAA1001-02',
        numero: '2',
        alumnos: 50,
        chocarian: 0,
        leConviene: 60,
        causas: [],
        ventanas: 2.25,
      },
    ],
  },
  diagnosticoReparto: '-1 tiene más alumnos (3; el promedio es 2,8).',
};

describe('La lista y el detalle', () => {
  let http: HttpTestingController;
  let harness: RouterTestingHarness;
  let pagina: HTMLElement;

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    TestBed.configureTestingModule({
      providers: [
        conCuenta('administrador'),
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter(routes, withComponentInputBinding()),
        { provide: API_URL, useValue: 'https://api.ejemplo.test' },
        { provide: LOCALE_ID, useValue: 'es-CL' },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    pagina?.remove();
    // Sus pruebas están en mover.spec.ts y otras-ediciones.spec.ts.
    http.match((r) => /\/(vigencia|ediciones|diagnosticos|candidatos|profesores)$/.test(r.url));
    http.verify();
    vi.useRealTimers();
  });

  const limpio = (e: Element | null | undefined) => e?.textContent!.replace(/\s+/g, ' ').trim();
  const textos = (selector: string) => [...pagina.querySelectorAll(selector)].map(limpio);
  const texto = (selector: string) => limpio(pagina.querySelector(selector));
  const pares = (selector: string) =>
    [...pagina.querySelectorAll(selector)].map((d) => [...d.children].map(limpio).join(' '));
  const boton = (nombre: string, dentro: ParentNode = pagina) =>
    [...dentro.querySelectorAll('button')].find(
      (b) => limpio(b) === nombre || b.getAttribute('aria-label') === nombre,
    )!;
  const casilla = (nombre: string) =>
    [...pagina.querySelectorAll('app-lista-lateral label')]
      .find((l) => limpio(l)!.includes(nombre))!
      .querySelector('input')!;
  const visibles = () => textos('app-semana .clase b');
  const marcadas = () =>
    [...pagina.querySelectorAll('app-lista-lateral label')]
      .filter((l) => l.querySelector('input')!.checked)
      .map((l) => limpio(l.querySelector('b')));
  const clase = (fila: number, columna = 3) =>
    pagina.querySelector<HTMLElement>(`[data-celda="${fila}-${columna}"]`)!;
  const celda = (bloque: number) =>
    pagina.querySelectorAll('app-semana tbody tr')[bloque % 7].querySelectorAll('td')[
      Math.floor(bloque / 7)
    ];
  const pulsar = (elemento: HTMLElement) => {
    elemento.click();
    harness.detectChanges();
  };

  async function abrir(cambios: Partial<Escenario> = {}, direccion = '/horario?escenario=abc123') {
    harness = await RouterTestingHarness.create(direccion);
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina); // sin esto no hay foco
    http.expectOne(API).flush({ ...ESCENARIO, ...cambios });
    harness.detectChanges();
  }

  /** Pasa la espera y devuelve el pedido de choques que salió. */
  function pedidoDeChoques() {
    vi.advanceTimersByTime(ESPERA_CHOQUES);
    return http.expectOne(`${API}/choques`);
  }
  function responderChoques(choques: unknown = CHOQUES) {
    pedidoDeChoques().flush(choques as object);
    harness.detectChanges();
  }
  function responderAnalisis(analisis: Partial<Analisis> = {}, version = 2) {
    http.expectOne(`${API}/analisis`).flush({
      version,
      replicas: 20,
      analisis: { ...ANALISIS, ...analisis },
    });
    harness.detectChanges();
  }

  describe('los filtros', () => {
    beforeEach(() => abrir());

    it('al abrir, marca el primer semestre', () => {
      expect(boton('Semestre 1').getAttribute('aria-pressed')).toBe('true');
      expect(marcadas()).toEqual(['AAA1001']);
      expect(visibles()).toEqual(['AAA1001-01', 'AAA1001-02']);
      expect(texto('.vista')).toBe('Se ve: semestre 1 · 1 asignatura · 2 clases');
    });

    it('ofrece los semestres y las carreras que tienen clases, en orden', () => {
      expect(textos('[aria-label=Semestres] button')).toEqual(['1', '2', '3']);
      expect(textos('[aria-label=Carreras] button')).toEqual(['ICI', 'INF', 'Sin carrera']);
    });

    it('agrupa las asignaturas por semestre, con sus datos', () => {
      expect(textos('app-lista-lateral summary')).toEqual([
        'Semestre 1 (1)',
        'Semestre 2 (2)',
        'Semestre 3 (2)',
        'Sin semestre (1)',
      ]);
      expect(textos('app-lista-lateral label')[0]).toBe(
        'AAA1001 Álgebra Inventada 2 paralelos · INF, ICI',
      );
      expect(textos('app-lista-lateral label')[1]).toBe('BBB2002 Base Inventada 1 paralelo · ICI');
      expect(textos('app-lista-lateral label')[4]).toContain('sin clases en el horario');
    });

    it('suma semestres y los cruza con la carrera y el tipo', () => {
      pulsar(boton('Semestre 2'));
      expect(marcadas()).toEqual(['AAA1001', 'BBB2002', 'MAT1002']);
      pulsar(boton('INF'));
      expect(marcadas()).toEqual(['AAA1001', 'MAT1002']);
      expect(boton('INF').getAttribute('aria-pressed')).toBe('true');
      expect(boton('ICI').getAttribute('aria-pressed')).toBe('false');
      pulsar(boton('Prestación'));
      expect(boton('Prestación').getAttribute('aria-pressed')).toBe('true');
      expect(boton('Propias').getAttribute('aria-pressed')).toBe('false');
      expect(marcadas()).toEqual(['MAT1002']);
      expect(visibles()).toEqual(['MAT1002-01']);
      expect(texto('.vista')).toContain('INF · prestación · semestres 1, 2 · 1 asignatura');
      pulsar(boton('Propias'));
      expect(texto('.vista')).toContain('INF · propias · prestación · semestres 1, 2');
    });

    it('la carrera y el tipo acortan la lista', () => {
      pulsar(boton('Semestre 1')); // sin filtros: ninguna marcada
      expect(marcadas()).toEqual([]);
      pulsar(casilla('CCC3003'));
      pulsar(boton('A otras escuelas')); // rehace las marcas
      expect(marcadas()).toEqual(['OTR7007']);
      pulsar(boton('A otras escuelas'));
      pulsar(boton('Prestación'));
      expect(textos('app-lista-lateral label b')).toEqual(['MAT1002']);
    });

    it('«Todas» y «Ninguna» no tocan los profesores ni las salas', () => {
      pulsar(boton('Profesores'));
      pulsar(casilla('EVA'));
      pulsar(boton('Salas'));
      pulsar(casilla('PISCIS 2'));
      pulsar(boton('Asignaturas'));
      for (const b of ['Todas', 'Ninguna']) {
        pulsar(boton(b));
        expect(texto('.vista')).toContain('clases de EVA LUNA · salas: PISCIS 2');
      }
      expect(visibles()).toEqual(['CCC3003-01', 'EEE5005-01', 'CCC3003-01']);
    });

    it('se marca y se desmarca una asignatura suelta', () => {
      pulsar(casilla('CCC3003'));
      expect(visibles()).toContain('CCC3003-01');
      pulsar(casilla('AAA1001'));
      expect(visibles()).toEqual(['CCC3003-01', 'CCC3003-01']);
    });

    it('buscar acorta la lista, sin tocar lo marcado', () => {
      const buscar = pagina.querySelector<HTMLInputElement>('input[type=search]')!;
      const escribir = (t: string) => {
        buscar.value = t;
        buscar.dispatchEvent(new Event('input'));
        harness.detectChanges();
      };
      escribir(' cálculo ');
      expect(textos('app-lista-lateral label b')).toEqual(['CCC3003']);
      expect(visibles()).toEqual(['AAA1001-01', 'AAA1001-02']);
      escribir('mat10');
      expect(textos('app-lista-lateral label b')).toEqual(['MAT1002']);
      escribir('nada');
      expect(texto('app-lista-lateral')).toContain('Ninguna asignatura con esa búsqueda');
    });

    it('«Todas» y «Ninguna»', () => {
      pulsar(boton('Todas'));
      expect(visibles().length).toBe(7);
      expect(boton('Semestre 1').getAttribute('aria-pressed')).toBe('false');
      pulsar(boton('Ninguna'));
      expect(visibles()).toEqual([]);
      expect(texto('.vista')).toBe('Se ve: ninguna asignatura · 0 clases');
      expect(texto('.estado-choques')).toContain('Marca asignaturas');
    });

    it('un profesor suma sus clases, aunque venga escrito distinto, y las destaca', () => {
      pulsar(boton('Ninguna'));
      pulsar(boton('Profesores'));
      expect(textos('app-lista-lateral label')).toEqual([
        'ANA PEREZ 3 clases · A',
        'EVA LUNA 2 clases · E',
        'ZOE SIN SIGLA 1 clase · sin sigla: disponible siempre',
      ]);
      pulsar(casilla('ANA'));
      expect(textos('app-semana .clase.del-profesor b')).toEqual([
        'AAA1001-01',
        'AAA1001-02',
        'BBB2002-01',
      ]);
      expect(limpio(clase(12).querySelector('.sigla'))).toBe('A');
      expect(texto('.vista')).toContain('ninguna asignatura · clases de ANA PEREZ · 3 clases');
      pulsar(casilla('ZOE'));
      expect(limpio(clase(12, 13).querySelector('.sigla'))).toBe('A · ZOE SIN SIGLA');
      const desmarcar = boton('Desmarcar todos (2)');
      pulsar(pagina.querySelector<HTMLElement>('.abrir-lista')!); // plegada no recibe el foco
      desmarcar.focus();
      pulsar(desmarcar);
      expect(visibles()).toEqual([]);
      expect(limpio(document.activeElement)).toBe('Desmarcar todos (0)');
      expect(desmarcar.getAttribute('aria-disabled')).toBe('true');
    });

    it('una sala suma sus clases; las repetidas van numeradas y la de réplicas no está', () => {
      pulsar(boton('Ninguna'));
      pulsar(boton('Salas'));
      expect(textos('app-lista-lateral summary')).toEqual(['Salas (2)', 'Salas que se piden (2)']);
      expect(textos('app-lista-lateral label')).toEqual([
        'A3★ sala especial · 1 clase la pide',
        'IBC 2-C capacidad 40 · 4 clases',
        'LAB 1 capacidad 25 · 1 clase',
        'PISCIS 1 1 clase',
        'PISCIS 2 1 clase',
      ]);
      pulsar(casilla('PISCIS 2'));
      expect(visibles()).toEqual(['EEE5005-01']);
      expect(casilla('PISCIS 2').checked).toBe(true);
      pulsar(boton('Profesores'));
      pulsar(boton('Salas'));
      expect(casilla('PISCIS 2').checked).toBe(true); // al volver a la pestaña sigue marcada
      pulsar(casilla('A3★'));
      expect(visibles()).toEqual(['EEE5005-01', 'BBB2002-01']);
      expect(texto('.vista')).toContain('salas: PISCIS 2, A3★');
      pulsar(boton('Desmarcar todas (2)'));
      expect(visibles()).toEqual([]);
    });

    it('con poco ancho la lista se abre y se cierra', () => {
      const abrirLista = pagina.querySelector<HTMLElement>('.abrir-lista')!;
      expect(abrirLista.getAttribute('aria-expanded')).toBe('false');
      pulsar(abrirLista);
      expect(abrirLista.getAttribute('aria-expanded')).toBe('true');
      expect(pagina.querySelector('#lista-lateral')!.classList).toContain('abierta');
    });
  });

  it('una sala vacía está en la lista, y las réplicas no cuentan como clases', async () => {
    const { catalogo, salas } = ESCENARIO;
    const vacia = { ...salas[2], columna: 29, nombreVisible: 'VACÍA' };
    const replica = entrada({ bloque: 1, fila: 3, columna: 13, replica: true, columnaReal: 3 });
    await abrir({
      salas: [...salas, vacia],
      catalogo: { ...catalogo, entradas: [...catalogo.entradas, replica] },
    });
    pulsar(boton('Salas'));
    expect(textos('app-lista-lateral label')).toContain('LAB 1 capacidad 25 · 1 clase');
    expect(textos('app-lista-lateral label')).toContain('VACÍA capacidad 25 · 0 clases');
  });

  it('los semestres de la lista van en orden, aunque las asignaturas vengan desordenadas', async () => {
    await abrir({ asignaturas: [...ESCENARIO.asignaturas].reverse() });
    expect(textos('app-lista-lateral summary')).toEqual([
      'Semestre 1 (1)',
      'Semestre 2 (2)',
      'Semestre 3 (2)',
      'Sin semestre (1)',
    ]);
  });

  it.each([
    [1279, 'block'],
    [1280, 'none'],
  ])('a %i px de ancho, el botón de la lista plegada: %s', async (px, display) => {
    await abrir();
    // En jsdom, el ancho de la ventana solo se elige dentro de un marco.
    const marco = document.createElement('iframe');
    marco.style.cssText = `width: ${px}px; border: 0`;
    document.body.append(marco);
    const { head, body, defaultView } = marco.contentDocument!;
    head.append(...[...document.head.querySelectorAll('style')].map((e) => e.cloneNode(true)));
    body.append(pagina.cloneNode(true));
    const abrirLista = body.querySelector('.abrir-lista')!;
    expect(defaultView!.getComputedStyle(abrirLista).display).toBe(display);
    marco.remove();
  });

  it('sin asignaturas de otras escuelas, no ofrece ese tipo', async () => {
    await abrir({ asignaturas: ESCENARIO.asignaturas.filter((a) => a.asignatura !== 'OTR7007') });
    expect(textos('[aria-label=Tipo] button')).toEqual(['Propias', 'Prestación']);
  });

  describe('las funciones de los filtros', () => {
    const conSemestres = (...semestres: string[]): Escenario => ({
      ...ESCENARIO,
      asignaturas: semestres.map((semestre, i) => asignatura(`S${i}`, { semestre })),
      catalogo: {
        ...ESCENARIO.catalogo,
        cursoParalelos: Object.fromEntries(semestres.map((_, i) => [`S${i}`, [`S${i}-01`]])),
      },
    });

    it('los semestres van por número, y al final los que son texto', () => {
      const e = conSemestres('Electivo', '10', '2', '', '1', 'Anual');
      expect(semestresDisponibles(e)).toEqual(['1', '2', '10', 'Anual', 'Electivo']);
      expect([...filtrosIniciales(e).asignaturas]).toEqual(['S4']);
    });

    it('las carreras: las de la Escuela en su orden, las demás por nombre y al final sin carrera', () => {
      const e = conSemestres('1');
      e.asignaturas[0].carreras = ['zzz', 'INF_', 'AAA', 'INF', 'ICI'];
      e.asignaturas.push(asignatura('S1', { carreras: [] }));
      e.catalogo.cursoParalelos['S1'] = ['S1-01'];
      expect(carrerasDisponibles(e)).toEqual(['ICI', 'INF', 'INF_', 'AAA', 'zzz', 'sin carrera']);
    });

    it('reconoce la prestación de servicio aunque el tipo venga con otro texto', () => {
      expect(grupoTipo(asignatura('S', { tipo: 'PREST. DE SERVICIO' }))).toBe('PRESTACION');
    });

    it('un nombre se compara sin tildes ni mayúsculas, pero con la Ñ', () => {
      expect(nombreComparable('  José  Peña ')).toBe('JOSE PEÑA');
      expect(nombreComparable('Pena')).not.toBe(nombreComparable('Peña'));
    });

    it('un profesor sale con su nombre de la tabla, y una clase en dos salas cuenta una vez', () => {
      const e: Escenario = {
        ...ESCENARIO,
        profesores: [{ sigla: 'P', nombre: 'JOSÉ PEÑA', tipo: 'PLANTA', noPuede: [3] }],
        catalogo: {
          ...ESCENARIO.catalogo,
          entradas: [
            entrada({ columna: 3, profesores: ['jose peña'] }),
            entrada({ columna: 13, profesores: ['jose peña'] }),
            entrada({ columna: 18, bloque: 1, replica: true, profesores: ['jose peña'] }),
          ],
        },
      };
      expect(profesoresConClases(e)).toEqual([
        {
          clave: 'JOSE PEÑA',
          nombre: 'JOSÉ PEÑA',
          sigla: 'P',
          tipo: 'PLANTA',
          noPuede: [3],
          clases: 1,
        },
      ]);
    });

    const profesor = (clave: string, tipo: Profesor['tipo'], noPuede: number[] = []) => ({
      clave,
      nombre: clave,
      sigla: clave.slice(0, 1),
      tipo,
      noPuede,
      clases: 1,
    });

    it('«Marcar planta» suma los de planta a los marcados, sin desmarcar a nadie', () => {
      const lista = [profesor('ANA', 'PLANTA'), profesor('BETO', 'AGREGADO'), profesor('EVA', '')];
      const f = marcarTipo({ ...SIN_FILTROS, profesores: new Set(['BETO']) }, lista, 'PLANTA');
      expect([...f.profesores].sort()).toEqual(['ANA', 'BETO']);
    });

    it('buscar un profesor no distingue tildes ni mayúsculas y conserva los marcados', () => {
      const lista = [profesor('ANA ROJAS', 'PLANTA'), profesor('BETO', ''), profesor('EVA', '')];
      const nombres = (b: string, m: string[] = []) =>
        buscarProfesores(lista, b, new Set(m)).map((p) => p.clave);
      expect(nombres('  rójas')).toEqual(['ANA ROJAS']);
      expect(nombres('')).toEqual(['ANA ROJAS', 'BETO', 'EVA']);
      expect(nombres('rojas', ['EVA'])).toEqual(['ANA ROJAS', 'EVA']);
    });

    it('raya fuerte si no puede ninguno de los marcados y suave si no pueden algunos', () => {
      const ana = profesor('ANA', 'PLANTA', [0, 7]);
      const beto = profesor('BETO', '', [0]);
      expect(noPuedenEn(0, [ana, beto])).toEqual({ rayado: 'todos', quienes: ['A', 'B'] });
      expect(noPuedenEn(7, [ana, beto])).toEqual({ rayado: 'algunos', quienes: ['A'] });
      expect(noPuedenEn(1, [ana, beto])).toEqual({ rayado: null, quienes: [] });
      expect(noPuedenEn(0, [])).toEqual({ rayado: null, quienes: [] });
    });
  });

  it('si la planilla no trae semestres, parte con todas marcadas', async () => {
    await abrir({ asignaturas: ESCENARIO.asignaturas.map((a) => ({ ...a, semestre: '' })) });
    expect(visibles().length).toBe(7);
  });

  it('cargar de nuevo conserva los filtros; otro escenario los reinicia', async () => {
    await abrir(CON_PREDICCION);
    pulsar(boton('Semestre 3'));
    responderChoques({ ...CHOQUES, version: 9 });
    pulsar(boton('Cargar de nuevo'));
    http.expectOne(API).flush({ ...ESCENARIO, version: 9, fotografia: FOTOGRAFIA });
    harness.detectChanges();
    expect(marcadas()).toEqual(['AAA1001', 'CCC3003', 'OTR7007']);
    await harness.navigateByUrl('/horario?escenario=otro');
    http.expectOne(API.replace('abc123', 'otro')).flush({ ...ESCENARIO, escenarioId: 'otro' });
    harness.detectChanges();
    expect(marcadas()).toEqual(['AAA1001']);
  });

  describe('la clase en la semana', () => {
    beforeEach(async () => {
      await abrir();
      pulsar(boton('Todas'));
    });

    it('es un botón con la sala visible, la réplica anotada, el nombre de la asignatura y quién la dicta', () => {
      // Lo que lee un lector de pantalla: sin lo que la ficha rápida repite.
      const leido = (e: Element) => {
        const copia = e.cloneNode(true) as Element;
        copia.querySelectorAll('[aria-hidden]').forEach((x) => x.remove());
        return limpio(copia);
      };
      expect(clase(2).tagName).toBe('BUTTON');
      expect(leido(clase(2))).toBe('AAA1001-01 cát IBC 2-C (+2-B) Álgebra Inventada ANA PEREZ');
      expect(leido(clase(12, 13))).toBe(
        'BBB2002-01 lab A3★ Base Inventada ANA PEREZ, ZOE SIN SIGLA',
      );
      expect(leido(clase(2, 18))).toBe('MAT1002-01 cát PISCIS 1 Matemática Inventada');
    });

    it('sin nombre en las listas, muestra el texto de la celda', () => {
      expect(limpio(clase(37, 23).querySelector('.nombre'))).toBe('AAA1001-1');
    });

    it('Esc cierra el recuadro con el nombre, hasta pasar a otra clase', () => {
      const tabla = pagina.querySelector('table')!;
      clase(2).dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      harness.detectChanges();
      expect(tabla.classList).toContain('sin-nombres');
      clase(12).focus();
      harness.detectChanges();
      expect(tabla.classList).not.toContain('sin-nombres');
      clase(12).dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      harness.detectChanges();
      expect(tabla.classList).toContain('sin-nombres');
      clase(2).dispatchEvent(new Event('pointerover', { bubbles: true }));
      harness.detectChanges();
      expect(tabla.classList).not.toContain('sin-nombres');
    });

    it('marca los bloques de la clave protegida', () => {
      expect(limpio(celda(24).querySelector('.interior'))).toBe('clave protegida');
      expect(textos('td.protegido').length).toBe(1);
    });

    it('cada día dice cuántas clases tiene', () => {
      expect(
        [...pagina.querySelectorAll('.dias button')].map((b) => b.getAttribute('aria-label')),
      ).toEqual([
        'Lunes, 2 clases',
        'Martes, 5 clases',
        'Miércoles, 0 clases',
        'Jueves, 0 clases',
        'Viernes, 0 clases',
      ]);
    });
  });

  it('con ?clase= y ?bloque= abre esa clase y marca su asignatura', async () => {
    await abrir({}, '/horario?escenario=abc123&clase=CCC3003-01&bloque=8');
    expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
    expect(pares('app-detalle-clase dl div')[0]).toBe('Bloque Martes 3 - 4');
    expect(clase(10).getAttribute('aria-current')).toBe('true');
  });

  it('con ?columna= abre la clase de esa sala, no la primera del bloque (O1)', async () => {
    // CCC3003-01 en dos salas el martes 3 - 4: la del sobrecupo es la segunda.
    const otraSala = entrada({ ...CCC_MARTES, columna: 13, salaVisible: 'LAB 1' });
    const cambios = {
      catalogo: { ...ESCENARIO.catalogo, entradas: [...ESCENARIO.catalogo.entradas, otraSala] },
    };
    await abrir(cambios, '/horario?escenario=abc123&clase=CCC3003-01&bloque=8&columna=13');
    expect(clase(10, 13).getAttribute('aria-current')).toBe('true');
    expect(clase(10).getAttribute('aria-current')).toBeNull();
  });

  it('con un bloque donde el paralelo no está, abre su primera clase', async () => {
    await abrir({}, '/horario?escenario=abc123&clase=CCC3003-01&bloque=99');
    expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
  });

  it('las celdas excluidas no dependen de los filtros: su detalle está en Diagnósticos', async () => {
    await abrir();
    pulsar(boton('Ninguna'));
    expect(texto('.excluidas')).toBe(
      'Celdas de la planilla que no están en la semana: 2. Míralas en Diagnósticos.',
    );
  });

  describe('los choques por bloque', () => {
    it('pide los de las clases visibles, sin réplicas, y divide por las réplicas', async () => {
      await abrir(CON_PREDICCION);
      expect(texto('.estado-choques')).toContain('Calculando los choques');
      const pedido = pedidoDeChoques();
      expect(pedido.request.body).toEqual({
        clases: [
          { fila: 2, columna: 3 },
          { fila: 12, columna: 3 },
        ],
      });
      pedido.flush(CHOQUES);
      harness.detectChanges();
      expect(textos('.choque [aria-hidden]')).toEqual(['⚠ 1,3 con choque']); // 25 / 20
      expect(texto('.choque .solo-lector')).toBe('Alumnos con choque: 1,3');
      expect(celda(8).querySelector('.choque')).not.toBeNull();
      expect(texto('.estado-choques')).toContain('dos o más de estas clases');
    });

    it('divide por las réplicas que trae la respuesta, no por un número fijo', async () => {
      await abrir(CON_PREDICCION);
      responderChoques({ ...CHOQUES, replicas: 10 });
      expect(texto('.choque [aria-hidden]')).toBe('⚠ 2,5 con choque');
    });

    it('los del mismo semestre se abren en el bloque y marcan sus clases', async () => {
      await abrir(CON_PREDICCION);
      responderChoques();
      const malla = celda(10).querySelector('details.malla.grave')!;
      expect(limpio(malla.querySelector('summary'))).toBe('⚠ mismo semestre');
      expect(limpio(malla.querySelector('li'))).toBe(
        'AAA1001-02 y BBB2002-01: semestre 2 de ICI, INF (sin alternativa)',
      );
      expect(clase(12).classList).toContain('de-malla');
      expect(clase(2).classList).not.toContain('de-malla');
    });

    it('sin predicción, solo los de malla, y dice cómo ver los demás', async () => {
      await abrir();
      const malla = [{ ...CHOQUES.bloques[1].malla[0], sinAlternativa: false }];
      responderChoques({
        version: 1,
        replicas: null,
        bloques: [{ bloque: 10, alumnosConChoque: null, malla }],
      });
      expect(pagina.querySelector('.choque')).toBeNull();
      expect(limpio(celda(10).querySelector('summary'))).toBe('mismo semestre');
      expect(limpio(celda(10).querySelector('.malla li'))).toContain('(hay alternativa)');
      expect(clase(12).classList).not.toContain('de-malla');
      expect(texto('.estado-choques')).toContain('genera la predicción');
    });

    it('con la predicción desactualizada, lo dice', async () => {
      await abrir(CON_PREDICCION);
      responderChoques({ version: 2, replicas: null, bloques: [] });
      expect(texto('.estado-choques')).toContain('no está al día');
      expect(texto('.vencida')).toContain('no están al día');
      const generar = boton('Regenerar fotografía');
      generar.focus();
      pulsar(generar);
      http.expectOne(`${API}/fotografia`).flush({ ...ESCENARIO, ...CON_PREDICCION, version: 3 });
      harness.detectChanges();
      expect(document.activeElement).toBe(pagina.querySelector('.hecho'));
      responderChoques({ ...CHOQUES, version: 3 });
      expect(boton('Regenerar fotografía')).toBeUndefined();
      expect(pagina.querySelector('.vencida')).toBeNull();
    });

    it('el aviso de la predicción desactualizada no se va al cambiar lo visible', async () => {
      await abrir(CON_PREDICCION);
      responderChoques({ version: 2, replicas: null, bloques: [] });
      const sigue = () => {
        expect(texto('.vencida')).toContain('no están al día');
        expect(boton('Regenerar fotografía')).toBeDefined();
      };
      pulsar(boton('Semestre 3')); // mientras espera los choques nuevos
      sigue();
      responderChoques({ version: 2, replicas: null, bloques: [] });
      pulsar(boton('Ninguna'));
      sigue();
      // Otro escenario, o este mismo cargado de nuevo, parte sin el aviso.
      await harness.navigateByUrl('/horario?escenario=otro');
      http
        .expectOne(API.replace('abc123', 'otro'))
        .flush({ ...ESCENARIO, ...CON_PREDICCION, escenarioId: 'otro' });
      harness.detectChanges();
      expect(pagina.querySelector('.vencida')).toBeNull();
      expect(boton('Regenerar fotografía')).toBeUndefined();
    });

    it('al regenerar la fotografía el aviso se va, aunque no haya clases a la vista', async () => {
      await abrir(CON_PREDICCION);
      responderChoques({ version: 2, replicas: null, bloques: [] });
      pulsar(boton('Ninguna'));
      pulsar(boton('Regenerar fotografía'));
      http.expectOne(`${API}/fotografia`).flush({ ...ESCENARIO, ...CON_PREDICCION, version: 3 });
      harness.detectChanges();
      expect(pagina.querySelector('.vencida')).toBeNull();
      expect(boton('Regenerar fotografía')).toBeUndefined();
    });

    it('si responden con la versión nueva antes que la predicción, no es un cambio ajeno', async () => {
      await abrir();
      const enCurso = pedidoDeChoques();
      pulsar(boton('Generar predicción'));
      enCurso.flush(CHOQUES); // versión 2, y en pantalla todavía está la 1
      harness.detectChanges();
      expect(boton('Cargar de nuevo')).toBeUndefined();
      http.expectOne(`${API}/prediccion`).flush({
        escenarioId: 'abc123',
        version: 2,
        fotografia: FOTOGRAFIA,
        avisos: [],
        edicion: ESCENARIO.edicion,
      });
      harness.detectChanges();
      expect(boton('Cargar de nuevo')).toBeUndefined();
      responderChoques();
      expect(texto('.choque [aria-hidden]')).toBe('⚠ 1,3 con choque');
    });

    it('al cambiar lo visible borra el error anterior', async () => {
      await abrir(CON_PREDICCION);
      pedidoDeChoques().flush({}, { status: 500, statusText: 'x' });
      harness.detectChanges();
      expect(texto('.estado-choques')).toContain('No se pudieron');
      pulsar(boton('Semestre 3'));
      expect(texto('.estado-choques')).toContain('Calculando');
      expect(boton('Reintentar')).toBeUndefined();
      responderChoques();
    });

    it('varios cambios seguidos hacen un solo pedido', async () => {
      await abrir(CON_PREDICCION);
      for (const s of ['2', '3', '2']) {
        vi.advanceTimersByTime(ESPERA_CHOQUES - 1);
        pulsar(boton(`Semestre ${s}`));
      }
      http.expectNone(`${API}/choques`);
      expect(pedidoDeChoques().request.body.clases.length).toBe(4); // AAA1001 y CCC3003
    });

    it('al cambiar lo visible borra las cifras y descarta la respuesta pendiente', async () => {
      await abrir(CON_PREDICCION);
      responderChoques();
      pulsar(boton('Semestre 2'));
      expect(pagina.querySelector('.choque')).toBeNull();
      const atrasado = pedidoDeChoques();
      pulsar(boton('Semestre 3'));
      expect(atrasado.cancelled).toBe(true);
      responderChoques();
      expect(pagina.querySelectorAll('.choque').length).toBe(1);
    });

    it('si se ve lo mismo, no pide de nuevo', async () => {
      await abrir(CON_PREDICCION);
      responderChoques();
      pulsar(boton('Salas'));
      pulsar(casilla('A3★'));
      responderChoques();
      pulsar(boton('Asignaturas'));
      pulsar(casilla('OTR7007')); // no tiene clases
      vi.advanceTimersByTime(ESPERA_CHOQUES);
      http.expectNone(`${API}/choques`);
      expect(pagina.querySelector('.choque')).not.toBeNull();
    });

    it('sin clases a la vista no pide nada', async () => {
      await abrir(CON_PREDICCION);
      pulsar(boton('Ninguna'));
      vi.advanceTimersByTime(ESPERA_CHOQUES);
      http.expectNone(`${API}/choques`);
    });

    it('al generar la predicción los pide con la versión nueva', async () => {
      await abrir();
      responderChoques({ version: 1, replicas: null, bloques: [] });
      pulsar(boton('Generar predicción'));
      http.expectOne(`${API}/prediccion`).flush({
        escenarioId: 'abc123',
        version: 2,
        fotografia: FOTOGRAFIA,
        avisos: [],
        edicion: ESCENARIO.edicion,
      });
      harness.detectChanges();
      responderChoques();
      expect(texto('.choque [aria-hidden]')).toBe('⚠ 1,3 con choque');
    });

    it.each([
      ['500', 500, { codigo: 'escenario_ilegible', mensaje: 'Archivo dañado.' }, 'Archivo dañado.'],
      ['404', 404, { codigo: 'escenario_no_encontrado', mensaje: 'No existe.' }, 'No existe.'],
      ['422', 422, { codigo: 'dato_no_admitido', mensaje: 'Sala rara.' }, 'Sala rara.'],
      ['504 de un proxy', 504, '<html></html>', 'error 504'],
      ['200 con otra forma', 200, { version: 2, bloques: [] }, 'no reconoce'],
      ['200 con réplicas de texto', 200, { ...CHOQUES, replicas: 'x' }, 'no reconoce'],
      [
        '200 con un bloque sin malla',
        200,
        { ...CHOQUES, bloques: [{ bloque: 8, alumnosConChoque: 1 }] },
        'no reconoce',
      ],
      [
        '200 con alumnos de texto',
        200,
        { ...CHOQUES, bloques: [{ bloque: 8, alumnosConChoque: 'x', malla: [] }] },
        'no reconoce',
      ],
    ])('%s: muestra el error, deja la semana y reintenta', async (_, status, cuerpo, dice) => {
      await abrir(CON_PREDICCION);
      pedidoDeChoques().flush(cuerpo, { status, statusText: 'x' });
      harness.detectChanges();
      expect(texto('.estado-choques')).toContain(dice);
      expect(visibles().length).toBe(2);
      pulsar(boton('Reintentar'));
      expect(document.activeElement).toBe(pagina.querySelector('h1'));
      responderChoques();
      expect(pagina.querySelector('.choque')).not.toBeNull();
    });

    it.each([
      ['otra versión', 200, { ...CHOQUES, version: 3 }],
      ['una clase que ya no está', 422, { codigo: 'clase_desconocida', mensaje: 'x' }],
    ])('%s: el horario cambió y hay que cargarlo de nuevo', async (_, status, cuerpo) => {
      await abrir(CON_PREDICCION);
      pedidoDeChoques().flush(cuerpo, { status, statusText: 'x' });
      harness.detectChanges();
      expect(pagina.querySelector('.choque')).toBeNull();
      expect(texto('.cambio')).toContain('El horario o su predicción cambiaron');
      pulsar(boton('Cargar de nuevo'));
      http.expectOne(API).flush({ ...ESCENARIO, version: 3, fotografia: FOTOGRAFIA });
      harness.detectChanges();
      expect(texto('.cambio')).toBe('');
      responderChoques({ ...CHOQUES, version: 3 });
    });
  });

  describe('el detalle de una clase', () => {
    const detalle = () => pagina.querySelector('app-detalle-clase')!;
    const filas = (tabla: string) => pares(`app-detalle-clase ${tabla} tbody tr`);

    async function abrirClase(cambios: Partial<Escenario> = CON_PREDICCION) {
      await abrir(cambios);
      pulsar(boton('Semestre 3'));
      pulsar(clase(10));
    }

    it('muestra lo que ya se sabe mientras calcula, y recibe el foco', async () => {
      await abrirClase();
      expect(document.activeElement).toBe(detalle().querySelector('h2'));
      expect(clase(10).getAttribute('aria-current')).toBe('true');
      expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
      expect(texto('app-detalle-clase .asignatura')).toBe('Cálculo Inventado semestre 3 · ICI');
      expect(pares('app-detalle-clase dl div')).toEqual([
        'Bloque Martes 3 - 4',
        'Actividad Cátedra',
        'Sala IBC 2-C · capacidad 40',
        'Profesor EVA LUNA',
        'En la celda «CCC3003-1»',
      ]);
      expect(texto('app-detalle-clase > [role=status]')).toContain('Calculando');
      responderAnalisis();
    });

    it('pide el análisis de esa celda, sin los destinos, y divide sus cifras por las réplicas', async () => {
      await abrirClase();
      const pedido = http.expectOne(`${API}/analisis`);
      expect(pedido.request.body).toEqual({
        paralelo: 'CCC3003-01',
        bloque: 8,
        fila: 10,
        columna: 3,
        destinos: false, // la pantalla no los usa
      });
      pedido.flush({ version: 2, replicas: 20, analisis: ANALISIS });
      harness.detectChanges();
      expect(pares('app-detalle-clase .cifras div')).toEqual([
        'alumnos esperados 3',
        'con choque en este bloque 1,3',
      ]);
      expect(filas('.choques')).toEqual(['EEE5005-01 también en Martes 9 - 10 1,3']);
      expect(filas('.bloques')).toEqual([
        'Martes 3 - 4Cátedra · IBC 2-C 1,3',
        'Martes 9 - 10 Laboratorio · IBC 2-C 0,1',
      ]);
      expect(filas('.reparto')).toEqual([
        '1 3 2,2 2,5',
        'chocaría con EEE5005-01 (Ma 3 - 4): 1,5 · 4 ventanas en promedio',
        '2 2,5 0 3',
        'sin choques · 2,3 ventanas en promedio', // el promedio no se divide
      ]);
      expect(limpio(detalle())).toContain('Sobre los 5,5 alumnos de CCC3003');
    });

    it('divide por las réplicas que trae la respuesta, no por un número fijo', async () => {
      await abrirClase();
      http.expectOne(`${API}/analisis`).flush({ version: 2, replicas: 10, analisis: ANALISIS });
      harness.detectChanges();
      expect(pares('app-detalle-clase .cifras div')).toEqual([
        'alumnos esperados 6',
        'con choque en este bloque 2,5',
      ]);
      expect(filas('.choques')).toEqual(['EEE5005-01 también en Martes 9 - 10 2,5']);
      expect(filas('.bloques')).toEqual([
        'Martes 3 - 4Cátedra · IBC 2-C 2,5',
        'Martes 9 - 10 Laboratorio · IBC 2-C 0,1',
      ]);
      expect(filas('.reparto').slice(0, 2)).toEqual([
        '1 6 4,4 5',
        'chocaría con EEE5005-01 (Ma 3 - 4): 3 · 4 ventanas en promedio',
      ]);
      expect(limpio(detalle())).toContain('Sobre los 11 alumnos de CCC3003');
    });

    it('avisa si la API cortó la lista de choques en 8', async () => {
      await abrirClase();
      const filas = Array.from({ length: 8 }, (_, i) => ({
        con: `X${i}`,
        idBloque: 8,
        alumnos: 20,
        tambienEn: [],
      }));
      responderAnalisis({ conflictos: { filas } });
      expect(limpio(detalle())).toContain('hasta 8');
    });

    it('la sala dice también la de su réplica', async () => {
      await abrir();
      pulsar(clase(2));
      expect(pares('app-detalle-clase dl div')[2]).toBe('Sala IBC 2-C (+2-B) · capacidad 40');
    });

    it('en las clases del paralelo, la réplica no es otra sala', async () => {
      await abrir(CON_PREDICCION);
      pulsar(clase(2));
      responderAnalisis({
        bloquesParalelo: [
          { idBloque: 0, actividades: ['Cátedra'], actual: true, alumnosConChoque: 0 },
        ],
      });
      expect(filas('.bloques')).toEqual(['Lunes 1 - 2Cátedra · IBC 2-C 0']);
    });

    it('una sala sin capacidad conocida no la menciona', async () => {
      await abrir();
      pulsar(boton('Semestre 2'));
      pulsar(clase(2, 18));
      expect(pares('app-detalle-clase dl div')[2]).toBe('Sala PISCIS 1');
    });

    it('dice el Est. de la planilla, si la sala es Génesis y el tipo del profesor y dónde no puede', async () => {
      const { catalogo, salas, profesores } = ESCENARIO;
      await abrirClase({
        ...CON_PREDICCION,
        catalogo: {
          ...catalogo,
          entradas: catalogo.entradas.map((e) =>
            e.paralelo === 'CCC3003-01' && e.bloque === 8 ? { ...e, est: 41 } : e,
          ),
        },
        salas: salas.map((s) => (s.columna === 4 ? { ...s, genesis: true } : s)),
        profesores: profesores.map((p) =>
          p.nombre === 'EVA LUNA' ? { ...p, tipo: 'AGREGADO' as const, noPuede: [8, 24] } : p,
        ),
      });
      expect(pares('app-detalle-clase dl div')).toEqual([
        'Bloque Martes 3 - 4',
        'Actividad Cátedra',
        'Sala IBC 2-C · Génesis · capacidad 40',
        'Matrícula de la planilla (Est.) 41', // no se divide por las réplicas
        'Profesor EVA LUNA agregado · no puede en Martes 3 - 4, Jueves 7 - 8',
        'En la celda «CCC3003-1»',
      ]);
      responderAnalisis();
    });

    it('sin tipo ni bloques donde no puede, del profesor no agrega nada', async () => {
      await abrirClase();
      expect(pares('app-detalle-clase dl div')[3]).toBe('Profesor EVA LUNA');
      expect(detalle().querySelector('.quien')).toBeNull();
      responderAnalisis();
    });

    describe('quién dicta el paralelo', () => {
      const conClases = (...clases: Partial<Entrada>[]) => {
        const { catalogo } = ESCENARIO;
        const entradas = clases.map((c, i) => entrada({ bloque: i, fila: 2 + i, ...c }));
        return { catalogo: { ...catalogo, entradas } };
      };
      const profesor = () =>
        pares('app-detalle-clase dl div')
          .filter((t) => /^Profesor/.test(t!))
          .join();
      const ayudantia = { actividad: 'AYUDANTIA' };

      it.each([
        ['una ayudantía dice el del paralelo', [ayudantia, ANA], 'Profesor ANA PEREZ'],
        [
          'distinto en cada actividad',
          [ANA, { actividad: 'TALLER', profesores: ['EVA LUNA'] }],
          'Profesores Cátedra: ANA PEREZ · Taller: EVA LUNA',
        ],
        [
          'una actividad sin profesor',
          [{}, { actividad: 'LABORATORIO', profesores: ['EVA LUNA'] }],
          'Profesor Cátedra: sin profesor en la planilla · Laboratorio: EVA LUNA',
        ],
        ['el mismo en todas', [ANA, { ...ANA, actividad: 'TALLER' }], 'Profesor ANA PEREZ'],
        ['ninguno', [{}, ayudantia], 'Profesor sin profesor en la planilla'],
        ['solo ayudantías: no corresponde', [ayudantia], ''],
        [
          'la réplica y los otros paralelos no cuentan',
          [ANA, { replica: true }, { paralelo: 'AAA1001-02' }],
          'Profesor ANA PEREZ',
        ],
      ])('%s', async (_, clases, dice) => {
        await abrir(conClases(...clases));
        pulsar(clase(2));
        expect(profesor()).toBe(dice);
      });
    });

    it('mientras se regenera la fotografía, el detalle sigue diciendo que calcula', async () => {
      await abrirClase();
      responderChoques({ version: 2, replicas: null, bloques: [] });
      pulsar(boton('Regenerar fotografía'));
      responderAnalisis({}, 3); // ya con la versión nueva, y en pantalla todavía está la 2
      expect(texto('app-detalle-clase > [role=status]')).toContain('Calculando');
      http.expectOne(`${API}/fotografia`).flush({ ...ESCENARIO, ...CON_PREDICCION, version: 3 });
      harness.detectChanges();
      responderAnalisis({}, 3);
      expect(texto('app-detalle-clase .cifras dd')).toBe('3');
    });

    it('la clase elegida y las demás de su paralelo siguen en la semana al filtrar', async () => {
      await abrirClase();
      responderAnalisis();
      pulsar(boton('Ninguna'));
      expect(visibles()).toEqual(['CCC3003-01', 'CCC3003-01']);
      expect(texto('.vista')).toBe('Se ve: ninguna asignatura · además, CCC3003-01 · 2 clases');
      expect(pedidoDeChoques().request.body.clases.length).toBe(2);
      pulsar(boton('Martes 9 - 10', detalle())); // un enlace marca su asignatura, como siempre
      responderAnalisis();
      expect(marcadas()).toEqual(['CCC3003']);
      expect(texto('.vista')).not.toContain('además');
    });

    it('la clase elegida queda a la vista', async () => {
      const mover = vi.fn();
      Element.prototype.scrollIntoView = mover; // jsdom no lo tiene
      try {
        await abrirClase();
        expect(mover.mock.contexts).toContain(clase(10));
        responderAnalisis();
      } finally {
        delete (Element.prototype as Partial<Element>).scrollIntoView;
      }
    });

    it('al pasar a otra clase borra el error, y otro escenario cierra el detalle', async () => {
      await abrirClase();
      http.expectOne(`${API}/analisis`).flush({}, { status: 500, statusText: 'x' });
      harness.detectChanges();
      pulsar(clase(13));
      expect(boton('Reintentar')).toBeUndefined();
      responderAnalisis();
      await harness.navigateByUrl('/horario?escenario=otro');
      http.expectOne(API.replace('abc123', 'otro')).flush({ ...ESCENARIO, escenarioId: 'otro' });
      harness.detectChanges();
      expect(pagina.querySelector('app-detalle-clase')).toBeNull();
    });

    it('volver a pulsar la clase elegida lleva al detalle', async () => {
      await abrirClase();
      responderAnalisis();
      clase(10).focus();
      pulsar(clase(10));
      expect(document.activeElement).toBe(detalle().querySelector('h2'));
      http.expectNone(`${API}/analisis`);
    });

    it('muestra las frases de la API tal cual', async () => {
      await abrirClase();
      responderAnalisis();
      expect(textos('.advertencia')).toEqual(ANALISIS.advertencias);
      expect(limpio(detalle())).toContain(ANALISIS.notaProfesor);
      expect(texto('.frase')).toBe(ANALISIS.diagnosticoReparto);
      expect(texto('.horas')).toBe(
        'Horas según MALLAS: cátedra 2/4 · laboratorio 2/0. Faltan 2 h. Sobran 2 h.',
      );
    });

    it('sin choques, sin horas de malla y con un solo paralelo', async () => {
      await abrirClase();
      responderAnalisis({ conflictos: { filas: [] }, horasMalla: null, reparto: null });
      expect(limpio(detalle())).toContain('Ningún alumno choca en este bloque');
      expect(pagina.querySelector('.horas')).toBeNull();
      expect(limpio(detalle())).not.toContain('Reparto');
    });

    it('horas impares: no dice que faltan', async () => {
      await abrirClase();
      responderAnalisis({ horasMalla: { texto: 'taller 2/3', faltan: 1, sobran: 0, impar: true } });
      expect(texto('.horas')).toContain('Horas impares');
      expect(texto('.horas')).not.toContain('Faltan');
    });

    it('horas que calzan', async () => {
      await abrirClase();
      responderAnalisis({
        horasMalla: { texto: 'taller 2/2', faltan: 0, sobran: 0, impar: false },
      });
      expect(texto('.horas')).toBe('Horas según MALLAS: taller 2/2. Calza.');
    });

    it('sin predicción no pide el análisis; al generarla, sí', async () => {
      await abrirClase({});
      http.expectNone(`${API}/analisis`);
      expect(texto('app-detalle-clase > [role=status]')).toContain('genera la predicción');
      expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
      pulsar(boton('Generar predicción'));
      http.expectOne(`${API}/prediccion`).flush({
        escenarioId: 'abc123',
        version: 2,
        fotografia: FOTOGRAFIA,
        avisos: [],
        edicion: ESCENARIO.edicion,
      });
      harness.detectChanges();
      responderAnalisis();
      expect(texto('app-detalle-clase .cifras dd')).toBe('3');
    });

    it('si pide A3, dice también su sala de la planilla', async () => {
      await abrir();
      pulsar(boton('Semestre 2'));
      pulsar(clase(12, 13));
      expect(pares('app-detalle-clase dl div')[2]).toBe('Sala A3★ (pedida; en la planilla, LAB 1)');
      expect(pares('app-detalle-clase dl div')[3]).toBe('Profesores ANA PEREZ, ZOE SIN SIGLA');
    });

    it('al pasar a otra clase, descarta la respuesta de la anterior', async () => {
      await abrirClase();
      responderAnalisis();
      pulsar(clase(13));
      expect(pagina.querySelector('app-detalle-clase .cifras')).toBeNull(); // eran de la anterior
      const anterior = http.expectOne(`${API}/analisis`);
      pulsar(clase(10));
      expect(anterior.cancelled).toBe(true);
      http.expectOne(`${API}/analisis`);
      pulsar(clase(13));
      expect(http.expectOne(`${API}/analisis`).request.body.bloque).toBe(11);
      expect(texto('app-detalle-clase dl dd')).toBe('Martes 9 - 10');
    });

    it('va a otro bloque del paralelo y a otra clase que no estaba a la vista', async () => {
      await abrirClase();
      responderAnalisis();
      pulsar(boton('Martes 9 - 10', detalle()));
      expect(clase(13).getAttribute('aria-current')).toBe('true');
      responderAnalisis();
      expect(visibles()).not.toContain('EEE5005-01');
      pulsar(boton('EEE5005-01', detalle()));
      expect(visibles()).toContain('EEE5005-01'); // marca su asignatura
      expect(marcadas()).toEqual(['AAA1001', 'CCC3003', 'OTR7007', 'EEE5005']);
      expect(http.expectOne(`${API}/analisis`).request.body).toEqual({
        paralelo: 'EEE5005-01',
        bloque: 8,
        fila: 37,
        columna: 23,
        destinos: false,
      });
    });

    it('desde el reparto va a la primera clase del otro paralelo', async () => {
      // La del martes viene antes en los datos, y la del lunes trae primero su réplica.
      const otras = [
        entrada({ paralelo: 'AAA1001-02', bloque: 1, fila: 3, columna: 8, replica: true }),
        entrada({ paralelo: 'AAA1001-02', bloque: 1, fila: 3 }),
      ];
      const { catalogo } = ESCENARIO;
      const entradas = [...catalogo.entradas, ...otras];
      await abrirClase({ ...CON_PREDICCION, catalogo: { ...catalogo, entradas } });
      responderAnalisis();
      pulsar(boton('AAA1001-02', detalle()));
      const { fila, columna } = http.expectOne(`${API}/analisis`).request.body;
      expect([fila, columna]).toEqual([3, 3]);
    });

    it('la que no pasa los filtros sigue en la lista mientras esté marcada', async () => {
      await abrirClase();
      responderAnalisis();
      pulsar(boton('ICI')); // EEE5005 no tiene carrera
      pulsar(boton('EEE5005-01', detalle()));
      http.expectOne(`${API}/analisis`);
      expect(marcadas()).toContain('EEE5005');
      pulsar(pagina.querySelector<HTMLElement>('.abrir-lista')!); // plegada no recibe el foco
      casilla('EEE5005').focus();
      pulsar(casilla('EEE5005'));
      expect(textos('app-lista-lateral label b')).not.toContain('EEE5005');
      expect(document.activeElement).toBe(pagina.querySelector('input[type=search]'));
    });

    it('en celular, la semana pasa al día de la clase, y ahí sigue al cerrar', async () => {
      const dia = () =>
        pagina.querySelector('.dias [aria-pressed=true]')!.getAttribute('aria-label');
      await abrirClase();
      responderAnalisis();
      expect(dia()).toMatch(/^Martes/);
      pulsar(boton('Cerrar'));
      expect(dia()).toMatch(/^Martes/);
    });

    it('Esc también lo cierra desde otra parte, sin mover el foco', async () => {
      const esc = (e: Element) => {
        e.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
        harness.detectChanges();
      };
      await abrirClase();
      responderAnalisis();
      const buscar = pagina.querySelector<HTMLElement>('input[type=search]')!;
      esc(buscar); // ahí borra lo escrito
      expect(pagina.querySelector('app-detalle-clase')).not.toBeNull();
      const otra = clase(2);
      otra.focus();
      esc(otra);
      expect(pagina.querySelector('app-detalle-clase')).toBeNull();
      expect(document.activeElement).toBe(otra);
    });

    it.each([
      ['Cerrar', () => pulsar(boton('Cerrar'))],
      [
        'Esc',
        () => {
          document.activeElement!.dispatchEvent(
            new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }),
          );
          harness.detectChanges();
        },
      ],
    ])('%s lo cierra y devuelve el foco a la clase', async (_, cerrar) => {
      await abrirClase();
      responderAnalisis();
      cerrar();
      expect(pagina.querySelector('app-detalle-clase')).toBeNull();
      expect(document.activeElement).toBe(clase(10));
    });

    it('si la clase ya no está a la vista, al cerrar el foco va al título', async () => {
      await abrirClase();
      responderAnalisis();
      pulsar(boton('Ninguna'));
      expect(pagina.querySelector('app-detalle-clase')).not.toBeNull();
      pulsar(boton('Cerrar'));
      expect(document.activeElement).toBe(pagina.querySelector('h1'));
    });

    it.each([
      [
        '409',
        409,
        { codigo: 'fotografia_desactualizada', mensaje: 'La fotografía no está al día.' },
        'no está al día',
      ],
      ['500', 500, { codigo: 'x', mensaje: 'Falló.' }, 'Falló.'],
      ['502 de un proxy', 502, '<html></html>', 'error 502'],
      ['200 con otra forma', 200, { version: 2, replicas: 20 }, 'no reconoce'],
      ['200 sin réplicas', 200, { version: 2, replicas: null, analisis: ANALISIS }, 'no reconoce'],
      [
        '200 con un reparto sin filas',
        200,
        { version: 2, replicas: 20, analisis: { ...ANALISIS, reparto: {} } },
        'no reconoce',
      ],
    ])('%s: muestra el error, deja los datos y reintenta', async (_, status, cuerpo, dice) => {
      await abrirClase();
      http.expectOne(`${API}/analisis`).flush(cuerpo, { status, statusText: 'x' });
      harness.detectChanges();
      expect(texto('app-detalle-clase > [role=status]')).toContain(dice);
      expect(texto('app-detalle-clase .asignatura')).toContain('Cálculo Inventado');
      pulsar(boton('Reintentar', detalle()));
      expect(document.activeElement).toBe(detalle().querySelector('h2'));
      responderAnalisis();
      expect(texto('app-detalle-clase .cifras dd')).toBe('3');
    });

    it('sin conexión: lo dice', async () => {
      await abrirClase();
      http.expectOne(`${API}/analisis`).error(new ProgressEvent('error'));
      harness.detectChanges();
      expect(texto('app-detalle-clase > [role=status]')).toContain('No hay conexión');
    });

    it.each([
      ['otra versión', 200, { version: 3, replicas: 20, analisis: ANALISIS }],
      ['sin clase en el bloque', 422, { codigo: 'sin_clase_en_bloque', mensaje: 'x' }],
      ['paralelo desconocido', 422, { codigo: 'paralelo_desconocido', mensaje: 'x' }],
      ['paralelo excluido', 422, { codigo: 'paralelo_excluido', mensaje: 'x' }],
      ['clase desconocida', 422, { codigo: 'clase_desconocida', mensaje: 'x' }],
    ])('%s: no muestra cifras y pide cargar de nuevo', async (_, status, cuerpo) => {
      await abrirClase();
      http.expectOne(`${API}/analisis`).flush(cuerpo, { status, statusText: 'x' });
      harness.detectChanges();
      expect(pagina.querySelector('app-detalle-clase .cifras')).toBeNull();
      expect(texto('.cambio')).toContain('El horario o su predicción cambiaron');
      expect(texto('app-detalle-clase > [role=status]')).toContain('su predicción cambiaron');
      pulsar(boton('Cargar de nuevo'));
      expect(pagina.querySelector('app-detalle-clase')).toBeNull();
      http.expectOne(API).flush(ESCENARIO);
    });
  });

  it('muestra como texto el HTML que venga en el archivo', async () => {
    await abrir({
      ...CON_PREDICCION,
      catalogo: {
        entradas: [
          entrada({
            paralelo: HTML,
            actividad: HTML,
            salaVisible: HTML,
            profesores: [HTML],
            texto: HTML,
          }),
        ],
        excluidas: [],
        cursoParalelos: { [HTML]: [HTML] },
      },
      asignaturas: [
        asignatura(HTML, { nombre: HTML, semestre: HTML, carreras: [HTML], tipo: HTML }),
      ],
      profesores: [{ sigla: HTML, nombre: HTML, tipo: '', noPuede: [] }],
      salas: [
        {
          columna: 4,
          nombre: HTML,
          nombreVisible: HTML,
          capacidad: null,
          pool: false,
          genesis: false,
          replicaDe: null,
        },
      ],
    });
    const malla = [{ a: HTML, b: HTML, semestre: HTML, carreras: [HTML], sinAlternativa: true }];
    responderChoques({
      version: 2,
      replicas: 20,
      bloques: [{ bloque: 0, alumnosConChoque: 20, malla }],
    });
    pulsar(clase(2));
    responderAnalisis({
      advertencias: [HTML],
      notaProfesor: HTML,
      diagnosticoReparto: HTML,
      conflictos: { filas: [{ con: HTML, idBloque: 0, alumnos: 1, tambienEn: [] }] },
    });
    pulsar(boton('Profesores'));
    pulsar(pagina.querySelector('app-lista-lateral label input')!);
    expect(limpio(pagina.querySelector('app-lista-lateral label'))).toContain(HTML);
    pulsar(boton('Salas'));
    expect(texto('app-lista-lateral')).toContain(HTML);
    expect(texto('app-detalle-clase')).toContain(`«${HTML}»`);
    expect(texto('.malla li')).toContain(HTML);
    expect(pagina.querySelector('img')).toBeNull();
  });
});
