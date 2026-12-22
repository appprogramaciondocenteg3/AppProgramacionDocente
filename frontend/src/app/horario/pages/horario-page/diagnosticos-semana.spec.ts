import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { routes } from '../../../app.routes';
import {
  ClaseDiagnostico,
  Combinaciones,
  Diagnosticos,
  Entrada,
  Escenario,
} from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { conCuenta } from '../../../shared/pruebas/cuenta';

const API = 'https://api.ejemplo.test/escenarios/abc123';

// Datos inventados (specs/interfaz-diagnosticos-semana). R = 7: así se nota si algo no se divide.
const entrada = (paralelo: string, datos: Partial<Entrada>): Entrada => ({
  paralelo,
  bloque: 0,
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
  est: 30,
  ...datos,
});
const sala = (columna: number, nombre: string) => ({
  columna,
  nombre,
  nombreVisible: nombre,
  capacidad: 40,
  pool: false,
  genesis: false,
  replicaDe: null,
});
const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 2,
  catalogo: {
    entradas: [
      entrada('AAA1001-01', { bloque: 0 }),
      entrada('BBB2002-01', { bloque: 1, fila: 3 }),
      // AAA1001-02 ocupa dos salas en el mismo bloque.
      entrada('AAA1001-02', { bloque: 6, fila: 8 }),
      entrada('AAA1001-02', {
        bloque: 6,
        fila: 8,
        columna: 8,
        sala: 'IBC 2-B',
        salaVisible: 'IBC 2-B',
        est: 55,
      }),
      entrada('CCC3003-01', { bloque: 17, fila: 19, pideA3: true, salaVisible: 'A3★' }),
      entrada('LLL3303-01', { bloque: 17, fila: 19, columna: 13, pideA3: true }),
    ],
    excluidas: [],
    cursoParalelos: {
      AAA1001: ['AAA1001-01', 'AAA1001-02'],
      BBB2002: ['BBB2002-01'],
      CCC3003: ['CCC3003-01'],
      LLL3303: ['LLL3303-01'],
    },
  },
  asignaturas: [
    ['AAA1001', '1'],
    ['BBB2002', '1'],
    ['CCC3003', '3'],
    ['LLL3303', '3'],
  ].map(([asignatura, semestre]) => ({
    asignatura,
    nombre: `Nombre de ${asignatura}`,
    semestre,
    carreras: ['ICI'],
    tipo: 'NORMAL',
  })),
  profesores: [],
  bloquesProtegidos: [],
  salas: [sala(4, 'IBC 2-C'), sala(9, 'IBC 2-B'), sala(14, 'LAB 1')],
  avisos: [],
  informe: {
    cargada: true,
    errores: [],
    avisos: [],
    hojas: [],
    hojasNoLeidas: [],
    aprobacion: null,
  },
  fotografia: {
    resumen: {
      alumnos: 30,
      alumnosConChoque: 10,
      porcentajeConChoque: 33,
      choques: 12,
      ventanasPorAlumno: 2,
      desbalance: 1,
      choquesTop: [],
    },
    replicas: 7,
    busquedaLocal: true,
  },
  edicion: { pendientes: [], porDeshacer: 0 },
};
const SIN_PREDICCION = { fotografia: null };

const claseA3 = (paralelo: string): ClaseDiagnostico => ({
  paralelo,
  bloque: 17,
  actividad: 'CATEDRA',
  profesor: '',
  sala: 'A3*',
  fila: 19,
  columna: 3,
  replica: false,
});
const MALLA = {
  a: 'CCC3003-01',
  b: 'LLL3303-01',
  semestre: '3',
  carreras: ['ICI'],
  sinAlternativa: true,
  bloques: [17],
  combinaciones: null,
};
const DIAGNOSTICOS: Diagnosticos = {
  version: 2,
  replicas: 7,
  malla: [MALLA],
  profesores: [],
  a3: [
    { bloque: 17, clases: [claseA3('CCC3003-01'), claseA3('LLL3303-01')] },
    { bloque: 19, clases: [claseA3('LLL3303-01')] },
  ],
  salasPropias: { sugerencias: [], piscisSinEspacio: 0 },
  distribucion: {
    sugerencias: [],
    sobrecupo: { clases: 1, alumnos: 15 },
    // La de la segunda sala de AAA1001-02.
    sobrecupoPorClase: [
      {
        paralelo: 'AAA1001-02',
        bloque: 6,
        fila: 8,
        columna: 8,
        est: 55,
        capacidad: 40,
        faltan: 15,
      },
    ],
  },
  fuera: { grupos: [], reservas: [] },
  horas: [],
  paralelosSinClases: [],
  filtro: null,
  avisosForma: [],
  hayDatos: {
    disponibilidad: true,
    horasMallas: true,
    capacidades: true,
    semestres: true,
    carreras: true,
    listaSemestre: true,
    paralelosCursos: true,
  },
};
const libre = (columna: number) => ({
  columna,
  nombre: `G${columna}`,
  capacidad: 40,
  genesis: true,
  misma: false,
  cabe: true,
});
const combinaciones = (mejores: Combinaciones['combinaciones']['mejores']): Combinaciones => ({
  version: 2,
  combinaciones: {
    asignaturas: ['AAA1001', 'BBB2002'],
    sinParalelos: [],
    total: 2,
    sinChoque: 1,
    cortado: false,
    minChoques: 0,
    mejores,
  },
});

describe('Diagnósticos en la semana y en el detalle', () => {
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
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    pagina?.remove();
    // Lo que pide el resto de la página tiene su prueba en otros archivos.
    http.match((r) =>
      /\/(vigencia|analisis|choques|pares|ediciones|candidatos|profesores)$/.test(r.url),
    );
    http.verify();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  const limpio = (e: Element | null | undefined) => e?.textContent!.replace(/\s+/g, ' ').trim();
  const texto = (selector: string) => limpio(pagina.querySelector(selector));
  const textos = (selector: string) => [...pagina.querySelectorAll(selector)].map(limpio);
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === nombre)!;
  const casilla = (nombre: string) =>
    [...pagina.querySelectorAll('app-barra-semana label')]
      .find((l) => limpio(l) === nombre)!
      .querySelector('input')!;
  const pulsar = (elemento: Element) => {
    (elemento as HTMLElement).click();
    harness.detectChanges();
  };
  const esperar = (ms: number) => {
    vi.advanceTimersByTime(ms);
    harness.detectChanges();
  };
  /** Espera a que el router cambie la dirección (`whenStable` esperaría los pedidos sin responder). */
  const navegacion = async () => {
    for (let i = 0; i < 60; i++) await Promise.resolve();
    harness.detectChanges();
  };
  /** Los paralelos que se ven en la semana. */
  const enLaSemana = () => [...new Set(textos('app-semana .clase b'))];

  /** Con `ancha`, el panel de diagnóstico está a la vista. */
  async function abrir(cambios: Partial<Escenario> = {}, dir = '', ancha = false) {
    vi.stubGlobal('matchMedia', () => ({
      matches: ancha,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    }));
    harness = await RouterTestingHarness.create(`/horario?escenario=abc123${dir}`);
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina);
    http.expectOne(API).flush({ ...ESCENARIO, ...cambios });
    harness.detectChanges();
  }
  const responderDiagnosticos = (datos: Partial<Diagnosticos> = {}) => {
    http.expectOne(`${API}/diagnosticos`).flush({ ...DIAGNOSTICOS, ...datos });
    harness.detectChanges();
  };
  const vencida = () => {
    http
      .expectOne(`${API}/vigencia`)
      .flush({ version: 2, alDia: false, motivo: 'cambió PREDICCION' });
    harness.detectChanges();
  };

  describe('la A3 pedida más de una vez', () => {
    it('se marca en su bloque con los paralelos que la piden; con una sola, no', async () => {
      await abrir();
      responderDiagnosticos();
      expect(textos('app-semana .a3')).toEqual(['⚠ A3 pedida 2 veces: CCC3003-01, LLL3303-01']);
    });
  });

  describe('«Génesis libres»', () => {
    it('se pide al marcar la casilla y cada bloque dice cuántas tiene', async () => {
      await abrir(SIN_PREDICCION);
      responderDiagnosticos();
      http.expectNone(`${API}/genesis-libres`);

      pulsar(casilla('Génesis libres'));
      http.expectOne(`${API}/genesis-libres`).flush({
        version: 2,
        // El bloque 2 no está en la grilla: no viene.
        bloques: [
          { bloque: 0, salas: [libre(4), libre(9)] },
          { bloque: 1, salas: [libre(4)] },
          { bloque: 3, salas: [] },
        ],
      });
      harness.detectChanges();
      // Una fila por bloque y, en ella, los cinco días: el bloque 0 es la primera celda y el 1, la sexta.
      const genesis = textos('app-semana td .genesis');
      expect(genesis.length).toBe(35);
      expect(genesis[0]).toBe('2 Génesis libres');
      expect(genesis[5]).toBe('1 Génesis libre');
      expect(genesis[10]).toBe('sin Génesis libre');

      pulsar(casilla('Génesis libres'));
      expect(textos('app-semana .genesis')).toEqual([]);
    });

    it('con otra versión no se muestra y ofrece cargar de nuevo', async () => {
      await abrir(SIN_PREDICCION);
      responderDiagnosticos();
      pulsar(casilla('Génesis libres'));
      http.expectOne(`${API}/genesis-libres`).flush({ version: 3, bloques: [] });
      harness.detectChanges();
      expect(textos('app-semana .genesis')).toEqual([]);
      expect(texto('.cambio')).toContain('Cárgalo de nuevo');
    });
  });

  describe('«Alumnos con clase»', () => {
    const pedido = () => http.expectOne((r) => r.url === `${API}/alumnos-con-clase`);

    it('cuenta las asignaturas marcadas y divide por las réplicas', async () => {
      await abrir();
      responderDiagnosticos();
      pulsar(casilla('Alumnos con clase'));
      expect(texto('.estado-choques')).toContain('Contando los alumnos con clase');
      http.expectNone((r) => r.url === `${API}/alumnos-con-clase`);
      esperar(300);
      const r = pedido();
      // Al empezar se marca el primer semestre.
      expect(r.request.params.getAll('asignaturas')).toEqual(['AAA1001', 'BBB2002']);
      r.flush({
        version: 2,
        replicas: 7,
        total: 70,
        porBloque: [{ bloque: 0, alumnos: 35 }],
        sinParalelos: [],
      });
      harness.detectChanges();

      const celdas = pagina.querySelectorAll('app-semana td');
      expect(limpio(celdas[0].querySelector('.con-clase'))).toBe('👥 5 de 10 con clase (50 %)');
      expect(limpio(celdas[1].querySelector('.con-clase'))).toBe('👥 0 de 10 con clase (0 %)');
      expect(celdas[0].classList).toContain('ocupado');
      expect(texto('.estado-choques')).not.toContain('Contando');
    });

    it('sin predicción lo dice y no pide nada', async () => {
      await abrir(SIN_PREDICCION);
      responderDiagnosticos();
      pulsar(casilla('Alumnos con clase'));
      esperar(300);
      http.expectNone((r) => r.url === `${API}/alumnos-con-clase`);
      expect(texto('.estado-choques')).toContain('«Alumnos con clase» necesita la predicción.');
      expect(textos('app-semana .con-clase')).toEqual([]);
    });

    it('con la predicción vencida lo dice y no pide nada', async () => {
      await abrir();
      responderDiagnosticos();
      vencida();
      pulsar(casilla('Alumnos con clase'));
      esperar(300);
      http.expectNone((r) => r.url === `${API}/alumnos-con-clase`);
      expect(texto('.estado-choques')).toContain(
        '«Alumnos con clase» no se ve: la predicción no está al día con el horario.',
      );
    });

    it('un 409 de fotografía vencida deja de pedirlo y lo dice', async () => {
      await abrir();
      responderDiagnosticos();
      pulsar(casilla('Alumnos con clase'));
      esperar(300);
      pedido().flush(
        { codigo: 'fotografia_desactualizada', mensaje: 'La fotografía está desactualizada.' },
        { status: 409, statusText: 'Conflict' },
      );
      harness.detectChanges();
      esperar(300);
      http.expectNone((r) => r.url === `${API}/alumnos-con-clase`);
      expect(texto('.estado-choques')).toContain('no está al día');
    });

    it('un 409 después de que los choques dijeron «al día» marca la predicción vencida (O2)', async () => {
      await abrir();
      responderDiagnosticos();
      pulsar(casilla('Alumnos con clase'));
      esperar(300);
      // Los choques de lo que se ve dicen que está al día…
      for (const c of http.match((r) => r.url === `${API}/choques`))
        c.flush({ version: 2, replicas: 7, bloques: [] });
      harness.detectChanges();
      // …y otra pestaña la cambió antes de este pedido.
      pedido().flush(
        { codigo: 'fotografia_desactualizada', mensaje: 'La fotografía está desactualizada.' },
        { status: 409, statusText: 'Conflict' },
      );
      harness.detectChanges();
      expect(texto('.estado-choques')).toContain(
        '«Alumnos con clase» no se ve: la predicción no está al día con el horario.',
      );
      // Otros choques de la misma versión no la vuelven a dar por al día.
      pulsar(boton('Elegir qué se ve'));
      pulsar(boton('Ninguna'));
      esperar(300);
      for (const c of http.match((r) => r.url === `${API}/choques`))
        c.flush({ version: 2, replicas: 7, bloques: [] });
      harness.detectChanges();
      // «Vencida» se dice antes que «marca asignaturas»: sigue vencida.
      expect(texto('.estado-choques')).toContain('la predicción no está al día con el horario');
    });

    it('tras regenerar (versión nueva), el 409 de la anterior ya no la marca vencida (revisión)', async () => {
      await abrir();
      responderDiagnosticos();
      pulsar(casilla('Alumnos con clase'));
      esperar(300);
      pedido().flush(
        { codigo: 'fotografia_desactualizada', mensaje: 'La fotografía está desactualizada.' },
        { status: 409, statusText: 'Conflict' },
      );
      harness.detectChanges();
      expect(texto('.cifras .vencida')).toContain('no están al día');
      pulsar(boton('Regenerar fotografía'));
      http.expectOne(`${API}/fotografia`).flush({ ...ESCENARIO, version: 3 });
      harness.detectChanges();
      http.match((r) => /\/(diagnosticos|vigencia)$/.test(r.url));
      esperar(300);
      for (const c of http.match((r) => r.url === `${API}/choques`))
        if (!c.cancelled) c.flush({ version: 3, replicas: 7, bloques: [] });
      harness.detectChanges();
      http.match((r) => r.url === `${API}/alumnos-con-clase`);
      expect(pagina.querySelector('.cifras .vencida')).toBeNull();
    });

    it('sin asignaturas marcadas, pide marcarlas', async () => {
      await abrir();
      responderDiagnosticos();
      pulsar(boton('Elegir qué se ve'));
      pulsar(boton('Ninguna'));
      pulsar(casilla('Alumnos con clase'));
      esperar(300);
      http.expectNone((r) => r.url === `${API}/alumnos-con-clase`);
      expect(texto('.estado-choques')).toContain('marca asignaturas en la lista');
    });

    it('al mover una clase no se ven las casillas', async () => {
      await abrir();
      responderDiagnosticos();
      expect(pagina.querySelector('app-barra-semana .capas')).not.toBeNull();
      pulsar(pagina.querySelector('app-semana .clase')!);
      pulsar(boton('Mover esta clase'));
      expect(pagina.querySelector('app-barra-semana .capas')).toBeNull();
      http.match(() => true); // lo que pide mover tiene su prueba en mover.spec.ts
    });
  });

  describe('los choques de malla en el detalle', () => {
    const malla = () => texto('app-detalle-clase .malla');

    it('sin predicción, el par y que con ella se ve cuántos llevan las dos', async () => {
      await abrir(SIN_PREDICCION, '&clase=CCC3003-01&bloque=17');
      responderDiagnosticos();
      expect(malla()).toBe(
        'Coincide con otra del mismo semestre ⚠ En Miércoles 7 - 8: LLL3303-01, semestre 3 de ICI ' +
          '(sin alternativa). Con la predicción se ve cuántos alumnos llevan las dos.',
      );
      http.expectNone((r) => r.url === `${API}/diagnosticos/malla`);
    });

    it('con la predicción, la frase de la API, que ya viene dividida', async () => {
      await abrir({}, '&clase=LLL3303-01&bloque=17');
      responderDiagnosticos();
      expect(malla()).toContain('Buscando quiénes llevan las dos');
      const r = http.expectOne((p) => p.url === `${API}/diagnosticos/malla`);
      expect(r.request.params.get('a')).toBe('CCC3003-01');
      expect(r.request.params.get('b')).toBe('LLL3303-01');
      r.flush({
        version: 2,
        choque: MALLA,
        texto: 'Son del semestre 3 de ICI. 2 alumnos llevan ambas: 2 quedan con choque.',
        resaltados: [{ texto: '2 quedan con choque.', clase: 'peor' }],
      });
      harness.detectChanges();
      // El otro paralelo, con enlace; el semestre ya lo dice la frase.
      expect(malla()).toBe(
        'Coincide con otra del mismo semestre ⚠ En Miércoles 7 - 8: CCC3003-01 (sin alternativa). ' +
          'Son del semestre 3 de ICI. 2 alumnos llevan ambas: 2 quedan con choque.',
      );
      expect(texto('app-detalle-clase .malla b.peor')).toBe('2 quedan con choque.');

      pulsar(boton('CCC3003-01'));
      expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
    });

    it('con la predicción vencida no la pide', async () => {
      await abrir({}, '&clase=CCC3003-01&bloque=17');
      vencida();
      responderDiagnosticos();
      http.expectNone((r) => r.url === `${API}/diagnosticos/malla`);
      expect(malla()).toContain('se ve con la fotografía al día');
    });

    it('si la frase falla, «Reintentar» la vuelve a pedir', async () => {
      await abrir({}, '&clase=LLL3303-01&bloque=17');
      responderDiagnosticos();
      http
        .expectOne((p) => p.url === `${API}/diagnosticos/malla`)
        .flush({ codigo: 'error', mensaje: 'Se cayó.' }, { status: 500, statusText: 'Error' });
      harness.detectChanges();
      expect(malla()).toContain('No se pudo ver cuántos alumnos llevan las dos. Se cayó.');
      pulsar(pagina.querySelector('app-detalle-clase .malla button.boton')!);
      expect(document.activeElement?.textContent).toContain('LLL3303-01'); // el botón desaparece
      http
        .expectOne((p) => p.url === `${API}/diagnosticos/malla`)
        .flush({ version: 2, choque: MALLA, texto: '2 alumnos llevan ambas.', resaltados: [] });
      harness.detectChanges();
      expect(malla()).toContain('2 alumnos llevan ambas.');
    });

    it('un 409 de la frase marca la predicción vencida, y no la versión siguiente (O2, revisión)', async () => {
      await abrir({}, '&clase=LLL3303-01&bloque=17');
      responderDiagnosticos();
      http
        .expectOne((p) => p.url === `${API}/diagnosticos/malla`)
        .flush(
          { codigo: 'fotografia_desactualizada', mensaje: 'La fotografía está desactualizada.' },
          { status: 409, statusText: 'Conflict' },
        );
      harness.detectChanges();
      expect(texto('.cifras .vencida')).toContain('no están al día');
      // Los choques de la misma versión no la vuelven a dar por al día.
      esperar(300);
      for (const c of http.match((r) => r.url === `${API}/choques`))
        c.flush({ version: 2, replicas: 7, bloques: [] });
      harness.detectChanges();
      expect(texto('.cifras .vencida')).toContain('no están al día');
      pulsar(boton('Regenerar fotografía'));
      http.expectOne(`${API}/fotografia`).flush({ ...ESCENARIO, version: 3 });
      harness.detectChanges();
      http.match((r) => /\/(diagnosticos|vigencia)$/.test(r.url));
      esperar(300);
      for (const c of http.match((r) => r.url === `${API}/choques`))
        if (!c.cancelled) c.flush({ version: 3, replicas: 7, bloques: [] });
      harness.detectChanges();
      http.match((r) => r.url === `${API}/diagnosticos/malla`);
      expect(pagina.querySelector('.cifras .vencida')).toBeNull();
    });

    it('una clase sin choques de malla no tiene la sección', async () => {
      await abrir({}, '&clase=AAA1001-01&bloque=0');
      responderDiagnosticos();
      expect(pagina.querySelector('app-detalle-clase .malla')).toBeNull();
    });
  });

  describe('el modo Combinación', () => {
    const COMBINACION = '&combinacion=AAA1001-02,BBB2002-01';
    const pedido = () => http.expectOne((r) => r.url === `${API}/diagnosticos/combinaciones`);

    it('muestra solo esos paralelos, con su número, choques y ventanas', async () => {
      await abrir({}, COMBINACION);
      responderDiagnosticos();
      expect(texto('app-barra-combinacion')).toContain('buscando sus choques');
      const r = pedido();
      expect(r.request.params.getAll('asignaturas')).toEqual(['AAA1001', 'BBB2002']);
      r.flush(
        combinaciones([
          { paralelos: ['AAA1001-01', 'BBB2002-01'], choques: 0, ventanas: 3 },
          { paralelos: ['BBB2002-01', 'AAA1001-02'], choques: 1, ventanas: 4 },
        ]),
      );
      harness.detectChanges();

      expect(texto('app-barra-combinacion p')).toBe(
        'Combinación 2: 2 paralelos · 1 choque · 4 ventanas AAA1001-02 · BBB2002-01',
      );
      // AAA1001-01 es de una asignatura marcada, pero no de la combinación.
      expect(enLaSemana()).toEqual(['BBB2002-01', 'AAA1001-02']);
      expect(pagina.querySelector('app-barra-semana .vista')).toBeNull();

      pulsar(boton('Ver todos los paralelos'));
      await navegacion();
      expect(TestBed.inject(Router).url).toBe('/horario?escenario=abc123');
      expect(pagina.querySelector('app-barra-combinacion')).toBeNull();
      expect(enLaSemana()).toEqual(['AAA1001-01', 'BBB2002-01', 'AAA1001-02']);
      expect(document.activeElement).toBe(pagina.querySelector('h1'));
    });

    it('si ya no está entre las mejores, se ven sus paralelos y lo dice', async () => {
      await abrir({}, COMBINACION);
      responderDiagnosticos();
      pedido().flush(
        combinaciones([{ paralelos: ['AAA1001-01', 'BBB2002-01'], choques: 0, ventanas: 3 }]),
      );
      harness.detectChanges();
      expect(texto('app-barra-combinacion')).toContain(
        'Combinación: 2 paralelos · ya no está entre las mejores',
      );
      expect(enLaSemana()).toEqual(['BBB2002-01', 'AAA1001-02']);
    });

    it('con paralelos que no existen no pide /combinaciones y dice que no está entre las mejores', async () => {
      await abrir({}, '&combinacion=XXX9999-01,,XXX9999-01,AAA1001-02');
      responderDiagnosticos();
      http.expectNone((r) => r.url === `${API}/diagnosticos/combinaciones`);
      expect(texto('app-barra-combinacion p')).toContain(
        'Combinación: 2 paralelos · ya no está entre las mejores',
      );
      expect(enLaSemana()).toEqual(['AAA1001-02']);
    });

    it('si falla, se ven sus paralelos y el mensaje de la API', async () => {
      await abrir({}, COMBINACION);
      responderDiagnosticos();
      pedido().flush({ codigo: 'x', mensaje: 'Se cayó.' }, { status: 500, statusText: 'Error' });
      harness.detectChanges();
      expect(texto('app-barra-combinacion')).toContain('no se pudo revisar. Se cayó.');
    });

    it('cambiar lo marcado en la lista sale del modo, como en la app antigua', async () => {
      await abrir({}, COMBINACION);
      responderDiagnosticos();
      pedido().flush(combinaciones([]));
      harness.detectChanges();
      pulsar(boton('Elegir qué se ve'));
      pulsar(boton('Ninguna'));
      await navegacion();
      expect(TestBed.inject(Router).url).toBe('/horario?escenario=abc123');
      expect(pagina.querySelector('app-barra-combinacion')).toBeNull();
    });

    it('«Alumnos con clase» cuenta las asignaturas de la combinación', async () => {
      // Una sola asignatura: no se piden las combinaciones (no lo es), pero sí sus alumnos con clase.
      await abrir({}, '&combinacion=CCC3003-01');
      responderDiagnosticos();
      pulsar(casilla('Alumnos con clase'));
      esperar(300);
      const r = http.expectOne((p) => p.url === `${API}/alumnos-con-clase`);
      expect(r.request.params.getAll('asignaturas')).toEqual(['CCC3003']);
    });
  });

  describe('el panel de diagnóstico', () => {
    it('el salto del sobrecupo elige la clase de esa sala', async () => {
      await abrir({}, '', true);
      responderDiagnosticos();
      const linea = pagina.querySelector<HTMLElement>('app-panel-diagnostico .sobrecupo .linea')!;
      expect(limpio(linea)).toContain('IBC 2-B: Est. 55');
      pulsar(linea);
      expect(texto('app-detalle-clase h2')).toBe('AAA1001-02');
      // La segunda sala del paralelo en el bloque, no la primera.
      expect(texto('app-detalle-clase dl')).toContain('IBC 2-B');
    });

    it('un 409 de los pares después de que los choques dijeron «al día» ofrece cargar de nuevo', async () => {
      await abrir({}, '', true);
      responderDiagnosticos();
      http
        .expectOne((p) => p.url === `${API}/choques` && !('clases' in (p.body as object)))
        .flush({ version: 2, replicas: 7, bloques: [] });
      http
        .expectOne(`${API}/choques/pares`)
        .flush(
          { codigo: 'fotografia_desactualizada', mensaje: 'Vencida.' },
          { status: 409, statusText: 'Conflict' },
        );
      harness.detectChanges();
      // Antes se quedaba en «Buscando los pares…» para siempre (revisión de la 16c4, O1).
      expect(texto('app-panel-diagnostico [role=status]')).toContain(
        'cambiaron desde que lo abriste',
      );
      expect(texto('.cambio')).toContain('Cárgalo de nuevo');
    });

    it('con la predicción vencida, no pide los pares cada vez que el panel se vuelve a ver', async () => {
      await abrir({}, '', true);
      responderDiagnosticos();
      // El primero sale antes de saber que venció: responde 409.
      http
        .expectOne(`${API}/choques/pares`)
        .flush(
          { codigo: 'fotografia_desactualizada', mensaje: 'Vencida.' },
          { status: 409, statusText: 'Conflict' },
        );
      vencida();
      pulsar(boton('Panel'));
      pulsar(boton('Panel'));
      http.expectNone(`${API}/choques/pares`);
    });
  });
});
