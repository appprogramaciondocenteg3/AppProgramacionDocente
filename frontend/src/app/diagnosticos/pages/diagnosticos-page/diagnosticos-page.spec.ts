import { registerLocaleData } from '@angular/common';
import { HttpRequest, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import {
  ClaseDiagnostico,
  Combinaciones,
  Diagnosticos,
  Entrada,
  Escenario,
  RepartoAsignatura,
} from '../../../escenario/interfaces/escenario';
import { routes } from '../../../app.routes';
import { API_URL } from '../../../shared/api-url';
import { conCuenta, sesionDe } from '../../../shared/pruebas/cuenta';
import { SesionService } from '../../../shared/services/sesion.service';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios/abc123';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados, con la forma de las respuestas a fixtures/diagnosticos-demo/planilla.xlsx.
const entrada = (paralelo: string, bloque: number, columna = 3): Entrada => ({
  paralelo,
  bloque,
  actividad: 'CATEDRA',
  profesor: '',
  sala: 'IBC 2-C',
  salaVisible: 'IBC 2-C',
  pideA3: false,
  profesores: [],
  texto: paralelo,
  fila: 2 + bloque,
  columna,
  replica: false,
  columnaReal: null,
  est: null,
});
const asignatura = (sigla: string, semestre: string, carreras = ['ICI']) => ({
  asignatura: sigla,
  nombre: `Nombre de ${sigla}`,
  semestre,
  carreras,
  tipo: 'NORMAL',
});
const sala = (columna: number, nombre: string, capacidad: number | null, pool = false) => ({
  columna,
  nombre,
  nombreVisible: nombre,
  capacidad,
  pool,
  genesis: false,
  replicaDe: null,
});
const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 2,
  catalogo: {
    entradas: [
      entrada('AAA1001-01', 0),
      entrada('AAA1001-02', 6),
      entrada('KKK1101-01', 6, 13),
      entrada('KKK1101-02', 19),
      entrada('CCC3003-01', 17),
      entrada('LLL3303-01', 17, 13),
    ],
    excluidas: [],
    cursoParalelos: {
      AAA1001: ['AAA1001-01', 'AAA1001-02'],
      KKK1101: ['KKK1101-01', 'KKK1101-02'],
      CCC3003: ['CCC3003-01'],
      LLL3303: ['LLL3303-01'],
    },
  },
  asignaturas: [
    asignatura('AAA1001', '1', ['ICI', 'INF']),
    asignatura('CCC3003', '3'),
    asignatura('KKK1101', '1'),
    asignatura('LLL3303', '3'),
    asignatura('ZZZ9999', ''),
  ],
  profesores: [],
  bloquesProtegidos: [24],
  salas: [
    sala(4, 'IBC 2-C', 40),
    sala(9, 'IBC 2-B', 40),
    sala(14, 'LAB 1', null),
    sala(19, 'PISCIS', null, true),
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

const clase = (
  paralelo: string,
  bloque: number,
  columna = 3,
  actividad = 'CATEDRA',
): ClaseDiagnostico => ({
  paralelo,
  bloque,
  actividad,
  profesor: '',
  sala: 'A3*',
  fila: 2 + bloque,
  columna,
  replica: false,
});

const DIAGNOSTICOS: Diagnosticos = {
  version: 2,
  replicas: 4,
  malla: [
    {
      a: 'AAA1001-02',
      b: 'KKK1101-01',
      semestre: '1',
      carreras: ['ICI'],
      sinAlternativa: false,
      bloques: [6],
      combinaciones: { sinChoque: 3, total: 4 },
    },
    {
      a: 'CCC3003-01',
      b: 'LLL3303-01',
      semestre: '3',
      carreras: ['ICI'],
      sinAlternativa: true,
      bloques: [17],
      combinaciones: null,
    },
  ],
  profesores: [
    {
      nombre: 'ANA PEREZ',
      dobles: [
        {
          id: 10,
          clases: [
            {
              paralelo: 'AAA1001-02',
              actividad: 'CATEDRA',
              texto: 'ANA PEREZ',
              conTaller: false,
              columna: 3,
            },
            {
              paralelo: 'BBB2002-01',
              actividad: 'LABORATORIO',
              texto: 'ANA PEREZ',
              conTaller: false,
              columna: 13,
            },
          ],
        },
      ],
      noDisp: [],
      bloqueado: true,
    },
  ],
  a3: [
    { bloque: 17, clases: [clase('CCC3003-01', 17), clase('LLL3303-01', 17, 13)] },
    { bloque: 19, clases: [clase('LLL3303-01', 19, 13, 'AYUDANTIA')] },
  ],
  salasPropias: {
    sugerencias: [
      {
        e: { ...clase('EEE5005-01', 8, 18), sala: 'PISCIS' },
        est: 20,
        sala: { columna: 4, nombre: 'IBC 2-C', capacidad: 40, genesis: false },
        cabe: true,
        principal: true,
      },
    ],
    piscisSinEspacio: 2,
  },
  distribucion: {
    sugerencias: [
      {
        id: 6,
        tipo: 'mover',
        a: { e: clase('AAA1001-02', 6), est: 55, de: 3, a: 8 },
        antes: 15,
        despues: 15,
      },
    ],
    // 21 puestos: matrícula de la planilla, no se divide por las 4 réplicas.
    sobrecupo: { clases: 1, alumnos: 21 },
    sobrecupoPorClase: [],
  },
  fuera: {
    grupos: [
      {
        tipo: 'Asignaturas que no están en Asignaturas2027-1',
        texto: HTML,
        motivo: 'asignatura',
        curso: 'ZZZ9999',
        celdas: [{ fila: 10, columna: 13, bloque: 8 }],
      },
      {
        tipo: 'Paralelos que no están en CursosYProfes',
        texto: 'AAA1001-3',
        motivo: 'paralelo',
        curso: 'AAA1001',
        celdas: [{ fila: 16, columna: 3, bloque: 14 }],
      },
    ],
    reservas: [{ fila: 11, columna: 13, bloque: 9, sala: 'LAB 1', texto: 'RESERVADO DECANATO' }],
  },
  horas: [
    {
      paralelo: 'BBB2002-02',
      curso: 'BBB2002',
      tipos: [],
      faltan: 6,
      sobran: 0,
      otras: [],
      impar: false,
      sinHorario: true,
      texto: 'cátedra 0/4 · laboratorio 0/2',
    },
    {
      paralelo: 'AAA1001-02',
      curso: 'AAA1001',
      tipos: [],
      faltan: 0,
      sobran: 0,
      otras: [],
      impar: true,
      sinHorario: false,
      texto: 'cátedra 6/4 · ayudantía 0/2',
    },
  ],
  paralelosSinClases: ['BBB2002-02', 'OTR7007-01'],
  filtro: {
    hoja: 'Asignaturas2027-1',
    asignaturas: 10,
    fuera: ['RESERVADO DECANATO', 'ZZZ9999'],
    dudosos: [{ curso: 'AAA1001', paralelos: ['AAA1001-03'] }],
    // 6 alumnos simulados con 4 réplicas: 1,5.
    sinParalelo: [{ curso: 'OTR7007', pedidos: 6, paralelosFuera: [] }],
  },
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

const SIN_PREDICCION: Diagnosticos = {
  ...DIAGNOSTICOS,
  replicas: null,
  filtro: { ...DIAGNOSTICOS.filtro!, sinParalelo: null },
};

describe('La pantalla Diagnósticos', () => {
  let http: HttpTestingController;
  let harness: RouterTestingHarness;
  let pagina: HTMLElement;

  beforeEach(() => {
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

  afterEach(() => http.verify());

  const limpio = (e: Element | null | undefined) =>
    (e?.textContent ?? '').replace(/\s+/g, ' ').trim();
  const texto = (selector = ':scope') => limpio(pagina.querySelector(selector) ?? pagina);
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === nombre);
  const pulsar = (e: Element | undefined) => {
    (e as HTMLElement).click();
    harness.detectChanges();
  };
  const esDiagnosticos = (p: HttpRequest<unknown>) => p.url === `${API}/diagnosticos`;

  async function abrir(direccion = '/diagnosticos?escenario=abc123') {
    harness = await RouterTestingHarness.create(direccion);
    pagina = harness.routeNativeElement!;
  }

  async function abrirCon(diag: Diagnosticos = DIAGNOSTICOS, escenario: Escenario = ESCENARIO) {
    await abrir();
    http.expectOne(API).flush(escenario);
    harness.detectChanges();
    http.expectOne(esDiagnosticos).flush(diag);
    harness.detectChanges();
  }

  it('sin escenario en la dirección no pide nada y lleva a importar', async () => {
    await abrir('/diagnosticos');
    expect(texto()).toContain('primero importa la planilla');
    expect(pagina.querySelector('a.principal')!.getAttribute('href')).toBe('/importar');
  });

  it('muestra cada sección con lo que entrega la API y un índice con sus cifras', async () => {
    await abrirCon();
    expect(texto('[role=status]')).toContain('promedio de 4 réplicas');
    const indice = [...pagina.querySelectorAll('nav button')].map(limpio);
    expect(indice).toEqual([
      'Choques de malla 2',
      'Profesores 1',
      'Sala A3 3',
      'Salas propias 1',
      'Sobrecupo 1',
      'Fuera de la planilla 3',
      'Horas 4',
      'Lista del semestre 2',
      '¿Se pueden tomar juntas?',
      'Reparto entre paralelos',
    ]);
    expect(pagina.querySelector('nav button .etiqueta')!.className).toContain('roja');

    // Malla: la que no tiene alternativa va primero y dice cuál tiene un solo paralelo.
    expect(texto('app-choques-malla')).toContain(
      'semestre 3 de ICI · Miércoles 7 - 8 · CCC3003 tiene un solo paralelo',
    );
    expect(texto('app-choques-malla details')).toContain('3 de 4 combinaciones no chocan');
    expect(texto('app-profesores')).toContain(
      'Dos clases a la vez · Martes 7 - 8: AAA1001-02 cátedra',
    );
    expect(texto('app-salas')).toContain('Un bloque la pide más de una vez');
    expect(texto('app-salas[seccion=propias]')).toContain('Martes 3 - 4 · PISCIS · 20 est.');
    expect(texto('app-salas[seccion=propias]')).toContain('Otras 2 tienen una sala propia libre');
    // El sobrecupo es matrícula de la planilla: 21, sin dividir por las 4 réplicas.
    expect(texto('app-salas[seccion=distribucion]')).toContain('Faltan 21 puestos');
    expect(texto('app-salas[seccion=distribucion]')).toContain(
      '(55 est.): IBC 2-C → IBC 2-B (libre)',
    );
    // Los textos importados se ven como texto.
    expect(texto('app-fuera')).toContain(HTML);
    expect(pagina.querySelector('app-fuera img')).toBeNull();
    // Primero los paralelos que no están en CursosYProfes, como la app antigua.
    expect(texto('app-fuera details summary')).toBe('Paralelos que no están en CursosYProfes · 1');
    expect(texto('app-fuera')).toContain('RESERVADO DECANATO Martes 5 - 6 · LAB 1');
    expect(texto('app-horas[seccion=horas]')).toContain('el total calza, pero no por tipo');
    expect(texto('app-horas[seccion=horas]')).toContain('BBB2002-02 · OTR7007-01');
    // La reserva ya sale como bloqueo: no se repite entre los textos fuera de la lista.
    const lista = texto('app-horas[seccion=lista]');
    expect(lista).toContain('En el horario pero no en la lista · 1');
    expect(lista).toContain('ZZZ9999');
    expect(lista).not.toContain('RESERVADO');
    expect(lista).toContain('la piden 1,5 alumnos');
  });

  it('cada paralelo nombrado abre su clase en el horario', async () => {
    await abrirCon();
    const enlace = [...pagina.querySelectorAll('app-salas[seccion=a3] a')].find(
      (a) => limpio(a) === 'LLL3303-01',
    )!;
    expect(enlace.getAttribute('href')).toBe(
      '/horario?escenario=abc123&clase=LLL3303-01&bloque=17',
    );
    const sinBloque = pagina.querySelector('app-horas[seccion=horas] a')!;
    expect(sinBloque.getAttribute('href')).toBe('/horario?escenario=abc123&clase=AAA1001-02');
  });

  it('el índice lleva al título de la sección', async () => {
    await abrirCon();
    pulsar(boton('Sala A3 3'));
    expect(document.activeElement?.id).toBe('titulo-a3');
  });

  it('el sobrecupo dice a qué clases, con su sala, y lleva a cada una', async () => {
    await abrirCon({
      ...DIAGNOSTICOS,
      distribucion: {
        ...DIAGNOSTICOS.distribucion,
        sobrecupoPorClase: [
          {
            paralelo: 'AAA1001-02',
            bloque: 6,
            fila: 8,
            columna: 8,
            est: 61,
            capacidad: 40,
            faltan: 21,
          },
        ],
      },
    });
    const sobrecupo = texto('app-salas[seccion=distribucion]');
    expect(sobrecupo).not.toContain('Todavía no se puede ver');
    expect(sobrecupo).toContain(
      'AAA1001-02 Lunes 13 - 14 · IBC 2-B: Est. 61, capacidad 40 · faltan 21',
    );
    const enlace = [...pagina.querySelectorAll('app-salas[seccion=distribucion] a')].find(
      (a) => limpio(a) === 'AAA1001-02',
    )!;
    expect(enlace.getAttribute('href')).toBe(
      '/horario?escenario=abc123&clase=AAA1001-02&bloque=6&columna=8',
    );
  });

  it('sin disponibilidad ni horas en MALLAS lo dice, en vez de una sección vacía', async () => {
    await abrirCon({
      ...DIAGNOSTICOS,
      profesores: [],
      horas: [],
      paralelosSinClases: [],
      hayDatos: { ...DIAGNOSTICOS.hayDatos, disponibilidad: false, horasMallas: false },
    });
    expect(texto('app-profesores')).toContain('Ningún profesor tiene dos clases a la vez.');
    expect(texto('app-profesores')).toContain('La planilla no trae la disponibilidad');
    expect(texto('app-horas[seccion=horas]')).toContain('MALLAS no trae las horas');
    expect(texto()).not.toContain('aquí no se ve nada');
  });

  it('sin predicción lo dice y no ofrece lo que la necesita', async () => {
    await abrirCon(SIN_PREDICCION);
    expect(texto('[role=status]')).toContain('Sin predicción');
    expect(boton('¿Qué pasa con los alumnos?')).toBeUndefined();
    expect(texto('app-reparto')).toContain('Sin predicción no se sabe cómo se reparten');
    expect(texto('app-horas[seccion=lista]')).toContain(
      'Sin predicción no se sabe cuántos alumnos',
    );
  });

  it('filtrar por carrera vuelve a pedir los diagnósticos con esa carrera', async () => {
    await abrirCon();
    pulsar([...pagina.querySelectorAll('.chip')].find((b) => limpio(b) === 'INF'));
    const pedido = http.expectOne(esDiagnosticos);
    expect(pedido.request.params.getAll('carreras')).toEqual(['INF']);
    expect(texto('app-choques-malla')).toContain('Revisando…');
    pedido.flush({ ...DIAGNOSTICOS, malla: [] });
    harness.detectChanges();
    expect(texto('app-choques-malla')).toContain('Solo las de INF.');
    expect(texto('app-choques-malla')).toContain('Ninguna asignatura del mismo semestre coincide');
  });

  it('al cambiar de carrera solo vale el último pedido de diagnósticos', async () => {
    await abrirCon();
    pulsar([...pagina.querySelectorAll('.chip')].find((b) => limpio(b) === 'INF'));
    const primero = http.expectOne(esDiagnosticos);
    pulsar([...pagina.querySelectorAll('.chip')].find((b) => limpio(b) === 'INF'));
    expect(primero.cancelled).toBe(true);
    http.expectOne(esDiagnosticos).flush(DIAGNOSTICOS);
    harness.detectChanges();
    expect(texto('app-choques-malla')).not.toContain('Solo las de INF.');
  });

  it('una respuesta de otra versión no se muestra y ofrece cargar de nuevo', async () => {
    await abrir();
    http.expectOne(API).flush(ESCENARIO);
    harness.detectChanges();
    http.expectOne(esDiagnosticos).flush({ ...DIAGNOSTICOS, version: 3 });
    harness.detectChanges();
    expect(texto()).toContain('cambiaron desde que abriste');
    expect(pagina.querySelector('app-choques-malla')).toBeNull();
    pulsar(boton('Cargar de nuevo'));
    http.expectOne(API).flush({ ...ESCENARIO, version: 3 });
    harness.detectChanges();
    http.expectOne(esDiagnosticos).flush({ ...DIAGNOSTICOS, version: 3 });
    harness.detectChanges();
    expect(pagina.querySelector('app-choques-malla')).not.toBeNull();
  });

  it('si la API falla, muestra su mensaje y permite reintentar', async () => {
    await abrir();
    http.expectOne(API).flush(ESCENARIO);
    harness.detectChanges();
    http
      .expectOne(esDiagnosticos)
      .flush(
        { codigo: 'x', mensaje: 'El servidor no responde.' },
        { status: 500, statusText: 'x' },
      );
    harness.detectChanges();
    expect(texto('[role=status]')).toContain('El servidor no responde.');
    pulsar(boton('Reintentar'));
    http.expectOne(esDiagnosticos).flush(DIAGNOSTICOS);
    harness.detectChanges();
    expect(pagina.querySelector('app-choques-malla')).not.toBeNull();
  });

  it('pide qué pasa con los alumnos de un choque de malla y destaca lo que dice la API', async () => {
    await abrirCon();
    pulsar(boton('¿Qué pasa con los alumnos?'));
    const pedido = http.expectOne((p) => p.url === `${API}/diagnosticos/malla`);
    expect(pedido.request.params.get('a')).toBe('CCC3003-01');
    expect(pedido.request.params.get('b')).toBe('LLL3303-01');
    expect(texto('app-choques-malla')).toContain('Buscando quiénes llevan las dos…');
    pedido.flush({
      version: 2,
      choque: DIAGNOSTICOS.malla[1],
      texto: `Coinciden. 2 quedan en estos dos paralelos, con choque. ${HTML}`,
      resaltados: [{ texto: '2 quedan en estos dos paralelos, con choque.', clase: 'peor' }],
    });
    harness.detectChanges();
    expect(limpio(pagina.querySelector('.frase b.peor'))).toBe(
      '2 quedan en estos dos paralelos, con choque.',
    );
    expect(texto('.frase')).toContain(HTML);
  });

  it('la predicción vencida en un choque de malla muestra el mensaje de la API', async () => {
    await abrirCon();
    pulsar(boton('¿Qué pasa con los alumnos?'));
    http
      .expectOne((p) => p.url === `${API}/diagnosticos/malla`)
      .flush(
        { codigo: 'fotografia_desactualizada', mensaje: 'La predicción no está al día.' },
        { status: 409, statusText: 'x' },
      );
    harness.detectChanges();
    expect(texto('app-choques-malla')).toContain('La predicción no está al día.');
    expect(boton('Reintentar')).toBeDefined();
  });

  describe('¿Se pueden tomar juntas?', () => {
    const marcar = (sigla: string) => {
      const casilla = [
        ...pagina.querySelectorAll<HTMLInputElement>('app-combinaciones input[type=checkbox]'),
      ].find((c) => limpio(c.closest('label')).startsWith(sigla))!;
      casilla.click();
      harness.detectChanges();
    };
    const esCombinaciones = (p: HttpRequest<unknown>) =>
      p.url === `${API}/diagnosticos/combinaciones`;
    const RESULTADO: Combinaciones = {
      version: 2,
      combinaciones: {
        asignaturas: ['CCC3003', 'LLL3303'],
        sinParalelos: [],
        total: 1,
        sinChoque: 0,
        cortado: false,
        minChoques: 1,
        mejores: [{ paralelos: ['CCC3003-01', 'LLL3303-01'], choques: 1, ventanas: 12 }],
        siempreChocan: [{ a: 'CCC3003', b: 'LLL3303' }],
        sinEstaSePuede: ['CCC3003', 'LLL3303'],
      },
    };

    it('si la búsqueda trae otra versión, deja de decir que trabaja', async () => {
      await abrirCon();
      marcar('CCC3003');
      marcar('LLL3303');
      pulsar(boton('Revisar'));
      http.expectOne(esCombinaciones).flush({ ...RESULTADO, version: 3 });
      harness.detectChanges();
      expect(texto()).toContain('cambiaron desde que abriste');
      expect(pagina.querySelector('app-combinaciones progress')).toBeNull();
      expect(boton('Cancelar')).toBeUndefined();
      expect(texto('app-combinaciones')).not.toContain('Ninguna de las');
    });

    it('solo ofrece las asignaturas con paralelos y pide dos o más', async () => {
      await abrirCon();
      expect(texto('app-combinaciones .lista')).not.toContain('ZZZ9999');
      marcar('AAA1001');
      pulsar(boton('Revisar'));
      expect(texto('app-combinaciones')).toContain('Elige dos o más asignaturas distintas.');
      http.expectNone(esCombinaciones);
    });

    it('muestra que trabaja, se puede cancelar y luego da el resultado', async () => {
      await abrirCon();
      marcar('CCC3003');
      marcar('LLL3303');
      pulsar(boton('Revisar'));
      const primero = http.expectOne(esCombinaciones);
      expect(primero.request.params.getAll('asignaturas')).toEqual(['CCC3003', 'LLL3303']);
      expect(texto('app-combinaciones')).toContain('Buscando combinaciones…');
      expect(pagina.querySelector('app-combinaciones progress')).not.toBeNull();
      expect(boton('Revisar')!.getAttribute('aria-disabled')).toBe('true');

      pulsar(boton('Cancelar'));
      expect(primero.cancelled).toBe(true);
      expect(pagina.querySelector('app-combinaciones progress')).toBeNull();

      pulsar(boton('Revisar'));
      http.expectOne(esCombinaciones).flush(RESULTADO);
      harness.detectChanges();
      const r = texto('.resultado');
      expect(r).toContain(
        'No. Ninguna de las 1 combinaciones queda sin choques; lo mínimo es 1 choque.',
      );
      expect(r).toContain('Chocan con cualquier paralelo: CCC3003 con LLL3303.');
      expect(r).toContain('Sí se puede sin CCC3003, o sin LLL3303.');
      expect(r).toContain('CCC3003-01 · LLL3303-01 1 choque · 12 ventanas a la semana');
      // «Ver en el horario» lleva a esa combinación (specs/interfaz-diagnosticos-semana).
      const ver = pagina.querySelector('.resultado a.ver')!;
      expect(limpio(ver)).toBe('Ver en el horario: combinación 1');
      expect(decodeURIComponent(ver.getAttribute('href')!)).toBe(
        '/horario?escenario=abc123&combinacion=CCC3003-01,LLL3303-01',
      );
    });
  });

  it('el reparto de una asignatura viene en alumnos simulados: se divide por las réplicas', async () => {
    await abrirCon();
    const select = pagina.querySelector<HTMLSelectElement>('#reparto-asignatura')!;
    expect([...select.options].map((o) => o.value)).toEqual(['', 'AAA1001', 'KKK1101']);
    select.value = 'AAA1001';
    select.dispatchEvent(new Event('change'));
    harness.detectChanges();
    const pedido = http.expectOne((p) => p.url === `${API}/diagnosticos/reparto`);
    expect(pedido.request.params.get('asignatura')).toBe('AAA1001');
    const respuesta: RepartoAsignatura = {
      version: 2,
      replicas: 4,
      reparto: {
        curso: 'AAA1001',
        total: 40,
        filas: [
          {
            paralelo: 'AAA1001-01',
            numero: '1',
            alumnos: 30,
            chocarian: 6,
            leConviene: 10,
            causas: [{ con: 'KKK1101-01', bloques: ['Lu 13 - 14'], alumnos: 2 }],
            ventanas: 4.25,
          },
        ],
      },
      diagnosticos: { 'AAA1001-01': '-1 tiene más alumnos que los demás paralelos.' },
    };
    pedido.flush(respuesta);
    harness.detectChanges();
    const fila = [...pagina.querySelectorAll('app-reparto tbody td')].map(limpio);
    expect(fila).toEqual([
      'AAA1001-01',
      '7,5',
      '1,5',
      '2,5',
      'chocaría con KKK1101-01 (Lu 13 - 14): 0,5 · 4,3 ventanas en promedio',
    ]);
    expect(texto('app-reparto')).toContain('AAA1001-01 -1 tiene más alumnos');
    expect(texto('app-reparto')).toContain('Sobre los 10 alumnos de AAA1001');
  });

  describe('editar desde aquí', () => {
    const CON_FOTO: Escenario = {
      ...ESCENARIO,
      fotografia: {
        resumen: {
          alumnos: 20,
          alumnosConChoque: 2,
          porcentajeConChoque: 10,
          choques: 2,
          ventanasPorAlumno: 1,
          desbalance: 0,
          choquesTop: [],
        },
        replicas: 4,
        busquedaLocal: false,
      },
    };
    const esCambio = (p: HttpRequest<unknown>) => p.url === `${API}/cambios`;
    const despues = (
      version: number,
      textos: string[],
      porDeshacer = textos.length,
    ): Escenario => ({
      ...CON_FOTO,
      version,
      edicion: { pendientes: textos.map((texto) => ({ texto })), porDeshacer },
    });
    const barra = () => texto('app-barra-edicion');
    const casilla = (nombre: string) =>
      [...pagina.querySelectorAll<HTMLLabelElement>('app-fuera label')]
        .find((l) => limpio(l).startsWith(nombre))!
        .querySelector('input')!;

    it('aplica una sala propia y pide los diagnósticos de la versión nueva', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      pulsar(boton('Cambiar a IBC 2-C'));
      const pedido = http.expectOne(esCambio);
      expect(pedido.request.method).toBe('POST');
      expect(pedido.request.body).toEqual({
        version: 2,
        cambio: {
          tipo: 'sala',
          paralelo: 'EEE5005-01',
          bloque: 8,
          columna: 18,
          salaDestino: 4,
        },
      });
      expect(barra()).toContain('Aplicando el cambio');
      // Mientras tanto, los demás botones no mandan nada.
      pulsar(boton('Aplicar'));
      expect(document.activeElement?.closest('app-barra-edicion')).not.toBeNull();

      pedido.flush(despues(3, ['EEE5005-01: Ma 3 - 4, sala PISCIS → IBC 2-C']));
      harness.detectChanges();
      expect(barra()).toContain('Aplicado: EEE5005-01: Ma 3 - 4, sala PISCIS → IBC 2-C');
      expect(boton('Deshacer (1)')).toBeDefined();
      http.expectOne(esDiagnosticos).flush({
        ...DIAGNOSTICOS,
        version: 3,
        salasPropias: { sugerencias: [], piscisSinEspacio: 0 },
      });
      harness.detectChanges();
      expect(texto()).not.toContain('cambiaron desde que abriste');
      expect(boton('Cambiar a IBC 2-C')).toBeUndefined();
    });

    it('si no llegan los diagnósticos nuevos, la lista de antes no deja aplicar', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      pulsar(boton('Cambiar a IBC 2-C'));
      http.expectOne(esCambio).flush(despues(3, ['EEE5005-01: sala PISCIS → IBC 2-C']));
      harness.detectChanges();
      http
        .expectOne(esDiagnosticos)
        .flush({ codigo: '', mensaje: '' }, { status: 503, statusText: 'x' });
      harness.detectChanges();
      expect(barra()).toContain('No llegó la lista nueva');
      expect(boton('Aplicar')!.getAttribute('aria-disabled')).toBe('true');
      pulsar(boton('Aplicar'));
      http.expectNone(esCambio);

      pulsar(boton('Reintentar'));
      http.expectOne(esDiagnosticos).flush({ ...DIAGNOSTICOS, version: 3 });
      harness.detectChanges();
      expect(barra()).not.toContain('No llegó la lista nueva');
      expect(boton('Aplicar')!.getAttribute('aria-disabled')).toBeNull();
    });

    it('cada botón que se repite dice su bloque o su paralelo', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      const nombre = (b: Element | undefined) => b?.getAttribute('aria-label');
      expect(nombre(boton('Cambiar a IBC 2-C'))).toBe(
        'Cambiar a IBC 2-C: EEE5005-01 en Martes 3 - 4',
      );
      expect(nombre(boton('Aplicar'))).toMatch(/^Aplicar en \S+ \d+ - \d+: /);
      const marcar = [...pagina.querySelectorAll('app-fuera button.enlace')].map(nombre);
      expect(
        marcar.every((n) => n?.startsWith('Marcar todos: ') || n === 'Marcar todas las reservas'),
      ).toBe(true);
    });

    it('aplica una distribución: a una sala libre o intercambiando', async () => {
      const intercambio = {
        id: 6,
        tipo: 'intercambio' as const,
        a: { e: clase('AAA1001-02', 6), est: 55, de: 3, a: 13 },
        b: { e: clase('KKK1101-01', 6, 13), est: 20, de: 13, a: 3 },
        antes: 15,
        despues: 0,
      };
      const conDos: Diagnosticos = {
        ...DIAGNOSTICOS,
        distribucion: {
          ...DIAGNOSTICOS.distribucion,
          sugerencias: [
            ...DIAGNOSTICOS.distribucion.sugerencias,
            intercambio,
            { ...intercambio, id: 9 },
          ],
        },
      };
      await abrirCon(conDos, CON_FOTO);
      const seccion = pagina.querySelector('app-salas[seccion=distribucion]')!;
      const aplicar = [...seccion.querySelectorAll('button')];
      // La segunda del bloque 6 supone aplicada la primera: no se aplica sola.
      expect(aplicar.length).toBe(2);
      expect(limpio(seccion)).toContain('Después del cambio anterior de este bloque.');

      pulsar(aplicar[0]);
      expect(http.expectOne(esCambio).request.body).toEqual({
        version: 2,
        cambio: { tipo: 'sala', paralelo: 'AAA1001-02', bloque: 6, columna: 3, salaDestino: 9 },
      });
    });

    it('el intercambio lleva las dos clases con sus columnas', async () => {
      const conIntercambio: Diagnosticos = {
        ...DIAGNOSTICOS,
        distribucion: {
          ...DIAGNOSTICOS.distribucion,
          sugerencias: [
            {
              id: 6,
              tipo: 'intercambio',
              a: { e: clase('AAA1001-02', 6), est: 55, de: 3, a: 13 },
              b: { e: clase('KKK1101-01', 6, 13), est: 20, de: 13, a: 3 },
              antes: 15,
              despues: 0,
            },
          ],
        },
      };
      await abrirCon(conIntercambio, CON_FOTO);
      pulsar(boton('Aplicar'));
      expect(http.expectOne(esCambio).request.body).toEqual({
        version: 2,
        cambio: {
          tipo: 'intercambio',
          bloque: 6,
          a: { paralelo: 'AAA1001-02', columna: 3 },
          b: { paralelo: 'KKK1101-01', columna: 13 },
        },
      });
    });

    it('borra en un solo cambio lo marcado fuera de la planilla y las reservas', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      const eliminar = () => [...pagina.querySelectorAll('app-fuera button.boton')][0];
      expect(limpio(eliminar())).toBe('Eliminar los marcados');
      pulsar(eliminar());
      http.expectNone(esCambio);

      pulsar(boton('Marcar todos'));
      expect(casilla('AAA1001-3').checked).toBe(true);
      pulsar(casilla('RESERVADO DECANATO'));
      pulsar(casilla(HTML));
      expect(limpio(eliminar())).toBe('Eliminar los 3 marcados');
      pulsar(eliminar());
      const pedido = http.expectOne(esCambio);
      expect(pedido.request.body).toEqual({
        version: 2,
        cambio: {
          tipo: 'eliminarVarios',
          fuera: ['AAA1001-3', HTML],
          reservas: ['RESERVADO DECANATO'],
        },
      });
      pedido.flush(despues(3, ['Se eliminan de la grilla 2 cursos']));
      harness.detectChanges();
      http.expectOne(esDiagnosticos).flush({
        ...DIAGNOSTICOS,
        version: 3,
        fuera: { grupos: [DIAGNOSTICOS.fuera.grupos[0]], reservas: [] },
      });
      harness.detectChanges();
      // Lo borrado ya no está; lo que queda sigue marcado.
      expect(casilla(HTML).checked).toBe(true);
      expect(limpio(eliminar())).toBe('Eliminar el marcado');
    });

    it('deshace con la versión nueva y vuelve a pedir los diagnósticos', async () => {
      await abrirCon({ ...DIAGNOSTICOS, version: 5 }, despues(5, ['Uno', 'Dos'], 2));
      pulsar(boton('Deshacer (2)'));
      const pedido = http.expectOne(`${API}/deshacer`);
      expect(pedido.request.body).toEqual({ version: 5 });
      expect(barra()).toContain('Deshaciendo');
      pedido.flush(despues(6, ['Uno'], 1));
      harness.detectChanges();
      expect(barra()).toContain('Se deshizo: Dos');
      // Mientras llegan los diagnósticos nuevos, «Deshacer» tampoco envía.
      expect(boton('Deshacer (1)')!.getAttribute('aria-disabled')).toBe('true');
      http.expectOne(esDiagnosticos).flush({ ...DIAGNOSTICOS, version: 6 });
      harness.detectChanges();
      expect(texto()).not.toContain('cambiaron desde que abriste');
    });

    it('una edición cierra lo consultado, que era de la versión anterior', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      pulsar(boton('¿Qué pasa con los alumnos?'));
      const malla = http.expectOne((p) => p.url === `${API}/diagnosticos/malla`);
      pulsar(boton('Cambiar a IBC 2-C'));
      http.expectOne(esCambio).flush(despues(3, ['Uno']));
      harness.detectChanges();
      expect(malla.cancelled).toBe(true);
      http.expectOne(esDiagnosticos).flush({ ...DIAGNOSTICOS, version: 3 });
      harness.detectChanges();
      expect(texto()).not.toContain('cambiaron desde que abriste');
      expect(texto('app-choques-malla')).not.toContain('Revisando');
    });

    it('una consulta que ya ve el cambio, antes de su respuesta, no deja el aviso', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      pulsar(boton('Cambiar a IBC 2-C'));
      const cambio = http.expectOne(esCambio);
      // Mientras se aplica se puede consultar; el servidor ya aplicó y responde con la versión 3.
      pulsar(boton('¿Qué pasa con los alumnos?'));
      http
        .expectOne((p) => p.url === `${API}/diagnosticos/malla`)
        .flush({
          version: 3,
          choque: DIAGNOSTICOS.malla[0],
          texto: 'Coinciden.',
          resaltados: [],
        });
      cambio.flush(despues(3, ['Uno']));
      harness.detectChanges();
      http.expectOne(esDiagnosticos).flush({ ...DIAGNOSTICOS, version: 3 });
      harness.detectChanges();
      expect(texto()).not.toContain('cambiaron desde que abriste');
      expect(boton('Deshacer (1)')!.getAttribute('aria-disabled')).not.toBe('true');
    });

    it('un 409 de versión no pisa nada y ofrece cargar de nuevo', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      pulsar(boton('Cambiar a IBC 2-C'));
      http
        .expectOne(esCambio)
        .flush(
          { codigo: 'version_desactualizada', mensaje: 'El escenario cambió.' },
          { status: 409, statusText: 'Conflict' },
        );
      harness.detectChanges();
      expect(texto()).toContain('cambiaron desde que abriste');
      expect(boton('Cargar de nuevo')).toBeDefined();
      // El aviso de arriba puede quedar fuera de la vista: la barra, donde está el foco, lo repite.
      expect(barra()).toContain('El horario cambió en otra ventana: no se aplicó nada.');
      pulsar(pagina.querySelector<HTMLButtonElement>('app-barra-edicion button')!);
      http.expectOne(API);
      http.expectNone(esDiagnosticos);
    });

    it('un 422 muestra el mensaje de la API y deja seguir', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      pulsar(boton('Cambiar a IBC 2-C'));
      http
        .expectOne(esCambio)
        .flush(
          { codigo: 'sala_no_disponible', mensaje: 'Esa sala no está libre en Ma 3 - 4.' },
          { status: 422, statusText: 'Unprocessable Entity' },
        );
      harness.detectChanges();
      expect(barra()).toContain(
        'No se pudo aplicar el cambio. Esa sala no está libre en Ma 3 - 4.',
      );
      pulsar(boton('Cambiar a IBC 2-C'));
      http.expectOne(esCambio);
    });

    it('si se pierde la respuesta no se sabe si quedó: ofrece cargar de nuevo', async () => {
      await abrirCon(DIAGNOSTICOS, CON_FOTO);
      pulsar(boton('Cambiar a IBC 2-C'));
      http.expectOne(esCambio).error(new ProgressEvent('error'));
      harness.detectChanges();
      expect(barra()).toContain('no se sabe si el cambio quedó guardado');
      pulsar([...pagina.querySelectorAll('app-barra-edicion button')][0]);
      http.expectOne(API).flush(despues(3, ['Uno']));
      harness.detectChanges();
      http.expectOne(esDiagnosticos).flush({ ...DIAGNOSTICOS, version: 3 });
      harness.detectChanges();
      expect(barra()).not.toContain('no se sabe');
      expect(boton('Deshacer (1)')).toBeDefined();
    });

    it('sin fotografía los botones no envían y la barra lleva a generarla', async () => {
      await abrirCon();
      expect(boton('Cambiar a IBC 2-C')!.getAttribute('aria-disabled')).toBe('true');
      pulsar(boton('Cambiar a IBC 2-C'));
      pulsar(boton('Aplicar'));
      http.expectNone(esCambio);
      expect(barra()).toContain('genera la predicción');
      expect(pagina.querySelector('app-barra-edicion a')!.getAttribute('href')).toBe(
        '/prediccion?escenario=abc123',
      );
    });
  });

  it('un lector ve todo, sin botones que cambien el horario', async () => {
    TestBed.inject(SesionService).actual.set(sesionDe('lector'));
    await abrirCon();
    expect(texto()).toContain('Fuera de la planilla');
    expect(pagina.querySelector('app-fuera li')).not.toBeNull();
    expect(pagina.querySelector('app-fuera input, app-fuera button')).toBeNull();
    expect(pagina.querySelector('app-salas li')).not.toBeNull();
    expect(pagina.querySelector('app-salas button')).toBeNull();
    expect(pagina.querySelector('app-barra-edicion')).toBeNull();
  });
});
