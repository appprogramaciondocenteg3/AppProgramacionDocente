import { registerLocaleData } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  TestRequest,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { routes } from '../../../app.routes';
import {
  CandidatosAgregar,
  Entrada,
  Escenario,
  EstimacionAgregar,
  SalaLibre,
  SimulacionAgregar,
} from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { conCuenta } from '../../../shared/pruebas/cuenta';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios/abc123';

// Datos inventados. Con 7 réplicas: lo que la API ya divide no se divide otra vez.
const R = 7;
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
const sala = (columna: number, nombre: string, capacidad: number | null) => ({
  columna,
  nombre,
  nombreVisible: nombre,
  capacidad,
  pool: false,
  genesis: false,
  replicaDe: null,
});
const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 2,
  catalogo: {
    entradas: [entrada('AAA1001-02', { bloque: 10, fila: 12, est: 20 })],
    excluidas: [],
    cursoParalelos: { AAA1001: ['AAA1001-02'], BBB2002: ['BBB2002-02'] },
  },
  asignaturas: [
    { asignatura: 'AAA1001', nombre: 'Álgebra', semestre: '1', carreras: ['ICI'], tipo: 'NORMAL' },
    { asignatura: 'BBB2002', nombre: 'Base', semestre: '2', carreras: ['ICI'], tipo: 'NORMAL' },
  ],
  profesores: [],
  bloquesProtegidos: [2],
  salas: [sala(4, 'IBC 2-C', 40), sala(14, 'LAB 1', 10)],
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
    replicas: R,
    busquedaLocal: true,
  },
  edicion: { pendientes: [], porDeshacer: 0 },
};

const candidato = (paralelo: string, faltan: Record<string, number>) => ({
  paralelo,
  texto: paralelo.replace('-0', '-'),
  asignatura: paralelo.slice(0, 7),
  faltan,
  totalFaltante: 4,
  mallas: 'presente',
});
const CANDIDATOS: CandidatosAgregar = {
  version: 2,
  sinHorario: [candidato('BBB2002-02', { LABORATORIO: 2 })],
  faltanHoras: [candidato('AAA1001-02', { CATEDRA: 2, AYUDANTIA: 2 })],
  prestacionSinHorario: [],
};
const libre = (columna: number, capacidad: number | null, cabe = true): SalaLibre => ({
  columna,
  nombre: columna === 4 ? 'IBC 2-C' : 'LAB 1',
  capacidad,
  genesis: false,
  misma: false,
  cabe,
});
const SALAS = [libre(4, 40), libre(14, 10, false)];
const SIN_PROFESOR = { profesores: [], conflictos: [] };
const NO_DISPONIBLE = {
  codigo: 'no_disponible',
  tipo: 'blando',
  texto: 'ANA PEREZ no está disponible en ese bloque',
  profesor: 'ANA PEREZ',
};
const OCUPADO = {
  codigo: 'ocupado',
  tipo: 'duro',
  texto: 'ANA PEREZ ya hace clases en ese bloque (BBB2002-01)',
  profesor: 'ANA PEREZ',
  paralelos: ['BBB2002-01'],
};
/**
 * Ya dividida por R: 0,55 se muestra «+0,6», no 0,1. Trae las salas de cada bloque y el profesor de
 * cada tipo (13h): ANA PEREZ ya hace clases en Lu 1 - 2 y no puede en Lu 5 - 6.
 */
const ESTIMACION: EstimacionAgregar = {
  version: 2,
  replicas: R,
  paralelo: 'AAA1001-02',
  existente: true,
  bloques: [
    { bloque: 0, alumnos: 0.55 },
    { bloque: 1, alumnos: 0 },
    { bloque: 2, alumnos: 3 },
  ],
  salasLibres: [0, 1, 2].map((bloque) => ({ bloque, salas: SALAS })),
  profesorDeLaClase: {
    CATEDRA: {
      profesores: ['ANA PEREZ'],
      conflictos: [
        { bloque: 0, conflictos: [OCUPADO] },
        { bloque: 2, conflictos: [NO_DISPONIBLE] },
      ],
    },
    AYUDANTIA: SIN_PROFESOR,
    TALLER: SIN_PROFESOR,
    LABORATORIO: SIN_PROFESOR,
  },
};
/** Un paralelo sin clases: no se estima; las salas, de todos los bloques de la grilla. */
const SIN_CLASES: EstimacionAgregar = {
  ...ESTIMACION,
  paralelo: 'BBB2002-02',
  existente: false,
  bloques: null,
  salasLibres: Array.from({ length: 35 }, (_, bloque) => ({ bloque, salas: [libre(4, 40)] })),
  profesorDeLaClase: {
    CATEDRA: SIN_PROFESOR,
    AYUDANTIA: SIN_PROFESOR,
    TALLER: SIN_PROFESOR,
    LABORATORIO: SIN_PROFESOR,
  },
};
const cifras = (alumnosConChoque: number, choques: number) => ({
  alumnosConChoque,
  choques,
  ventanasPorAlumno: 2,
  desbalance: 1,
});
const simulacion = (actividad: string, despues = 9): SimulacionAgregar => ({
  version: 2,
  paralelo: 'AAA1001-02',
  actividad,
  existente: true,
  antes: cifras(10, 12),
  despues: cifras(despues, 11),
  delta: despues - 10,
  deltaChoques: -1.5,
  deltaVentanas: 0,
  deltaDesbalance: 0,
  salaDestino: 4,
});

describe('Agregar una clase', () => {
  let http: HttpTestingController;
  let harness: RouterTestingHarness;
  let pagina: HTMLElement;

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    vi.stubGlobal('matchMedia', () => ({
      matches: true, // ancha: el diagnóstico está a la vista
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    }));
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
    // Lo que pide el resto de la página tiene su prueba en otros archivos.
    http.match((r) =>
      /\/(vigencia|choques|pares|diagnosticos|analisis|ediciones|profesores)$/.test(r.url),
    );
    http.verify();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  const limpio = (e: Element | null | undefined) => e?.textContent!.replace(/\s+/g, ' ').trim();
  const texto = (selector: string) => limpio(pagina.querySelector(selector));
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === nombre)!;
  const pulsar = (elemento: Element) => {
    (elemento as HTMLElement).click();
    harness.detectChanges();
  };
  const celda = (bloque: number) => pagina.querySelector(`[data-destino="${bloque}"]`);
  const flush = (pedido: TestRequest, cuerpo: object) => {
    pedido.flush(cuerpo);
    harness.detectChanges();
  };
  const estimacion = (paralelo: string) =>
    http.expectOne(
      (r) => r.url === `${API}/agregar/estimacion` && r.params.get('paralelo') === paralelo,
    );
  const simular = () => http.expectOne(`${API}/agregar/simular`);

  async function abrir(cambios: Partial<Escenario> = {}) {
    harness = await RouterTestingHarness.create('/horario?escenario=abc123');
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina);
    http.expectOne(API).flush({ ...ESCENARIO, ...cambios });
    harness.detectChanges();
    flush(http.expectOne(`${API}/agregar/candidatos`), CANDIDATOS);
  }

  /** Entra con AAA1001-02 y responde la estimación, que trae las salas de cada bloque. */
  async function entrar() {
    await abrir();
    pulsar(boton('Asignar a AAA1001-02'));
    const pedido = estimacion('AAA1001-02');
    // Con la matrícula, para que la API diga si cabe; las salas no se piden aparte (13h).
    expect(pedido.request.params.get('estudiantes')).toBe('20');
    flush(pedido, ESTIMACION);
    http.expectNone(`${API}/salas-libres`);
  }

  it('«Horas que faltan» entra al modo Asignar con una sola estimación, ya dividida', async () => {
    await entrar();
    expect(texto('app-barra-agregar .texto')).toContain('Modo asignar: AAA1001-02, cátedra.');
    expect(texto('app-panel-agregar h2')).toBe('Asignar AAA1001-02');
    expect(texto('app-panel-agregar')).toContain(
      'Falta según MALLAS: 2 h de cátedra · 2 h de ayudantía.',
    );
    expect(limpio(celda(0))).toContain('≈ +0,6');
    expect(limpio(celda(0))).toContain('2 salas libres');
    expect(limpio(celda(1))).toContain('≈ 0');
    // Donde ya tiene clase, bloqueado.
    expect(texto('app-semana')).toContain('AAA1001-02 ya tiene clase aquí');
    // Los sugeridos: primero sin avisos, luego de menor a mayor estimación.
    expect(
      [...pagina.querySelectorAll('app-panel-agregar .sugerido b')].map((b) => limpio(b)),
    ).toEqual(['Lunes 3 - 4', 'Lunes 1 - 2', 'Lunes 5 - 6']);
    // Mientras tanto, no se puede deshacer ni abrir otra cosa.
    expect(boton('Deshacer').getAttribute('aria-disabled')).toBe('true');
  });

  it('el bloque sin salas que cuenta la línea del profesor lleva también su aviso (revisión, R1)', async () => {
    await abrir();
    pulsar(boton('Asignar a AAA1001-02'));
    flush(estimacion('AAA1001-02'), {
      ...ESTIMACION,
      salasLibres: [
        { bloque: 0, salas: [] },
        { bloque: 1, salas: SALAS },
        { bloque: 2, salas: SALAS },
      ],
    });
    expect(texto('app-panel-agregar .profesor')).toContain('1 donde ya hace clases');
    // Lu 1 - 2: la primera celda de la semana.
    const lunes12 = limpio(pagina.querySelector('app-semana tbody tr td'));
    expect(lunes12).toContain('Bloqueado No hay salas libres');
    expect(lunes12).toContain('⚠ Profesor ya hace clases');
    expect(celda(0)).toBeNull(); // sigue sin poder elegirse
  });

  it('dice quién dictaría la clase y avisa dónde no puede o ya hace clases, sin bloquear', async () => {
    await entrar();
    expect(texto('app-panel-agregar .profesor')).toBe(
      'Profesor de la cátedra: ANA PEREZ · en la semana: 1 bloque donde no puede (rayados), 1 donde ya hace clases',
    );
    expect(limpio(celda(0))).toContain('⚠ Profesor ya hace clases');
    expect(limpio(celda(2))).toContain('⚠ Profesor no disponible');
    expect(limpio(celda(1))).not.toContain('⚠');
    // Rayado donde no puede, como la app antigua; donde ya hace clases, no.
    expect(celda(2)!.closest('td')!.classList).toContain('no-puede');
    expect(celda(0)!.closest('td')!.classList).not.toContain('no-puede');
    // El aviso sale también en el sugerido.
    const sugeridos = [...pagina.querySelectorAll('app-panel-agregar .sugerido')].map(limpio);
    expect(sugeridos[1]).toContain('ANA PEREZ ya hace clases en ese bloque (BBB2002-01)');

    // Se puede elegir: el aviso va en el panel.
    pulsar(celda(0)!);
    flush(simular(), simulacion('CATEDRA'));
    expect(texto('app-panel-agregar')).toContain(
      'ANA PEREZ ya hace clases en ese bloque (BBB2002-01). Se puede agregar igual',
    );
    expect(boton('Agregar la clase').getAttribute('aria-disabled')).toBeNull();
    // La diferencia de choques viene de la API.
    const choques = pagina.querySelectorAll('app-panel-agregar tbody tr')[1];
    expect([...choques.children].map(limpio)).toEqual(['Choques', '12', '11', '-1,5']);

    // Otro tipo, sin pedir de nuevo la estimación: la ayudantía no revisa al profesor.
    pulsar(boton('Elegir otro bloque'));
    const tipo = pagina.querySelector<HTMLSelectElement>('app-panel-agregar select')!;
    tipo.value = 'AYUDANTIA';
    tipo.dispatchEvent(new Event('change'));
    harness.detectChanges();
    http.expectNone(`${API}/agregar/estimacion`);
    expect(texto('app-panel-agregar .profesor')).toBe(
      'Ayudantía: no se revisa la disponibilidad del profesor.',
    );
    expect(texto('app-semana')).not.toContain('⚠ Profesor');
    expect(pagina.querySelector('td.no-puede')).toBeNull();
  });

  it('elegir verifica; otro tipo corta la verificación anterior, que no pisa a la nueva', async () => {
    await entrar();
    pulsar(celda(2)!);
    const primera = simular();
    expect(primera.request.body).toEqual({
      paralelo: 'AAA1001-02',
      actividad: 'CATEDRA',
      destino: 2,
    });
    expect(texto('app-panel-agregar')).toContain('Verificando con la simulación completa');
    expect(texto('app-panel-agregar')).toContain('Este bloque tiene clave protegida.');

    const tipo = pagina.querySelector<HTMLSelectElement>('app-panel-agregar select')!;
    tipo.value = 'AYUDANTIA';
    tipo.dispatchEvent(new Event('change'));
    harness.detectChanges();
    expect(primera.cancelled).toBe(true);
    const segunda = simular();
    expect(segunda.request.body).toMatchObject({ actividad: 'AYUDANTIA', destino: 2 });
    flush(segunda, simulacion('AYUDANTIA'));

    expect(texto('app-panel-agregar')).toContain('✓ Verificado con la simulación completa');
    expect(limpio(celda(2))).toContain('9 (-1) ✓ verificado');
    const fila = pagina.querySelector('app-panel-agregar tbody tr')!;
    expect([...fila.children].map(limpio)).toEqual(['Alumnos con choque', '10', '9', '-1']);
    // Con la matrícula conocida se propone la primera sala que cabe.
    const salas = pagina.querySelectorAll<HTMLSelectElement>('app-panel-agregar select')[1];
    expect(salas.value).toBe('4');
    expect(texto('app-panel-agregar')).toContain('Cabe: Est. 20, capacidad 40.');
  });

  it('agrega con la versión, espera, sale del modo y deja un paso de deshacer', async () => {
    await entrar();
    pulsar(celda(1)!);
    flush(simular(), simulacion('CATEDRA'));
    pulsar(boton('Agregar la clase'));
    const cambio = http.expectOne(`${API}/cambios`);
    expect(cambio.request.body).toEqual({
      version: 2,
      cambio: {
        tipo: 'agregar',
        paralelo: 'AAA1001-02',
        actividad: 'CATEDRA',
        destino: 1,
        salaDestino: 4,
      },
    });
    harness.detectChanges();
    expect(texto('app-panel-agregar')).toContain('Agregando la clase y repartiendo');
    expect(boton('Agregando…')).toBeTruthy();
    // El tipo no se cambia mientras se agrega: `disabled` basta, sin `aria-disabled` repetido.
    const tipo = pagina.querySelector<HTMLSelectElement>('app-panel-agregar select')!;
    expect(tipo.disabled).toBe(true);
    expect(tipo.hasAttribute('aria-disabled')).toBe(false);
    flush(cambio, {
      ...ESCENARIO,
      version: 3,
      catalogo: {
        ...ESCENARIO.catalogo,
        entradas: [...ESCENARIO.catalogo.entradas, entrada('AAA1001-02', { bloque: 1 })],
      },
      edicion: {
        pendientes: [{ texto: 'AAA1001-02: cátedra nueva en Lu 3 - 4 (IBC 2-C)' }],
        porDeshacer: 1,
      },
    });
    expect(pagina.querySelector('app-panel-agregar')).toBeNull();
    expect(texto('.hecho')).toBe(
      'Cambio aplicado. AAA1001-02: cátedra nueva en Lu 3 - 4 (IBC 2-C). Alumnos con choque: 10 → 9 (-1).',
    );
    expect(boton('Deshacer (1)').getAttribute('aria-disabled')).toBeNull();
    // La lista se pide de nuevo con la versión nueva.
    flush(http.expectOne(`${API}/agregar/candidatos`), { ...CANDIDATOS, version: 3 });
  });

  it('un paralelo sin clases no se estima, y lo dice; sus dos pendientes son un paso', async () => {
    await abrir();
    pulsar(boton('Asignar a BBB2002-02'));
    expect(texto('app-panel-agregar')).toContain('Tipo de clase');
    const pedido = estimacion('BBB2002-02');
    // Sin clases no tiene matrícula: va sin `estudiantes`.
    expect(pedido.request.params.has('estudiantes')).toBe(false);
    flush(pedido, SIN_CLASES);
    http.expectNone(`${API}/salas-libres`);
    expect(texto('app-barra-agregar .texto')).toContain('La app no estima los bloques');
    expect(texto('app-panel-agregar')).toContain('Laboratorio (faltan 2 h)');
    expect(texto('app-panel-agregar')).toContain('Todavía no tiene clases');
    expect(limpio(celda(5))).toContain('Sin estimar');
    expect(texto('app-semana')).not.toContain('≈');
    expect(pagina.querySelector('app-panel-agregar .sugerido')).toBeNull();

    expect(texto('app-panel-agregar .profesor')).toBe(
      'Sin profesor en CursosYProfes: no se revisa su disponibilidad.',
    );

    pulsar(celda(5)!);
    const simulado = simular();
    expect(simulado.request.body).toEqual({
      paralelo: 'BBB2002-02',
      actividad: 'LABORATORIO',
      destino: 5,
    });
    flush(simulado, { ...simulacion('LABORATORIO', 10), paralelo: 'BBB2002-02' });
    expect(texto('app-panel-agregar')).toContain('Falta elegir la sala de destino');
    const salasSelect = pagina.querySelectorAll<HTMLSelectElement>('app-panel-agregar select')[1];
    salasSelect.value = '4';
    salasSelect.dispatchEvent(new Event('change'));
    harness.detectChanges();
    expect(texto('app-panel-agregar')).toContain('La planilla no trae la matrícula (Est.)');
    pulsar(boton('Agregar la clase'));
    flush(http.expectOne(`${API}/cambios`), {
      ...ESCENARIO,
      version: 3,
      edicion: {
        pendientes: [
          { texto: 'BBB2002-02: laboratorio nuevo en Lu 11 - 12 (IBC 2-C)' },
          { texto: 'Fotografía regenerada para repartir alumnos a BBB2002-02' },
        ],
        porDeshacer: 1,
      },
    });
    expect(texto('.hecho')).toContain(
      'BBB2002-02: laboratorio nuevo en Lu 11 - 12 (IBC 2-C). Fotografía regenerada para repartir alumnos a BBB2002-02.',
    );
    expect(boton('Deshacer (1)')).toBeTruthy();
    flush(http.expectOne(`${API}/agregar/candidatos`), { ...CANDIDATOS, version: 3 });
  });

  it('salir corta la verificación y la estimación, y el foco vuelve a «Asignar»', async () => {
    await abrir();
    pulsar(boton('Asignar a BBB2002-02'));
    flush(estimacion('BBB2002-02'), SIN_CLASES);
    pulsar(celda(5)!);
    const enCurso = simular();
    const cancelar = boton('Cancelar');
    cancelar.focus();
    pulsar(cancelar);
    await harness.fixture.whenStable();
    expect(enCurso.cancelled).toBe(true);
    expect(pagina.querySelector('app-panel-agregar')).toBeNull();
    const asignar = boton('Asignar a BBB2002-02');
    expect(document.activeElement).toBe(asignar);
    expect(asignar.closest('details')!.open).toBe(true);

    // Con Esc, una estimación que llega tarde tampoco se muestra.
    pulsar(boton('Asignar a AAA1001-02'));
    const tarde = estimacion('AAA1001-02');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    harness.detectChanges();
    await harness.fixture.whenStable();
    expect(tarde.cancelled).toBe(true);
    expect(pagina.querySelector('[data-destino]')).toBeNull();
    expect(document.activeElement).toBe(boton('Asignar a AAA1001-02'));
  });

  it('bajo 1280 px, salir vuelve a abrir la hoja del diagnóstico, con el foco en «Asignar»', async () => {
    vi.stubGlobal('matchMedia', () => ({
      matches: false, // angosta: el diagnóstico es una hoja que se abre con un botón
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    }));
    harness = await RouterTestingHarness.create('/horario?escenario=abc123');
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina);
    flush(http.expectOne(API), ESCENARIO);
    pulsar(boton('Diagnóstico'));
    flush(http.expectOne(`${API}/agregar/candidatos`), CANDIDATOS);
    pulsar(boton('Asignar a AAA1001-02'));
    // Al entrar, la hoja se cierra: el panel es el de agregar.
    expect(pagina.querySelector('app-panel-diagnostico')).toBeNull();
    flush(estimacion('AAA1001-02'), ESTIMACION);

    const cancelar = boton('Cancelar');
    cancelar.focus();
    pulsar(cancelar);
    await harness.fixture.whenStable();
    expect(pagina.querySelector('app-panel-agregar')).toBeNull();
    expect(pagina.querySelector('app-panel-diagnostico')).not.toBeNull();
    expect(document.activeElement).toBe(boton('Asignar a AAA1001-02'));

    // Con Esc, igual.
    pulsar(boton('Asignar a AAA1001-02'));
    estimacion('AAA1001-02');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    harness.detectChanges();
    await harness.fixture.whenStable();
    expect(pagina.querySelector('app-panel-diagnostico')).not.toBeNull();
    expect(document.activeElement).toBe(boton('Asignar a AAA1001-02'));
  });

  it('«Verificar todos» y «Detener» son el mismo botón: el foco no se pierde', async () => {
    await entrar();
    const verificar = boton('Verificar todos');
    verificar.focus();
    pulsar(verificar);
    expect(texto('app-barra-agregar .texto')).toContain('Verificando destinos: 0 de 3');
    expect(document.activeElement).toBe(boton('Detener'));
    const enCurso = simular();
    pulsar(boton('Detener'));
    expect(document.activeElement).toBe(boton('Verificar todos'));
    // El que está en curso termina; no se piden más.
    flush(enCurso, simulacion('CATEDRA'));
    http.expectNone(`${API}/agregar/simular`);
    expect(document.activeElement).toBe(boton('Verificar todos'));
  });

  it('un 422 al agregar muestra el mensaje de la API y sigue en el modo', async () => {
    await entrar();
    pulsar(celda(1)!);
    flush(simular(), simulacion('CATEDRA'));
    pulsar(boton('Agregar la clase'));
    http
      .expectOne(`${API}/cambios`)
      .flush(
        { codigo: 'sala_no_disponible', mensaje: 'La sala ya está ocupada.' },
        { status: 422, statusText: 'Unprocessable' },
      );
    harness.detectChanges();
    expect(texto('app-panel-agregar')).toContain('No se agregó la clase. La sala ya está ocupada.');
    expect(pagina.querySelector('app-panel-agregar')).not.toBeNull();
    pulsar(boton('Cancelar'));
    expect(pagina.querySelector('app-panel-agregar')).toBeNull();
    expect(pagina.querySelector('app-panel-diagnostico')).not.toBeNull();
  });

  it('sin la predicción, «Asignar» dice por qué y no pide nada', async () => {
    await abrir({ fotografia: null });
    expect(texto('app-panel-diagnostico')).toContain(
      'Para agregar una clase hace falta la predicción.',
    );
    const asignar = boton('Asignar a AAA1001-02');
    expect(asignar.getAttribute('aria-disabled')).toBe('true');
    pulsar(asignar);
    expect(pagina.querySelector('app-panel-agregar')).toBeNull();
    http.expectNone(`${API}/agregar/estimacion`);
  });

  it('una estimación de otra versión no se muestra y ofrece cargar de nuevo', async () => {
    await abrir();
    pulsar(boton('Asignar a AAA1001-02'));
    flush(estimacion('AAA1001-02'), { ...ESTIMACION, version: 5 });
    expect(pagina.querySelector('[data-destino]')).toBeNull();
    expect(boton('Cargar de nuevo')).toBeTruthy();
  });
});
