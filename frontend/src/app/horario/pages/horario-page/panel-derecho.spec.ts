import { registerLocaleData } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { routes } from '../../../app.routes';
import {
  Choques,
  Diagnosticos,
  Entrada,
  Escenario,
  Fotografia,
  ParConChoque,
} from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { ESPERA_CHOQUES } from './horario-page';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios/abc123';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados, con la forma de las respuestas a fixtures/importacion-a/planilla.xlsx.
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
  ...datos,
});
const asignatura = (sigla: string, semestre: string) => ({
  asignatura: sigla,
  nombre: `Nombre de ${sigla}`,
  semestre,
  carreras: ['ICI'],
  tipo: 'NORMAL',
});
const sala = (columna: number, nombre: string, capacidad: number | null, pool = false) => ({
  columna,
  nombre,
  nombreVisible: nombre,
  capacidad,
  pool,
});
const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 1,
  catalogo: {
    entradas: [
      entrada('AAA1001-01', {}),
      entrada('AAA1001-01', { columna: 8, replica: true, columnaReal: 3, salaVisible: 'IBC 2-B' }),
      entrada('CCC3003-01', { bloque: 8, fila: 10 }),
      // El mismo bloque, en otra fila de la planilla: la API no la mira al buscar salas libres.
      entrada('EEE5005-01', { bloque: 8, fila: 37, columna: 18, salaVisible: 'Sala grande' }),
      entrada('CCC3003-01', { bloque: 24, fila: 26, actividad: 'TALLER' }),
    ],
    excluidas: [
      {
        paralelo: 'ZZZ9999-01',
        texto: HTML,
        curso: 'ZZZ9999',
        bloque: 8,
        fila: 10,
        columna: 13,
        motivo: 'asignatura',
      },
      {
        paralelo: 'RESERVADO DECANA-TO',
        texto: 'RESERVADO DECANATO',
        curso: 'RESERVADO DECANA',
        bloque: 9,
        fila: 11,
        columna: 13,
        motivo: 'asignatura',
      },
    ],
    cursoParalelos: {
      AAA1001: ['AAA1001-01'],
      CCC3003: ['CCC3003-01'],
      EEE5005: ['EEE5005-01'],
    },
  },
  asignaturas: [asignatura('AAA1001', '1'), asignatura('CCC3003', '3'), asignatura('EEE5005', '5')],
  profesores: [],
  bloquesProtegidos: [24],
  salas: [
    sala(4, 'IBC 2-C', 40),
    sala(9, 'IBC 2-B', 40),
    sala(14, 'LAB 1', null),
    sala(19, 'Sala grande', null, true),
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

const PAR: ParConChoque = {
  a: 'CCC3003-01',
  b: 'EEE5005-01',
  alumnos: 3,
  bloques: [{ idBloque: 8, alumnos: 3 }],
};
const fotografia = (choquesTop: ParConChoque[]): Fotografia => ({
  resumen: {
    alumnos: 30,
    alumnosConChoque: 3,
    porcentajeConChoque: 10,
    choques: 3,
    ventanasPorAlumno: 1,
    desbalance: 0,
    choquesTop,
  },
  replicas: 7,
  busquedaLocal: true,
});
const CON_PREDICCION: Partial<Escenario> = { version: 2, fotografia: fotografia([PAR]) };

// Con 7 réplicas, en desorden: 21 alumnos simulados son 3, y 35 son 5.
const CHOQUES: Choques = {
  version: 2,
  replicas: 7,
  bloques: [
    { bloque: 0, alumnosConChoque: 0, malla: [] },
    { bloque: 8, alumnosConChoque: 21, malla: [] },
    { bloque: 24, alumnosConChoque: 35, malla: [] },
  ],
};
const hora = (paralelo: string, faltan: number, datos = {}) => ({
  paralelo,
  curso: paralelo.slice(0, 7),
  tipos: [],
  faltan,
  sobran: 0,
  otras: [],
  impar: false,
  sinHorario: false,
  texto: 'cátedra 2/4',
  ...datos,
});
const VACIOS: Diagnosticos = {
  version: 1,
  replicas: null,
  malla: [],
  profesores: [],
  a3: [],
  salasPropias: { sugerencias: [], piscisSinEspacio: 0 },
  distribucion: { sugerencias: [], sobrecupo: { clases: 0, alumnos: 0 } },
  fuera: { grupos: [], reservas: [] },
  horas: [],
  paralelosSinClases: [],
  filtro: null,
  avisosForma: [],
};
const claseProfesor = (paralelo: string) => ({
  paralelo,
  actividad: 'CATEDRA',
  texto: '',
  conTaller: false,
  columna: 3,
});
const DIAGNOSTICOS: Diagnosticos = {
  ...VACIOS,
  version: 2,
  replicas: 7,
  profesores: [
    { nombre: 'ANA PEREZ', dobles: [], noDisp: [], bloqueado: false },
    {
      nombre: 'EVA LUNA',
      dobles: [],
      noDisp: [{ id: 24, clases: [claseProfesor('CCC3003-01')] }],
      bloqueado: false,
    },
  ],
  distribucion: { sugerencias: [], sobrecupo: { clases: 2, alumnos: 21 } },
  fuera: {
    grupos: [],
    reservas: [{ fila: 11, columna: 13, bloque: 9, sala: 'LAB 1', texto: 'RESERVADO DECANATO' }],
  },
  horas: [
    hora('EEE5005-01', 2),
    hora('BBB2002-02', 6, { sinHorario: true }),
    hora('AAA1001-01', 0),
    hora('CCC3003-01', 1, { impar: true }),
  ],
};

describe('El panel derecho sin una clase elegida', () => {
  let http: HttpTestingController;
  let harness: RouterTestingHarness;
  let pagina: HTMLElement;

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    TestBed.configureTestingModule({
      providers: [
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
    http.match((r) => r.url.endsWith('/vigencia')); // su prueba está en mover.spec.ts
    http.verify();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  const limpio = (e: Element | null | undefined) => e?.textContent!.replace(/\s+/g, ' ').trim();
  const texto = (selector: string) => limpio(pagina.querySelector(selector));
  const textos = (selector: string) => [...pagina.querySelectorAll(selector)].map(limpio);
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find(
      (b) => limpio(b) === nombre || b.getAttribute('aria-label') === nombre,
    )!;
  const pulsar = (elemento: Element) => {
    (elemento as HTMLElement).click();
    harness.detectChanges();
  };
  const esc = (desde: Element = document.activeElement ?? document.body) => {
    desde.dispatchEvent(
      new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }),
    );
    harness.detectChanges();
  };

  /** Con `ancha`, los paneles van a los lados y el diagnóstico está a la vista. */
  async function abrir(cambios: Partial<Escenario> = {}, ancha = true) {
    vi.stubGlobal('matchMedia', () => ({
      matches: ancha,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    }));
    harness = await RouterTestingHarness.create('/horario?escenario=abc123');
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
  /** Los de todo el horario: sin `clases`. Los de lo visible son otro pedido. */
  const deTodos = () =>
    http.expectOne((p) => p.url === `${API}/choques` && !('clases' in (p.body as object)));
  const responderChoques = (datos: Partial<Choques> = {}) => {
    deTodos().flush({ ...CHOQUES, ...datos });
    harness.detectChanges();
  };
  const responderLibres = (bloque: number, columnas: number[], version = 2) => {
    const salas = columnas.map((columna) => ({ columna }));
    http
      .expectOne(`${API}/salas-libres?bloque=${bloque}`)
      .flush({ escenarioId: 'abc123', version, bloque, salas });
    harness.detectChanges();
  };
  const abrirListo = async (cambios = CON_PREDICCION) => {
    await abrir(cambios);
    responderDiagnosticos();
    responderChoques();
  };
  /** El análisis de la clase a la que se saltó, sin responder. */
  const analisis = () => http.expectOne(`${API}/analisis`).request.body;

  describe('el diagnóstico', () => {
    it('muestra los pares tal como vienen y divide por las réplicas los bloques, de más a menos', async () => {
      await abrirListo();
      expect(textos('.asunto .fila')).toEqual(['Martes 3 - 4 3 con choque']);
      expect(textos('.asunto .par')).toEqual(['CCC3003-01 × EEE5005-01']);
      expect(texto('.por-bloque summary')).toBe('Todos los bloques con choque · 2');
      expect(textos('.por-bloque .linea')).toEqual([
        'Jueves 7 - 8 · 5 con choque',
        'Martes 3 - 4 · 3 con choque',
      ]);
    });

    it('salta a la clase aunque su semestre no esté marcado', async () => {
      await abrirListo();
      expect(textos('app-semana .clase b')).toEqual(['AAA1001-01']);
      pulsar(pagina.querySelector('.asunto')!);
      expect(analisis()).toMatchObject({ paralelo: 'CCC3003-01', bloque: 8, fila: 10 });
      expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
      expect(textos('app-semana .clase b')).toContain('CCC3003-01');
      expect(pagina.querySelector('app-panel-diagnostico')).toBeNull();

      pulsar(boton('Cerrar')); // vuelve el diagnóstico, sin pedirlo otra vez
      expect(textos('.asunto').length).toBe(1);
      expect(textos('app-semana .clase b')).toContain('CCC3003-01');
    });

    it('un par que choca en varios bloques es una fila, y avisa si puede haber más de diez', async () => {
      const bloques = [
        { idBloque: 8, alumnos: 3 },
        { idBloque: 24, alumnos: 1 },
      ];
      await abrirListo({
        version: 2,
        fotografia: fotografia([{ ...PAR, bloques }, ...Array(9).fill(PAR)]),
      });
      expect(texto('.asunto')).toContain('Martes 3 - 4, Jueves 7 - 8');
      expect(texto('.asunto')).toContain('Chocan en 2 bloques');
      expect(texto('app-panel-diagnostico')).toContain('puede haber otros');
    });

    it('los otros controles: el sobrecupo no se divide y cada clase tiene su salto', async () => {
      await abrirListo();
      expect(texto('.sobrecupo')).toContain('Sala con sobrecupo · 2 Faltan 21 puestos');
      expect(texto('.no-disponible')).toBe(
        'Profesor no disponible · 1 CCC3003-01 · Jueves 7 - 8 · EVA LUNA',
      );
      expect(texto('.protegidas')).toBe(
        'Clases en clave protegida · 1 CCC3003-01 tal · Jueves 7 - 8 · IBC 2-C',
      );
      // Ni las que no faltan ni las impares, donde el total calza.
      expect(textos('.horas .linea')).toEqual([
        'EEE5005-01 · faltan 2 h cátedra 2/4',
        'BBB2002-02 · faltan 6 h sin clases · cátedra 2/4',
      ]);
      expect(pagina.querySelectorAll('.horas button').length).toBe(1);
      expect(texto('app-panel-diagnostico .nota')).toContain('no revisa 2 salas sin capacidad');

      pulsar(pagina.querySelector('.no-disponible button')!);
      expect(analisis()).toMatchObject({ paralelo: 'CCC3003-01', bloque: 24 });
    });

    it('sin predicción lo dice, no pide los choques y los otros controles funcionan', async () => {
      await abrir();
      responderDiagnosticos({
        version: 1,
        profesores: [],
        horas: [],
        distribucion: { sugerencias: [], sobrecupo: { clases: 0, alumnos: 0 } },
      });
      expect(texto('app-panel-diagnostico')).toContain('Sin predicción no se pueden detectar');
      expect(textos('.cero')).toEqual([
        'Sala con sobrecupo · 0',
        'Profesor no disponible · 0',
        'Horas que faltan · 0',
      ]);
      expect(texto('.protegidas summary')).toBe('Clases en clave protegida · 1');
    });

    it('con la predicción vencida no muestra ningún choque y ofrece regenerarla', async () => {
      await abrir(CON_PREDICCION);
      responderDiagnosticos();
      expect(textos('.asunto')).toEqual([]); // todavía no se sabe si está al día
      responderChoques({ replicas: null, bloques: [] });
      expect(textos('.asunto')).toEqual([]);
      expect(texto('app-panel-diagnostico')).toContain('la predicción no está al día');
      expect(boton('Regenerar fotografía')).toBeTruthy();
    });

    it('sin choques lo dice', async () => {
      await abrir({ version: 2, fotografia: fotografia([]) });
      responderDiagnosticos();
      responderChoques({ bloques: [] });
      expect(texto('app-panel-diagnostico')).toContain('Sin choques en esta predicción');
    });

    it('si solo chocan cursos de servicio, que no vienen por par, lo dice', async () => {
      await abrir({ version: 2, fotografia: fotografia([]) });
      responderDiagnosticos();
      responderChoques();
      expect(texto('app-panel-diagnostico')).toContain('Solo hay choques entre cursos de servicio');
      expect(textos('.por-bloque .linea').length).toBe(2);
    });

    it('si algo falla, dice el motivo y se reintenta solo eso', async () => {
      await abrir(CON_PREDICCION);
      responderDiagnosticos();
      deTodos().flush({ codigo: 'x', mensaje: 'Se cayó.' }, { status: 500, statusText: 'Error' });
      harness.detectChanges();
      expect(texto('app-panel-diagnostico .mal')).toBe(
        'No se pudieron calcular los choques. Se cayó.',
      );
      pulsar(boton('Reintentar'));
      expect(document.activeElement).toBe(pagina.querySelector('app-panel-diagnostico h2'));
      responderChoques();
      expect(textos('.asunto').length).toBe(1);
    });

    it('una respuesta con otra forma es un error, no una pantalla rota', async () => {
      await abrir();
      http.expectOne(`${API}/diagnosticos`).flush({ version: 1 });
      harness.detectChanges();
      expect(texto('app-panel-diagnostico .mal')).toContain('no reconoce');
    });

    it('si responde otra versión, no la muestra y ofrece cargar de nuevo', async () => {
      await abrir(CON_PREDICCION);
      responderDiagnosticos();
      responderChoques({ version: 3 });
      expect(textos('.asunto')).toEqual([]);
      expect(texto('.cambio')).toContain('Cárgalo de nuevo');
    });

    it('al generar la predicción vuelve a pedir todo', async () => {
      await abrir();
      responderDiagnosticos({ version: 1 });
      pulsar(boton('Generar predicción'));
      http.expectOne(`${API}/prediccion`).flush({
        escenarioId: 'abc123',
        avisos: [],
        edicion: ESCENARIO.edicion,
        ...CON_PREDICCION,
      });
      harness.detectChanges();
      responderDiagnosticos();
      responderChoques();
      expect(textos('.asunto').length).toBe(1);
    });

    it('con el panel plegado no pide nada hasta abrirlo', async () => {
      await abrir();
      http.expectOne(`${API}/diagnosticos`); // se cancela al plegar
      pulsar(boton('Panel'));
      expect(pagina.querySelector('app-panel-diagnostico')).toBeNull();
      http.expectNone(`${API}/diagnosticos`);
      pulsar(boton('Panel'));
      responderDiagnosticos({ version: 1 });
      expect(textos('.horas .linea').length).toBe(2);
    });
  });

  describe('las salas de un bloque', () => {
    const filas = () => textos('app-salas-bloque li');
    const MARTES = 'Ver las salas de Martes 3 - 4';

    it('muestra quién ocupa cada sala, aunque la API la dé por libre', async () => {
      await abrirListo();
      pulsar(boton(MARTES));
      expect(filas()[3]).not.toContain('Libre');
      responderLibres(8, [19]);
      expect(filas()).toEqual([
        'IBC 2-C capacidad 40 CCC3003-01 cát',
        'IBC 2-B capacidad 40 No disponible',
        `LAB 1 sin capacidad en la planilla ${HTML} no está en la semana`,
        'Sala grande se pide · sin capacidad en la planilla EEE5005-01 cát',
      ]);
      expect(pagina.querySelector('app-salas-bloque img')).toBeNull();
      expect(document.activeElement).toBe(pagina.querySelector('app-salas-bloque h2'));
      expect(boton(MARTES).getAttribute('aria-pressed')).toBe('true');
    });

    it('dice cuáles están libres y cuáles reservadas, una sola vez', async () => {
      await abrirListo();
      pulsar(boton('Ver las salas de Martes 5 - 6'));
      responderLibres(9, [4, 19]);
      expect(filas().map((f) => f!.split(' ').at(-1))).toEqual([
        'Libre',
        'disponible',
        'Reservada',
        'Libre',
      ]);
      expect(filas()[2]).not.toContain('RESERVADO');
    });

    it('una réplica lleva a la clase de su sala real', async () => {
      await abrirListo();
      pulsar(boton('Ver las salas de Lunes 1 - 2'));
      responderLibres(0, []);
      expect(filas()[1]).toBe('IBC 2-B capacidad 40 AAA1001-01 cát réplica');
      pulsar(pagina.querySelectorAll('app-salas-bloque .enlace')[1]);
      expect(analisis()).toMatchObject({ paralelo: 'AAA1001-01', columna: 3 });
    });

    it('la clave protegida también se dice', async () => {
      await abrirListo();
      pulsar(boton('Ver las salas de Jueves 7 - 8'));
      responderLibres(24, []);
      expect(texto('app-salas-bloque .ayuda')).toBe('Jueves 7 - 8 · clave protegida');
    });

    it('Esc y «Cerrar» vuelven al diagnóstico y al botón del bloque', async () => {
      await abrirListo();
      pulsar(boton(MARTES));
      responderLibres(8, []);
      esc(pagina.querySelector('input[type=search]')!); // ahí borra lo escrito
      expect(pagina.querySelector('app-salas-bloque')).not.toBeNull();
      esc();
      expect(pagina.querySelector('app-salas-bloque')).toBeNull();
      expect(textos('.asunto').length).toBe(1);
      expect(document.activeElement).toBe(boton(MARTES));

      pulsar(boton(MARTES)); // sin pedirlas otra vez: es la misma versión
      pulsar(boton('Cerrar'));
      expect(document.activeElement).toBe(boton(MARTES));
    });

    it('si no se sabe qué está libre, no lo inventa', async () => {
      await abrirListo();
      pulsar(boton(MARTES));
      http
        .expectOne(`${API}/salas-libres?bloque=8`)
        .flush({ codigo: 'x', mensaje: 'Se cayó.' }, { status: 500, statusText: 'Error' });
      harness.detectChanges();
      expect(texto('app-salas-bloque .mal')).toContain('Se cayó.');
      expect(filas()[0]).toContain('CCC3003-01');
      expect(filas()[1]).toBe('IBC 2-B capacidad 40');
      pulsar(boton('Reintentar'));
      responderLibres(8, []);
      expect(filas()[1]).toContain('No disponible');
    });

    it('un bloque elegido cierra el detalle de la clase, y al revés', async () => {
      await abrirListo();
      pulsar(pagina.querySelector('[data-celda="2-3"]')!);
      analisis();
      pulsar(boton(MARTES));
      responderLibres(8, []);
      expect(pagina.querySelector('app-detalle-clase')).toBeNull();
      pulsar(pagina.querySelector('[data-celda="2-3"]')!);
      analisis();
      expect(pagina.querySelector('app-salas-bloque')).toBeNull();
      expect(boton(MARTES).getAttribute('aria-pressed')).toBe('false');
    });

    it('si vuelven con «Panel» o al salir de «Ampliar», no se llevan el foco', async () => {
      await abrirListo();
      pulsar(boton(MARTES));
      responderLibres(8, []);
      const titulo = () => pagina.querySelector('app-salas-bloque h2');
      expect(document.activeElement).toBe(titulo());

      pulsar(boton('Panel'));
      expect(titulo()).toBeNull();
      pulsar(boton('Panel'));
      expect(titulo()).not.toBeNull();
      expect(document.activeElement).not.toBe(titulo());

      pulsar(boton('Ampliar la semana'));
      expect(titulo()).toBeNull();
      esc();
      expect(titulo()).not.toBeNull();
      expect(document.activeElement).not.toBe(titulo());
    });

    it('con el panel plegado o la semana ampliada, se ven igual', async () => {
      await abrirListo();
      pulsar(boton('Panel'));
      pulsar(boton(MARTES));
      responderLibres(8, []);
      expect(filas().length).toBe(4);
    });
  });

  describe('con poco ancho', () => {
    it('no pide nada hasta pulsar «Diagnóstico», que lo abre y lo cierra', async () => {
      await abrir(CON_PREDICCION, false);
      http.expectNone(`${API}/diagnosticos`);
      const abre = boton('Diagnóstico');
      expect(abre.getAttribute('aria-expanded')).toBe('false');
      expect(pagina.querySelector('.tablero.con-detalle')).toBeNull();

      pulsar(abre);
      responderDiagnosticos();
      responderChoques();
      expect(abre.getAttribute('aria-expanded')).toBe('true');
      expect(pagina.querySelector('.tablero.con-detalle')).not.toBeNull();
      expect(document.activeElement).toBe(pagina.querySelector('app-panel-diagnostico h2'));

      esc();
      expect(pagina.querySelector('.tablero.con-detalle')).toBeNull();
    });

    it('saltar a una clase o a un bloque reemplaza la hoja y muestra su día', async () => {
      await abrir(CON_PREDICCION, false);
      pulsar(boton('Diagnóstico'));
      responderDiagnosticos();
      responderChoques();
      pulsar(pagina.querySelector('.por-bloque .linea')!); // Jueves 7 - 8
      responderLibres(24, []);
      expect(texto('.dias [aria-pressed=true]')).toContain('Ju');
      pulsar(pagina.querySelector('app-salas-bloque .enlace')!);
      analisis();
      pulsar(boton('Cerrar'));
      expect(pagina.querySelector('.tablero.con-detalle')).toBeNull();
    });
  });

  it('los choques de lo visible siguen siendo otro pedido', async () => {
    await abrirListo();
    vi.advanceTimersByTime(ESPERA_CHOQUES);
    expect(http.expectOne(`${API}/choques`).request.body).toEqual({
      clases: [{ fila: 2, columna: 3 }],
    });
  });
});
