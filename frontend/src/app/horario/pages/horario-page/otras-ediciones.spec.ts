import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  TestRequest,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { routes } from '../../../app.routes';
import {
  Entrada,
  Escenario,
  OpcionesEdicion,
  SalaMismoBloque,
} from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { conCuenta } from '../../../shared/pruebas/cuenta';

const API = 'https://api.ejemplo.test/escenarios/abc123';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados (specs/interfaz-otras-ediciones).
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
const CLASE = entrada('CCC3003-01', { bloque: 8, fila: 10, profesores: ['EVA LUNA'] });
const OTRA = entrada('DDD4004-01', { bloque: 12, fila: 14 });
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
    entradas: [CLASE, entrada('CCC3003-01', { bloque: 11, fila: 13, columna: 13 }), OTRA],
    excluidas: [],
    cursoParalelos: { CCC3003: ['CCC3003-01'], DDD4004: ['DDD4004-01'] },
  },
  asignaturas: ['CCC3003', 'DDD4004'].map((asignatura) => ({
    asignatura,
    nombre: `Nombre de ${asignatura}`,
    semestre: '3',
    carreras: ['ICI'],
    tipo: 'NORMAL',
  })),
  profesores: [{ sigla: 'E', nombre: 'EVA LUNA', tipo: '', noPuede: [] }],
  bloquesProtegidos: [],
  salas: [sala(4, 'IBC 2-C', 40), sala(9, HTML, 25), sala(14, 'LAB 1', null)],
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
const libre = (columna: number, nombre: string, datos: Partial<SalaMismoBloque> = {}) => ({
  columna,
  nombre,
  capacidad: null,
  genesis: false,
  misma: false,
  cabe: true,
  ...datos,
});
const OPCIONES: OpcionesEdicion = {
  version: 2,
  salasMismoBloque: [
    libre(9, 'nombre de la grilla', { capacidad: 25, cabe: false }),
    libre(14, 'LAB 1', { genesis: true }),
  ],
  puedeInvertir: false,
};
/** El escenario tras un cambio: la clase con `datos`, y los pendientes con esos textos. */
const editado = (version: number, datos: Partial<Entrada> | null, textos: string[]): Escenario => ({
  ...ESCENARIO,
  version,
  catalogo: {
    ...ESCENARIO.catalogo,
    entradas: [...(datos ? [{ ...CLASE, ...datos }] : []), ...ESCENARIO.catalogo.entradas.slice(1)],
  },
  edicion: { pendientes: textos.map((texto) => ({ texto })), porDeshacer: 1 },
});

describe('Otras ediciones de una clase', () => {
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
      /\/(vigencia|analisis|choques|diagnosticos|candidatos|profesores)$/.test(r.url),
    );
    http.verify();
    vi.useRealTimers();
  });

  const limpio = (e: Element | null | undefined) => e?.textContent!.replace(/\s+/g, ' ').trim();
  const texto = (selector: string) => limpio(pagina.querySelector(selector));
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find(
      (b) => limpio(b) === nombre || b.getAttribute('aria-label') === nombre,
    )!;
  const pulsar = (elemento: Element) => {
    (elemento as HTMLElement).click();
    harness.detectChanges();
  };
  const bloqueado = (b: Element) => b.getAttribute('aria-disabled') === 'true';
  const responder = (pedido: TestRequest, cuerpo: object) => {
    pedido.flush(cuerpo);
    harness.detectChanges();
  };
  const fallar = (pedido: TestRequest, status: number, codigo: string, mensaje: string) => {
    pedido.flush({ codigo, mensaje }, { status, statusText: 'x' });
    harness.detectChanges();
  };
  const pedido = (ruta: string) => http.expectOne(`${API}/${ruta}`);
  const opciones = () => http.expectOne((r) => r.url === `${API}/ediciones`);
  const estado = () => texto('app-editar-clase [role=status]');
  const cambio = () => pedido('cambios');

  async function abrir(cambios: Partial<Escenario> = {}, datos: Partial<OpcionesEdicion> = {}) {
    harness = await RouterTestingHarness.create('/horario?escenario=abc123&clase=CCC3003-01');
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina);
    responder(http.expectOne(API), { ...ESCENARIO, ...cambios });
    if (!('fotografia' in cambios) || cambios.fotografia) {
      responder(opciones(), { ...OPCIONES, ...datos });
    }
  }

  it('pide lo que se puede editar de esa celda, una vez por versión', async () => {
    harness = await RouterTestingHarness.create('/horario?escenario=abc123&clase=CCC3003-01');
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    responder(http.expectOne(API), ESCENARIO);
    const p = opciones();
    expect(p.request.method).toBe('GET');
    expect(p.request.params.keys().map((k) => [k, p.request.params.get(k)])).toEqual([
      ['paralelo', 'CCC3003-01'],
      ['bloque', '8'],
      ['columna', '3'],
    ]);
    responder(p, OPCIONES);
    expect(texto('app-editar-clase h3')).toBe('Otras ediciones');
    http.expectNone((r) => r.url === `${API}/ediciones`);
  });

  it('cambia de sala en el mismo bloque y la clase sigue elegida en su sala nueva', async () => {
    await abrir();
    const abrirSalas = boton('Cambiar de sala');
    expect(abrirSalas.getAttribute('aria-expanded')).toBe('false');
    pulsar(abrirSalas);
    expect(abrirSalas.getAttribute('aria-expanded')).toBe('true');
    // El nombre es el de la semana; uno que trae HTML se ve como texto.
    expect([...pagina.querySelectorAll('.salas button')].map(limpio)).toEqual([
      `${HTML} capacidad 25 no cabe (Est. 30)`,
      'LAB 1 Génesis',
    ]);
    expect(pagina.querySelector('.salas img')).toBeNull();
    expect(texto('#salas-mismo-bloque')).toContain('No cambian los choques');

    pulsar(boton('Cambiar a LAB 1, Génesis'));
    const p = cambio();
    expect(p.request.body).toEqual({
      version: 2,
      cambio: { tipo: 'sala', paralelo: 'CCC3003-01', bloque: 8, columna: 3, salaDestino: 14 },
    });
    expect(estado()).toContain('Aplicando el cambio');
    expect(bloqueado(boton('Pedir la sala A3'))).toBe(true);
    const texto1 = 'CCC3003-01: Ma 3 - 4, sala IBC 2-C → LAB 1';
    responder(p, editado(3, { columna: 13, sala: 'LAB 1', salaVisible: 'LAB 1' }, [texto1]));

    expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
    expect(texto('app-detalle-clase dl')).toContain('Sala LAB 1');
    expect(estado()).toBe(`Aplicado: ${texto1}`);
    expect(texto('.cifras')).toContain('Deshacer (1)');
    expect(pagina.querySelector('#salas-mismo-bloque')!.hasAttribute('hidden')).toBe(true);
    // Lo que se puede editar es de la celda nueva.
    expect(opciones().request.params.get('columna')).toBe('13');

    // Al deshacer vuelve a su sala, y el detalle la sigue: es su única clase en ese bloque.
    pulsar(boton('Deshacer (1)'));
    responder(pedido('deshacer'), ESCENARIO);
    expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
    expect(texto('app-detalle-clase dl')).toContain('Sala IBC 2-C');
    expect(texto('.hecho')).toBe('Se deshizo el último cambio.');
    expect(estado()).toBe('');
    opciones();
  });

  it('cambia el tipo, pide o quita la A3 e invierte, cada uno con su cambio', async () => {
    await abrir({}, { puedeInvertir: true });
    expect(texto('app-editar-clase .tipo')).toContain('Cátedra · cambiar a');
    expect(boton('cátedra')).toBeUndefined();

    pulsar(boton('Cambiar el tipo a taller'));
    let p = cambio();
    expect(p.request.body.cambio).toEqual({
      tipo: 'actividad',
      paralelo: 'CCC3003-01',
      bloque: 8,
      columna: 3,
      actividad: 'TALLER',
    });
    responder(p, editado(3, { actividad: 'TALLER' }, ['CCC3003-01 en Ma 3 - 4: cátedra → taller']));
    expect(estado()).toBe('Aplicado: CCC3003-01 en Ma 3 - 4: cátedra → taller');
    expect(boton('Cambiar el tipo a cátedra')).toBeDefined();
    responder(opciones(), { ...OPCIONES, version: 3, puedeInvertir: true });

    pulsar(boton('Pedir la sala A3'));
    p = cambio();
    expect(p.request.body).toEqual({
      version: 3,
      cambio: { tipo: 'a3', paralelo: 'CCC3003-01', bloque: 8, columna: 3 },
    });
    responder(p, editado(4, { actividad: 'TALLER', pideA3: true }, ['taller', 'pide la A3']));
    expect(estado()).toBe('Aplicado: pide la A3');
    expect(boton('Quitar la A3')).toBeDefined();
    responder(opciones(), { ...OPCIONES, version: 4, puedeInvertir: true });

    pulsar(boton('Invertir cátedra ↔ taller'));
    p = cambio();
    expect(p.request.body).toEqual({
      version: 4,
      cambio: { tipo: 'profesores', paralelo: 'CCC3003-01' },
    });
    // En `profesores`, el `texto` es lo que se escribe en la planilla; lo que se hizo, `descripcion`.
    const invertido = editado(5, { actividad: 'TALLER', pideA3: true }, ['taller', 'pide la A3']);
    invertido.edicion.pendientes.push({
      texto: 'BRUNO DIAZ, EVA LUNA',
      descripcion: 'CCC3003-01: profesores «EVA LUNA, BRUNO DIAZ» → «BRUNO DIAZ, EVA LUNA»',
    });
    responder(p, invertido);
    expect(estado()).toBe(
      'Aplicado: CCC3003-01: profesores «EVA LUNA, BRUNO DIAZ» → «BRUNO DIAZ, EVA LUNA»',
    );
    opciones();
  });

  it('invertir cátedra ↔ taller solo se ofrece si la API dice que se puede', async () => {
    await abrir();
    expect(boton('Invertir cátedra ↔ taller')).toBeUndefined();
  });

  it('avisa si otra clase del bloque ya pide la A3, sin bloquear', async () => {
    const conA3 = entrada('EEE5005-01', { bloque: 8, fila: 10, columna: 13, pideA3: true });
    await abrir({
      catalogo: { ...ESCENARIO.catalogo, entradas: [...ESCENARIO.catalogo.entradas, conA3] },
    });
    expect(texto('app-editar-clase .nota')).toContain('La A3 ya la pide en este bloque EEE5005-01');
    expect(bloqueado(boton('Pedir la sala A3'))).toBe(false);
  });

  it('eliminar se confirma, espera el reparto y cierra el detalle', async () => {
    await abrir();
    pulsar(boton('Eliminar esta clase'));
    await harness.fixture.whenStable();
    expect(texto('.pregunta')).toBe(
      '¿Eliminar la cátedra de CCC3003-01 en Martes 3 - 4? Sus alumnos se reparten de nuevo; se puede deshacer.',
    );
    expect(document.activeElement).toBe(boton('No'));
    pulsar(boton('No'));
    await harness.fixture.whenStable();
    http.expectNone(`${API}/cambios`);
    expect(document.activeElement).toBe(boton('Eliminar esta clase'));

    pulsar(boton('Eliminar esta clase'));
    pulsar(boton('Sí, eliminar'));
    const p = cambio();
    expect(p.request.body.cambio).toEqual({
      tipo: 'eliminar',
      paralelo: 'CCC3003-01',
      bloque: 8,
      columna: 3,
    });
    expect(estado()).toContain('Eliminando la clase y repartiendo de nuevo a los alumnos');
    expect(texto('app-detalle-clase')).toContain('Espera a que termine lo que está en curso.');
    // Mientras se reparte, elegir otra clase no cambia el detalle (revisión de la 16e).
    pulsar(pagina.querySelector('button[data-celda="14-3"]')!);
    expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
    responder(
      p,
      editado(3, null, [
        'Se elimina cátedra de CCC3003-01 en Ma 3 - 4',
        'Fotografía regenerada: CCC3003-01 ya no tiene clases',
      ]),
    );
    expect(pagina.querySelector('app-detalle-clase')).toBeNull();
    expect(texto('.hecho')).toBe(
      'Cambio aplicado. Se elimina cátedra de CCC3003-01 en Ma 3 - 4. Fotografía regenerada: CCC3003-01 ya no tiene clases',
    );

    pulsar(boton('Deshacer (1)'));
    expect(pedido('deshacer').request.body).toEqual({ version: 3 });
  });

  it('si la API no deja, muestra su mensaje y se puede volver a intentar', async () => {
    await abrir();
    pulsar(boton('Cambiar de sala'));
    pulsar(boton('Cambiar a LAB 1, Génesis'));
    fallar(cambio(), 422, 'sala_no_disponible', 'LAB 1 ya está ocupada en Ma 3 - 4.');
    expect(estado()).toBe('No se pudo aplicar el cambio. LAB 1 ya está ocupada en Ma 3 - 4.');
    expect(bloqueado(boton('Pedir la sala A3'))).toBe(false);
    // Al elegir otra clase, el mensaje era de la anterior.
    pulsar(pagina.querySelectorAll<HTMLElement>('app-semana .clase')[2]);
    responder(opciones(), OPCIONES);
    expect(estado()).toBe('');
  });

  it('si otra persona cambió el escenario, no se aplica y no deja seguir editando', async () => {
    await abrir();
    pulsar(boton('Cambiar el tipo a taller'));
    fallar(cambio(), 409, 'version_desactualizada', 'Cambió.');
    expect(texto('.cambio')).toContain('Otra persona cambió este escenario.');
    expect(texto('app-editar-clase')).toContain('Carga el horario de nuevo para editarla.');
    expect(bloqueado(boton('Eliminar esta clase'))).toBe(true);
    pulsar(boton('Cambiar el tipo a ayudantía'));
    http.expectNone(`${API}/cambios`);
  });

  it('si se pierde la respuesta, lo dice arriba y no deja repetir', async () => {
    await abrir();
    pulsar(boton('Pedir la sala A3'));
    cambio().error(new ProgressEvent('error'));
    harness.detectChanges();
    expect(texto('.cambio')).toContain('No se sabe si tu cambio quedó aplicado');
    expect(bloqueado(boton('Pedir la sala A3'))).toBe(true);
  });

  it('sin la predicción no pide nada ni envía, y dice por qué', async () => {
    await abrir({ fotografia: null });
    http.expectNone((r) => r.url === `${API}/ediciones`);
    expect(texto('app-editar-clase')).toContain('Para editar una clase hace falta la predicción.');
    pulsar(boton('Pedir la sala A3'));
    pulsar(boton('Eliminar esta clase'));
    expect(pagina.querySelector('.pregunta')).toBeNull();
    http.expectNone(`${API}/cambios`);
  });

  it('con la fotografía vencida no deja eliminar, pero sí las ediciones que no reparten', async () => {
    await abrir();
    responder(pedido('vigencia'), { version: 2, alDia: false, motivo: 'cambió PREDICCION' });
    expect(bloqueado(boton('Eliminar esta clase'))).toBe(true);
    expect(texto('app-editar-clase .eliminar')).toContain('Regenera la fotografía');
    expect(bloqueado(boton('Cambiar el tipo a taller'))).toBe(false);
  });

  it('si las salas libres no llegan, lo dice y se piden de nuevo', async () => {
    harness = await RouterTestingHarness.create('/horario?escenario=abc123&clase=CCC3003-01');
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    responder(http.expectOne(API), ESCENARIO);
    fallar(opciones(), 503, '', '');
    pulsar(boton('Cambiar de sala'));
    expect(texto('#salas-mismo-bloque')).toContain('No se pudieron leer las salas libres.');
    pulsar(boton('Reintentar'));
    responder(opciones(), { ...OPCIONES, salasMismoBloque: [] });
    expect(texto('#salas-mismo-bloque')).toBe('No hay otra sala libre en Martes 3 - 4.');
  });

  it('una respuesta de otra versión avisa que el horario cambió', async () => {
    harness = await RouterTestingHarness.create('/horario?escenario=abc123&clase=CCC3003-01');
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    responder(http.expectOne(API), ESCENARIO);
    responder(opciones(), { ...OPCIONES, version: 5 });
    expect(texto('.cambio')).toContain('cambiaron desde que lo abriste');
    expect(bloqueado(boton('Pedir la sala A3'))).toBe(true);
  });
});
