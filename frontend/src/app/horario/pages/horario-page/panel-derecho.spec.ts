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
  CandidatosAgregar,
  Choques,
  ChoquesPares,
  Diagnosticos,
  Entrada,
  Escenario,
  Fotografia,
  ParConChoque,
  Sala,
} from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { ESPERA_CHOQUES } from './horario-page';
import { conCuenta } from '../../../shared/pruebas/cuenta';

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
  est: null,
  ...datos,
});
const asignatura = (sigla: string, semestre: string) => ({
  asignatura: sigla,
  nombre: `Nombre de ${sigla}`,
  semestre,
  carreras: ['ICI'],
  tipo: 'NORMAL',
});
const sala = (
  columna: number,
  nombre: string,
  capacidad: number | null,
  datos: Partial<Sala> = {},
): Sala => ({
  columna,
  nombre,
  nombreVisible: nombre,
  capacidad,
  pool: false,
  genesis: false,
  replicaDe: null,
  ...datos,
});
const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 1,
  catalogo: {
    entradas: [
      entrada('AAA1001-01', {}),
      entrada('AAA1001-01', { columna: 8, replica: true, columnaReal: 3, salaVisible: 'IBC 2-B' }),
      entrada('CCC3003-01', { bloque: 8, fila: 10, est: 41 }),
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
    sala(9, 'IBC 2-B', 40, { replicaDe: 4 }),
    sala(14, 'LAB 1', null, { genesis: true }),
    sala(19, 'Sala grande', null, { pool: true }),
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

/** Todos los pares, en alumnos simulados: con 7 réplicas, 21 son 3. */
const par = (a: string, b: string, alumnos: number, datos = {}) => ({
  a,
  b,
  alumnos,
  servicio: false,
  bloques: [{ idBloque: 8, bloque: 'Martes 3 - 4', alumnos }],
  ...datos,
});
const PARES: ChoquesPares = {
  version: 2,
  replicas: 7,
  pares: [par('CCC3003-01', 'EEE5005-01', 21)],
};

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
  distribucion: { sugerencias: [], sobrecupo: { clases: 0, alumnos: 0 }, sobrecupoPorClase: [] },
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
  // Matrícula de la planilla y cupos de la sala: no se dividen.
  distribucion: {
    sugerencias: [],
    sobrecupo: { clases: 2, alumnos: 21 },
    sobrecupoPorClase: [
      {
        paralelo: 'CCC3003-01',
        bloque: 8,
        fila: 10,
        columna: 3,
        est: 41,
        capacidad: 40,
        faltan: 1,
      },
      {
        paralelo: 'EEE5005-01',
        bloque: 8,
        fila: 37,
        columna: 18,
        est: 60,
        capacidad: 40,
        faltan: 20,
      },
    ],
  },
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

const candidato = (paralelo: string, faltan: Record<string, number>, mallas = 'presente') => ({
  paralelo,
  texto: paralelo.replace('-0', '-'),
  asignatura: paralelo.slice(0, 7),
  faltan,
  totalFaltante: Object.values(faltan).reduce((a, b) => a + b, 0),
  mallas,
});

const CANDIDATOS: CandidatosAgregar = {
  version: 1,
  sinHorario: [candidato('BBB2002-02', { CATEDRA: 4, LABORATORIO: 2 })],
  faltanHoras: [candidato('EEE5005-01', { CATEDRA: 1.5 })],
  prestacionSinHorario: [candidato('PPP9009-01', {}, 'ausente')],
};

describe('El panel derecho sin una clase elegida', () => {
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
    http.match((r) => /\/(vigencia|ediciones|candidatos|profesores)$/.test(r.url));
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
  /** Los de todo el horario son dos pedidos: por bloque y por par. Vencida, los pares dan 409. */
  const responderChoques = (
    datos: Partial<Choques> = {},
    pares: Partial<ChoquesPares> | 'vencida' = {},
  ) => {
    deTodos().flush({ ...CHOQUES, ...datos });
    const pedido = http.expectOne(`${API}/choques/pares`);
    if (pares === 'vencida')
      pedido.flush(
        { codigo: 'fotografia_desactualizada', mensaje: 'La fotografía está desactualizada.' },
        { status: 409, statusText: 'Conflict' },
      );
    else pedido.flush({ ...PARES, ...pares });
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
    it('divide por las réplicas los pares y los bloques, de más a menos', async () => {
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

    it('un par que choca en varios bloques es una fila; se ven todos, primero diez', async () => {
      const bloques = [
        { idBloque: 8, bloque: 'Martes 3 - 4', alumnos: 21 },
        { idBloque: 24, bloque: 'Jueves 7 - 8', alumnos: 7 },
      ];
      await abrir(CON_PREDICCION);
      responderDiagnosticos();
      responderChoques(
        {},
        {
          pares: [
            par('CCC3003-01', 'EEE5005-01', 21, { bloques }),
            ...Array.from({ length: 11 }, (_, i) => par('AAA1001-01', `X${i}`, 7)),
          ],
        },
      );
      expect(texto('app-panel-diagnostico h3')).toBe('Choques entre clases · 12');
      expect(texto('.asunto')).toContain('Martes 3 - 4, Jueves 7 - 8');
      expect(texto('.asunto')).toContain('Chocan en 2 bloques');
      expect(textos('.asunto').length).toBe(10);
      expect(texto('app-panel-diagnostico')).not.toContain('puede haber otros');

      const todos = boton('Ver los 2 pares restantes');
      expect(todos.getAttribute('aria-expanded')).toBe('false');
      pulsar(todos);
      expect(textos('.asunto').length).toBe(12);
      expect(textos('.asunto .fila').at(-1)).toBe('Martes 3 - 4 1 con choque');
      expect(todos.getAttribute('aria-expanded')).toBe('true');
      expect(limpio(todos)).toBe('Ver solo los 10 con más alumnos');
    });

    it('los otros controles: el sobrecupo no se divide y cada clase tiene su salto', async () => {
      await abrirListo();
      expect(texto('.sobrecupo summary')).toBe('Sala con sobrecupo · 2');
      expect(texto('.sobrecupo .ayuda')).toContain('faltan 21 puestos en total');
      expect(textos('.sobrecupo .linea')).toEqual([
        'CCC3003-01 · Martes 3 - 4 · faltan 1 IBC 2-C: Est. 41, capacidad 40',
        'EEE5005-01 · Martes 3 - 4 · faltan 20 Sala grande: Est. 60, capacidad 40',
      ]);
      expect(texto('.no-disponible')).toBe(
        'Profesor no disponible · 1 CCC3003-01 · Jueves 7 - 8 · EVA LUNA',
      );
      expect(texto('.protegidas')).toBe(
        'Clases en clave protegida · 1 CCC3003-01 tal · Jueves 7 - 8 · IBC 2-C',
      );
      // Los candidatos de la API (R-ASG-02): sin clases, a los que les faltan horas y, aparte, los
      // de prestación. Las horas van con coma decimal.
      http.expectOne(`${API}/agregar/candidatos`).flush({ ...CANDIDATOS, version: 2 });
      harness.detectChanges();
      expect(texto('.horas summary')).toBe('Horas que faltan · 3 paralelos');
      expect(textos('.horas .candidato p')).toEqual([
        'BBB2002-02 sin clases · faltan 4 h de cátedra · 2 h de laboratorio',
        'EEE5005-01 faltan 1,5 h de cátedra',
        'PPP9009-01 sin clases · MALLAS no trae sus horas',
      ]);
      expect(texto('.horas .prestacion summary')).toBe('De prestación, sin horario · 1');
      // Solo el que tiene clases lleva a ellas; todos se pueden asignar.
      expect(textos('.horas .candidato .enlace')).toEqual(['EEE5005-01']);
      expect(textos('.horas .candidato .boton')).toEqual([
        'Asignar a BBB2002-02',
        'Asignar a EEE5005-01',
        'Asignar a PPP9009-01',
      ]);
      expect(texto('app-panel-diagnostico .nota')).toContain('no revisa 2 salas sin capacidad');

      pulsar(pagina.querySelector('.no-disponible button')!);
      expect(analisis()).toMatchObject({ paralelo: 'CCC3003-01', bloque: 24 });
      pulsar(boton('Cerrar'));
      pulsar(pagina.querySelectorAll('.sobrecupo .linea')[1]);
      expect(analisis()).toMatchObject({ paralelo: 'EEE5005-01', bloque: 8, fila: 37 });
    });

    it('distingue «no hay casos» de «no hay datos para saberlo»', async () => {
      await abrir();
      responderDiagnosticos({
        version: 1,
        profesores: [],
        horas: [],
        distribucion: {
          sugerencias: [],
          sobrecupo: { clases: 0, alumnos: 0 },
          sobrecupoPorClase: [],
        },
        hayDatos: {
          ...VACIOS.hayDatos,
          disponibilidad: false,
          horasMallas: false,
          capacidades: false,
        },
      });
      http
        .expectOne(`${API}/agregar/candidatos`)
        .flush({ ...CANDIDATOS, sinHorario: [], faltanHoras: [], prestacionSinHorario: [] });
      harness.detectChanges();
      expect(textos('.sin-datos')).toEqual([
        'Sala con sobrecupo · sin datos La planilla no trae la capacidad de ninguna sala.',
        'Profesor no disponible · sin datos La planilla no trae las columnas de disponibilidad de los profesores.',
        'Horas que faltan · sin datos MALLAS no trae las horas de las asignaturas.',
      ]);
      expect(texto('app-panel-diagnostico')).not.toContain('· 0');
      expect(texto('app-panel-diagnostico')).not.toContain('no revisa');
    });

    it('sin predicción lo dice, no pide los choques y los otros controles funcionan', async () => {
      await abrir();
      responderDiagnosticos({
        version: 1,
        profesores: [],
        horas: [],
        distribucion: {
          sugerencias: [],
          sobrecupo: { clases: 0, alumnos: 0 },
          sobrecupoPorClase: [],
        },
      });
      expect(texto('app-panel-diagnostico')).toContain('Sin predicción no se pueden detectar');
      http
        .expectOne(`${API}/agregar/candidatos`)
        .flush({ ...CANDIDATOS, sinHorario: [], faltanHoras: [], prestacionSinHorario: [] });
      harness.detectChanges();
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
      responderChoques({ replicas: null, bloques: [] }, 'vencida');
      expect(textos('.asunto')).toEqual([]);
      expect(texto('app-panel-diagnostico')).toContain('la predicción no está al día');
      expect(pagina.querySelector('app-panel-diagnostico .mal')).toBeNull(); // el 409 no es una falla
      expect(pagina.querySelector('app-panel-diagnostico .boton:not(.cabecera .boton)')).toBeNull();
      expect(boton('Regenerar fotografía')).toBeTruthy();
    });

    it('sin choques lo dice', async () => {
      await abrir({ version: 2, fotografia: fotografia([]) });
      responderDiagnosticos();
      responderChoques({ bloques: [] }, { pares: [] });
      expect(texto('app-panel-diagnostico')).toContain('Sin choques en esta predicción');
    });

    it('los pares entre dos cursos de servicio también salen, y se dicen como tales', async () => {
      await abrir({ version: 2, fotografia: fotografia([]) });
      responderDiagnosticos();
      responderChoques({}, { pares: [par('SSS1001-01', 'SSS2002-01', 35, { servicio: true })] });
      expect(textos('.asunto .par')).toEqual(['SSS1001-01 × SSS2002-01 cursos de servicio']);
      expect(textos('.asunto .fila')).toEqual(['Martes 3 - 4 5 con choque']);
      expect(textos('.por-bloque .linea').length).toBe(2);
    });

    it('si fallan los pares, lo dice y se reintenta solo eso', async () => {
      await abrir(CON_PREDICCION);
      responderDiagnosticos();
      deTodos().flush(CHOQUES);
      http
        .expectOne(`${API}/choques/pares`)
        .flush({ codigo: 'x', mensaje: 'Se cayó.' }, { status: 500, statusText: 'Error' });
      harness.detectChanges();
      expect(texto('app-panel-diagnostico .mal')).toBe(
        'No se pudieron calcular los choques. Se cayó.',
      );
      pulsar(boton('Reintentar'));
      http.expectOne(`${API}/choques/pares`).flush(PARES);
      harness.detectChanges();
      expect(textos('.asunto').length).toBe(1);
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

    it('con el panel plegado no pide los choques hasta abrirlo; los diagnósticos, sí', async () => {
      await abrir(CON_PREDICCION);
      deTodos(); // se cancelan al plegar
      http.expectOne(`${API}/choques/pares`);
      pulsar(boton('Panel'));
      expect(pagina.querySelector('app-panel-diagnostico')).toBeNull();
      // La semana marca la A3 repetida y el detalle, los choques de malla: se piden igual.
      responderDiagnosticos();
      expect(
        http.match((p) => p.url === `${API}/choques` && !('clases' in (p.body as object))),
      ).toEqual([]);
      pulsar(boton('Panel'));
      http.expectNone(`${API}/diagnosticos`); // ya está
      responderChoques();
      expect(textos('.asunto').length).toBe(1);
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
      // El Est. es la matrícula de la planilla: no se divide.
      expect(filas()).toEqual([
        'IBC 2-C capacidad 40 CCC3003-01 cát Est. 41',
        'IBC 2-B capacidad 40 Réplica de IBC 2-C',
        `LAB 1 Génesis · sin capacidad en la planilla ${HTML} no está en la semana`,
        'Sala grande se pide · sin capacidad en la planilla EEE5005-01 cát',
      ]);
      expect(pagina.querySelector('app-salas-bloque .nota')).toBeNull();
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
        '2-C',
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
      expect(filas()[1]).toContain('Réplica de IBC 2-C');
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
      responderDiagnosticos(); // la semana los usa: llegan aunque el panel no se vea
      expect(
        http.match((p) => p.url === `${API}/choques` && !('clases' in (p.body as object))),
      ).toEqual([]);
      const abre = boton('Diagnóstico');
      expect(abre.getAttribute('aria-expanded')).toBe('false');
      expect(pagina.querySelector('.tablero.con-detalle')).toBeNull();

      pulsar(abre);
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
