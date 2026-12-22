import { registerLocaleData } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { API_URL } from '../../../shared/api-url';
import { appConfig } from '../../../app.config';
import { routes } from '../../../app.routes';
import { Entrada, Escenario, Fotografia } from '../../../escenario/interfaces/escenario';
import { conCuenta } from '../../../shared/pruebas/cuenta';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados, con la forma de la respuesta a fixtures/importacion-a/planilla.xlsx.
const entrada = (datos: Partial<Entrada>): Entrada => ({
  paralelo: 'AAA1001-01',
  bloque: 0,
  actividad: 'CATEDRA',
  profesor: 'ANA PEREZ',
  sala: 'IBC 2-C',
  fila: 2,
  columna: 3,
  replica: false,
  columnaReal: null,
  est: null,
  salaVisible: 'IBC 2-C',
  pideA3: false,
  profesores: [],
  texto: '',
  ...datos,
});

const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 1,
  catalogo: {
    entradas: [
      entrada({
        paralelo: 'MAT1002-01',
        columna: 18,
        sala: 'texto de la celda',
        salaVisible: 'Sala grande',
      }),
      entrada({}),
      entrada({ columna: 8, salaVisible: 'IBC 2-B', replica: true, columnaReal: 3 }),
      entrada({
        paralelo: 'IER010-100',
        bloque: 1,
        actividad: 'TALLER',
        fila: 3,
        columna: 13,
        salaVisible: 'LAB 1',
      }),
      entrada({
        paralelo: 'FIN100-14-01',
        bloque: 34,
        actividad: 'LABORATORIO',
        fila: 36,
        columna: 13,
        salaVisible: 'LAB 1',
      }),
    ],
    excluidas: [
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
      MAT1002: ['MAT1002-01'],
      IER010: ['IER010-100'],
      'FIN100-14': ['FIN100-14-01'],
    },
  },
  salas: [
    {
      columna: 4,
      nombre: 'IBC 2-C',
      nombreVisible: 'IBC 2-C',
      capacidad: null,
      pool: false,
      genesis: false,
      replicaDe: null,
    },
    {
      columna: 9,
      nombre: 'IBC 2-B',
      nombreVisible: 'IBC 2-B',
      capacidad: null,
      pool: false,
      genesis: false,
      replicaDe: null,
    },
    {
      columna: 14,
      nombre: 'LAB 1',
      nombreVisible: 'LAB 1',
      capacidad: null,
      pool: false,
      genesis: false,
      replicaDe: null,
    },
    {
      columna: 19,
      nombre: 'Sala grande',
      nombreVisible: 'Sala grande',
      capacidad: null,
      pool: false,
      genesis: false,
      replicaDe: null,
    },
  ],
  // Un solo semestre: al abrir se ven todas las clases. Los filtros, en lista-detalle.spec.ts.
  asignaturas: ['AAA1001', 'FIN100-14', 'IER010', 'MAT1002'].map((asignatura) => ({
    asignatura,
    nombre: `Nombre de ${asignatura}`,
    semestre: '1',
    carreras: ['ICI'],
    tipo: 'NORMAL',
  })),
  profesores: [],
  bloquesProtegidos: [],
  avisos: [],
  informe: {
    cargada: true,
    errores: [],
    avisos: [
      {
        nivel: 'salto_clase',
        codigo: 'actividad_desconocida',
        hoja: 'HorariosYSalas',
        celda: 'E6',
        mensaje: 'Actividad desconocida. Se saltó esa clase.',
        texto: 'Cátedra',
      },
      {
        nivel: 'advertencia',
        codigo: 'sala_sin_capacidad',
        hoja: 'HorariosYSalas',
        celda: 'N1',
        mensaje: 'La sala no tiene capacidad.',
        texto: 'LAB 1',
      },
    ],
    hojas: [],
    hojasNoLeidas: [],
    aprobacion: null,
  },
  fotografia: null,
  edicion: { pendientes: [], porDeshacer: 0 },
};

// Con 20 réplicas: si la pantalla dividiera otra vez, ninguna cifra coincidiría.
const FOTOGRAFIA: Fotografia = {
  resumen: {
    alumnos: 1287,
    alumnosConChoque: 214.35,
    porcentajeConChoque: 16.655011655011656,
    choques: 301.2,
    ventanasPorAlumno: 4.666666666666667,
    desbalance: 0.275,
    choquesTop: [],
  },
  replicas: 20,
  busquedaLocal: true,
};

describe('Horario', () => {
  let http: HttpTestingController;
  let harness: RouterTestingHarness;
  let pagina: HTMLElement;

  beforeEach(() => {
    // Los choques se piden tras una espera que aquí no pasa: están en lista-detalle.spec.ts.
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
    // Sus pruebas están en mover.spec.ts y otras-ediciones.spec.ts.
    http.match((r) => /\/(vigencia|ediciones|diagnosticos|candidatos|profesores)$/.test(r.url));
    http.verify();
    vi.useRealTimers();
  });

  const limpio = (e: Element | null | undefined) => e?.textContent!.replace(/\s+/g, ' ').trim();
  const texto = () => limpio(pagina)!;
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => b.textContent!.includes(nombre));
  /** Las clases de una celda: `dia` 0 a 4, `bloque` 0 a 6. */
  const celda = (dia: number, bloque: number) =>
    pagina.querySelectorAll('tbody tr')[bloque].querySelectorAll('td')[dia];
  const clases = (dia: number, bloque: number) =>
    [...celda(dia, bloque).querySelectorAll('.clase')].map((c) =>
      limpio(c)!.replace(/ Nombre de .*/, ''),
    );
  const cifras = () =>
    [...pagina.querySelectorAll('app-barra-cifras dl div')].map((d) => [
      limpio(d.querySelector('dt')),
      limpio(d.querySelector('dd')),
    ]);

  async function abrir(direccion = '/horario?escenario=abc123') {
    harness = await RouterTestingHarness.create(direccion);
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
  }

  async function abrirCon(cambios: Partial<Escenario> = {}) {
    await abrir();
    http.expectOne(`${API}/abc123`).flush({ ...ESCENARIO, ...cambios });
    harness.detectChanges();
  }

  function generar() {
    boton('Generar predicción')!.click();
    harness.detectChanges();
    return http.expectOne(`${API}/abc123/prediccion`);
  }

  const prediccion = (avisos: Escenario['avisos'] = []) => ({
    escenarioId: 'abc123',
    version: 2,
    parametros: {},
    prediccion: {},
    fotografia: FOTOGRAFIA,
    edicion: ESCENARIO.edicion,
    avisos,
  });

  it('sin escenario en la dirección no pide nada y lleva a importar', async () => {
    await abrir('/horario');
    expect(texto()).toContain('primero importa la planilla');
    expect(pagina.querySelector('a.boton')!.getAttribute('href')).toBe('/importar');
    expect(pagina.querySelector('table')).toBeNull();
  });

  it('mientras carga lo dice', async () => {
    await abrir();
    expect(limpio(pagina.querySelector('[role=status]'))).toBe('Cargando el horario…');
    http.expectOne(`${API}/abc123`).flush(ESCENARIO);
    harness.detectChanges();
    expect(limpio(pagina.querySelector('[role=status]'))).toBe('Horario cargado');
  });

  it('si se abre otro escenario mientras carga, cancela la lectura anterior', async () => {
    await abrir();
    const pendiente = http.expectOne(`${API}/abc123`);
    await harness.navigateByUrl('/horario?escenario=otro');
    expect(pendiente.cancelled).toBe(true);
    http.expectOne(`${API}/otro`).flush(ESCENARIO);
  });

  it('codifica el id que venga en la dirección', async () => {
    await abrir('/horario?escenario=a%2Fb');
    http.expectOne(`${API}/a%2Fb`).flush(ESCENARIO);
  });

  describe('la semana', () => {
    beforeEach(() => abrirCon());

    it('tiene 7 bloques por 5 días, con sus horas', () => {
      expect([...pagina.querySelectorAll('thead th')].map(limpio)).toEqual([
        'Bloque',
        'Lunes',
        'Martes',
        'Miércoles',
        'Jueves',
        'Viernes',
      ]);
      const filas = [...pagina.querySelectorAll('tbody tr')];
      expect(filas.map((f) => f.querySelectorAll('td').length)).toEqual(Array(7).fill(5));
      expect(filas.map((f) => limpio(f.querySelector('th')))).toEqual([
        '1 - 2 08:50 – 10:00',
        '3 - 4 10:10 – 11:20',
        '5 - 6 11:30 – 12:40',
        '7 - 8 12:50 – 14:00',
        '9 - 10 15:00 – 16:10',
        '11 - 12 16:20 – 17:30',
        '13 - 14 17:40 – 18:50',
      ]);
    });

    it('deja los días a la vista al bajar por la semana', () => {
      for (const dia of pagina.querySelectorAll('thead th'))
        expect(getComputedStyle(dia).position).toBe('sticky');
    });

    it('da el nombre completo del día y de la actividad', () => {
      expect(boton('Mi')!.getAttribute('aria-label')).toBe('Miércoles, 0 clases');
      expect(celda(0, 1).querySelector('abbr')!.title).toBe('Taller');
    });

    it('pone cada clase en su día y bloque, ordenadas por paralelo', () => {
      expect(clases(0, 0)).toEqual([
        'AAA1001-01 cát IBC 2-C (+2-B)',
        'MAT1002-01 cát Sala grande', // salaVisible, no el texto de la celda
      ]);
      expect(clases(4, 6)).toEqual(['FIN100-14-01 lab LAB 1']);
      expect(pagina.querySelectorAll('.clase').length).toBe(4);
    });

    it('muestra el número real del paralelo, completo', () => {
      expect(clases(0, 1)).toEqual(['IER010-100 tal LAB 1']);
    });

    it('usa el color de la asignatura que indica la API', () => {
      const color = celda(4, 6).querySelector<HTMLElement>('.clase')!.style.backgroundColor;
      expect(color).toBe('rgb(200, 231, 228)'); // tono('FIN100-14'), no tono('FIN100')
      const deIer = celda(0, 1).querySelector<HTMLElement>('.clase')!.style.backgroundColor;
      expect(deIer).toBe('rgb(241, 226, 179)'); // tono('IER010'): no se recorta el id
    });

    it('en celular se elige el día', () => {
      const visibles = () =>
        [...pagina.querySelectorAll('thead th:not(.hora):not(.otro-dia)')].map(limpio);
      expect(visibles()).toEqual(['Lunes']);
      boton('Vi')!.click();
      harness.detectChanges();
      expect(visibles()).toEqual(['Viernes']);
      expect(boton('Vi')!.getAttribute('aria-pressed')).toBe('true');
      expect(celda(4, 6).classList).not.toContain('otro-dia');
      expect(celda(0, 0).classList).toContain('otro-dia');
    });

    it('cuenta las celdas que no están en la semana y lleva a Diagnósticos', () => {
      const linea = pagina.querySelector('.excluidas')!;
      expect(limpio(linea)).toBe(
        'Celdas de la planilla que no están en la semana: 1. Míralas en Diagnósticos.',
      );
      expect(linea.querySelector('a')!.getAttribute('href')).toBe('/diagnosticos?escenario=abc123');
    });
  });

  it('dice qué dejó la importación sin cargar, con los avisos del informe', async () => {
    await abrirCon();
    const informe = pagina.querySelector('details.importacion')!;
    expect(limpio(informe.querySelector('summary'))).toBe(
      'Avisos de la importación: 2 (1 fila o clase sin cargar)',
    );
    expect(limpio(informe)).toContain('E6');
    expect(limpio(informe)).toContain('Actividad desconocida. Se saltó esa clase.');
    expect(informe.querySelectorAll('.aviso').length).toBe(2);
  });

  it('sin avisos de la importación no muestra esa lista', async () => {
    await abrirCon({ informe: { ...ESCENARIO.informe, avisos: [] } });
    expect(pagina.querySelector('details.importacion')).toBeNull();
  });

  it('muestra como texto el HTML que venga en el archivo', async () => {
    await abrirCon({
      catalogo: {
        ...ESCENARIO.catalogo,
        entradas: [entrada({ paralelo: HTML, actividad: HTML, salaVisible: HTML })],
        cursoParalelos: { AAA1001: [HTML] },
      },
      salas: [
        {
          columna: 14,
          nombre: HTML,
          nombreVisible: HTML,
          capacidad: null,
          pool: false,
          genesis: false,
          replicaDe: null,
        },
      ],
      avisos: [
        { nivel: 'advertencia', codigo: 'x', hoja: HTML, celda: 'A1', mensaje: HTML, texto: HTML },
      ],
    });
    expect(pagina.querySelector('img')).toBeNull();
    expect(clases(0, 0)[0]).toContain(HTML);
  });

  it('con predicción: muestra las cifras tal como llegan, sin dividir por las réplicas', async () => {
    await abrirCon({ version: 2, fotografia: FOTOGRAFIA });
    expect(cifras()).toEqual([
      ['alumnos con choque', '214,4 (16,7%)'],
      ['choques', '301,2'],
      ['ventanas por alumno', '4,7'],
      ['desbalance entre paralelos', '0,3'],
      ['alumnos', '1.287'],
    ]);
    expect(texto()).toContain('Promedio de 20 réplicas, con mejora local');
    expect(boton('Generar predicción')).toBeUndefined();
  });

  it.each([
    ['con', FOTOGRAFIA],
    ['sin', null],
  ])('%s predicción, lleva a sus parámetros con el mismo escenario', async (_, fotografia) => {
    await abrirCon({ fotografia });
    const enlace = [...pagina.querySelectorAll('a')].find(
      (a) => limpio(a) === 'Parámetros de la predicción',
    )!;
    expect(enlace.getAttribute('href')).toBe('/prediccion?escenario=abc123');
  });

  it('con una réplica y sin mejora local, lo dice', async () => {
    await abrirCon({ fotografia: { ...FOTOGRAFIA, replicas: 1, busquedaLocal: false } });
    expect(texto()).toContain('Promedio de 1 réplica, sin mejora local');
  });

  it('muestra los avisos del escenario como los del informe', async () => {
    await abrirCon({
      avisos: [
        {
          nivel: 'salto_clase',
          codigo: 'paralelo_invalido',
          hoja: 'HorariosYSalas',
          celda: 'D4',
          mensaje: 'Paralelo mal escrito.',
          texto: 'FIN100-1401',
        },
      ],
    });
    const aviso = limpio(pagina.querySelector('h2 + app-lista-avisos .aviso'));
    expect(aviso).toContain('D4');
    expect(aviso).toContain('Valor leído: «FIN100-1401»');
    expect(aviso).toContain('Clase no cargada');
  });

  describe('sin predicción', () => {
    beforeEach(() => abrirCon());

    it('la semana se ve igual y las cifras piden generarla', () => {
      expect(pagina.querySelectorAll('.clase').length).toBe(4);
      expect(pagina.querySelector('app-barra-cifras')).toBeNull();
      expect(limpio(pagina.querySelector('.cifras'))).toContain('genera la predicción');
    });

    it('la genera con la versión del escenario y muestra cifras y avisos', () => {
      const pedido = generar();
      expect(pedido.request.method).toBe('POST');
      expect(pedido.request.body).toEqual({ version: 1 });
      pedido.flush(
        prediccion([
          {
            nivel: 'advertencia',
            codigo: 'sigla_invalida',
            hoja: 'MALLAS',
            celda: '',
            mensaje: 'Sigla mal escrita.',
            texto: 'FIN100-1401',
          },
        ]),
      );
      harness.detectChanges();
      expect(cifras()[0]).toEqual(['alumnos con choque', '214,4 (16,7%)']);
      expect(texto()).toContain('Sigla mal escrita.');
      expect(pagina.querySelectorAll('.clase').length).toBe(4);
      expect(limpio(pagina.querySelector('.cifras [role=status]'))).toBe('Cifras listas');
      const pantalla = harness.routeDebugElement!.componentInstance as { datos(): Escenario };
      expect(pantalla.datos().version).toBe(2); // la que hay que enviar en el próximo cambio
    });

    it('al terminar, el foco del botón pasa a las cifras', () => {
      boton('Generar predicción')!.focus();
      generar().flush(prediccion());
      harness.detectChanges();
      expect(document.activeElement).toBe(pagina.querySelector('.cifras'));
    });

    it('al terminar, no mueve el foco si la persona ya está en otra parte', () => {
      const pedido = generar();
      const enlace = pagina.querySelector('a')!;
      enlace.focus();
      pedido.flush(prediccion());
      harness.detectChanges();
      expect(document.activeElement).toBe(enlace);
    });

    it('mientras la genera no la pide dos veces, lo dice y el botón conserva el foco', () => {
      const b = boton('Generar predicción')!;
      b.focus();
      b.click();
      b.click(); // antes de redibujar
      harness.detectChanges();
      b.click();
      const pedido = http.expectOne(`${API}/abc123/prediccion`);
      expect(b.getAttribute('aria-disabled')).toBe('true');
      expect(b.disabled).toBe(false);
      expect(document.activeElement).toBe(b);
      expect(limpio(pagina.querySelector('.cifras [role=status]'))).toContain('Puede tardar');
      pedido.flush(prediccion());
    });

    it('409 por versión: muestra el mensaje y carga de nuevo', () => {
      generar().flush(
        { codigo: 'version_desactualizada', mensaje: 'Alguien lo cambió antes.', version: 2 },
        { status: 409, statusText: 'x' },
      );
      harness.detectChanges();
      expect(limpio(pagina.querySelector('.cifras [role=status]'))).toContain(
        'Alguien lo cambió antes.',
      );
      boton('Cargar de nuevo')!.focus();
      boton('Cargar de nuevo')!.click();
      harness.detectChanges();
      expect(document.activeElement).toBe(pagina.querySelector('h1')); // el botón desaparece
      http.expectOne(`${API}/abc123`).flush({ ...ESCENARIO, version: 2, fotografia: FOTOGRAFIA });
      harness.detectChanges();
      expect(cifras().length).toBe(5);
      expect(texto()).not.toContain('Alguien lo cambió antes.');
    });

    it.each([
      ['409 ocupado', 409, { codigo: 'escenario_ocupado', mensaje: 'Ya hay un cambio.' }, 'Ya hay'],
      ['422', 422, { codigo: 'prediccion_imposible', mensaje: 'Sin alumnos.' }, 'Sin alumnos.'],
      ['422 de FastAPI', 422, { detail: [{ type: 'missing' }] }, 'no reconoce'],
      ['500', 500, { codigo: 'no_se_pudo_guardar', mensaje: 'No se guardó.' }, 'No se guardó.'],
      ['504 de un proxy', 504, '<html>Gateway Timeout</html>', 'error 504'],
      ['200 con otra forma', 200, { version: 2 }, 'no reconoce'],
      ['200 sin avisos', 200, { version: 2, fotografia: FOTOGRAFIA }, 'no reconoce'],
    ])('%s: muestra el error, deja la semana y permite reintentar', (_, status, cuerpo, dice) => {
      generar().flush(cuerpo, { status, statusText: 'x' });
      harness.detectChanges();
      expect(limpio(pagina.querySelector('.cifras [role=status]'))).toContain(dice);
      expect(pagina.querySelectorAll('.clase').length).toBe(4);
      expect(boton('Cargar de nuevo')).toBeUndefined();
      generar().flush(prediccion());
      harness.detectChanges();
      expect(cifras().length).toBe(5);
      expect(texto()).not.toContain('No se pudo generar');
    });

    it('si se abre otro escenario, la predicción pendiente no pisa la pantalla', async () => {
      const pendiente = generar();
      await harness.navigateByUrl('/horario?escenario=otro');
      expect(pendiente.cancelled).toBe(true);
      http.expectOne(`${API}/otro`).flush({ ...ESCENARIO, escenarioId: 'otro' });
      harness.detectChanges();
      expect(boton('Generar predicción')!.getAttribute('aria-disabled')).toBeNull();
    });
  });

  it.each([
    [404, { codigo: 'escenario_no_encontrado', mensaje: 'Ese escenario no existe.' }, 'no existe'],
    [500, { codigo: 'escenario_ilegible', mensaje: 'El archivo está dañado.' }, 'dañado'],
    [503, { codigo: 'sin_carpeta', mensaje: 'Falta ESCENARIOS_DIR.' }, 'ESCENARIOS_DIR'],
    [502, '<html>Bad Gateway</html>', 'error 502'],
    [200, { otra: 'cosa' }, 'no reconoce'],
    [200, null, 'no reconoce'],
    [200, { ...ESCENARIO, salas: undefined }, 'no reconoce'],
    [200, { ...ESCENARIO, asignaturas: undefined }, 'no reconoce'],
    [200, { ...ESCENARIO, profesores: undefined }, 'no reconoce'],
    [200, { ...ESCENARIO, bloquesProtegidos: undefined }, 'no reconoce'],
    [200, { ...ESCENARIO, informe: undefined }, 'no reconoce'],
    [200, { ...ESCENARIO, informe: { errores: [] } }, 'no reconoce'],
    [200, { ...ESCENARIO, informe: { avisos: [] } }, 'no reconoce'],
  ])('%i al abrir: muestra la falla y el paso a importar', async (status, cuerpo, dice) => {
    await abrir();
    http.expectOne(`${API}/abc123`).flush(cuerpo, { status, statusText: 'x' });
    harness.detectChanges();
    expect(limpio(pagina.querySelector('[role=status]'))).toContain('No se pudo abrir el horario');
    expect(limpio(pagina.querySelector('[role=status]'))).toContain(dice);
    expect(pagina.querySelector('a[href="/importar"]')).not.toBeNull();
    expect(pagina.querySelector('table')).toBeNull();
  });

  it('sin conexión al abrir: se puede cargar de nuevo', async () => {
    await abrir();
    http.expectOne(`${API}/abc123`).error(new ProgressEvent('error'));
    harness.detectChanges();
    expect(texto()).toContain('No hay conexión con el servidor');
    boton('Cargar de nuevo')!.click();
    harness.detectChanges();
    http.expectOne(`${API}/abc123`).flush(ESCENARIO);
    harness.detectChanges();
    expect(pagina.querySelectorAll('.clase').length).toBe(4);
  });
});

it('con la configuración de la app, lee el id de la dirección y escribe la coma decimal', async () => {
  TestBed.configureTestingModule({
    providers: [conCuenta('administrador'), ...appConfig.providers, provideHttpClientTesting()],
  });
  const harness = await RouterTestingHarness.create('/horario?escenario=abc123');
  TestBed.inject(HttpTestingController)
    .expectOne((p) => p.url.endsWith('/escenarios/abc123'))
    .flush({ ...ESCENARIO, fotografia: FOTOGRAFIA });
  harness.detectChanges();
  expect(harness.routeNativeElement!.querySelector('dd')!.textContent).toContain('214,4');
});
