import { registerLocaleData } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { Parametros, PrediccionGuardada } from '../../../escenario/interfaces/escenario';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { App } from '../../../app';
import { routes } from '../../../app.routes';
import { API_URL } from '../../../shared/api-url';
import { conCuenta, sesionDe } from '../../../shared/pruebas/cuenta';
import { SesionService } from '../../../shared/services/sesion.service';

registerLocaleData(localeEsCl);

const API = '/api/escenarios/abc123/prediccion';

// Datos inventados, con la forma de GET /escenarios/{id}/prediccion.
const PARAMETROS: Parametros = {
  N_SIMULACIONES: 20,
  SEMILLA: 12345,
  MAX_CREDITOS: 23,
  RUIDO_PROB: 0.1,
  RUIDO_PRIORIDAD: 0.1,
  PESO_PRERREQ: 0.05,
  PROB_DEL_CURSO_REAL: true,
  N_OPTATIVOS: 4,
  INGRESOS: { ICI: 60, ICD: 0, INF: 0 },
  PERIODO_IMPAR: true,
  RESTRINGIR_HOM_ADELANTO: false,
};

const SIN_PREDICCION: PrediccionGuardada = {
  escenarioId: 'abc123',
  version: 3,
  parametros: PARAMETROS,
  prediccion: null,
  parametrosPorDefecto: PARAMETROS,
};

const CON_PREDICCION: PrediccionGuardada = {
  ...SIN_PREDICCION,
  version: 4,
  prediccion: {
    replicas: 20,
    etiquetas: [
      // Semestres distintos de la posición: si la tabla numerara las filas, se notaría.
      { clave: 'AAA1001', carrera: 'ICI', sem: 3 },
      { clave: 'AAA1001', carrera: 'INF', sem: 5 },
    ],
    resumen: {
      encabezado: [
        ['Malla', 'Total sin HOM', 'HOM', 'max_real', 'Reprueban'],
        ['prom.', 'prom.', 'prom.', 'alumnos', 'prom.'],
      ],
      totales: [
        [60.35, 1234.5, 0, 61, 0.02],
        [0, 1234.5, 0, 61, 0.02],
      ],
      matriz: [
        [1, 0.125],
        [0.004, 0.996],
      ],
    },
    texto: 'Predicción lista en 8 s (semilla 12345).\n\n63 alumnos × 20 réplicas.',
  },
};

describe('Predicción', () => {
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
        { provide: LOCALE_ID, useValue: 'es-CL' },
        { provide: API_URL, useValue: '/api' },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const limpio = (e: Element | null) => (e?.textContent ?? '').replace(/\s+/g, ' ').trim();
  const texto = () => limpio(pagina);
  const campo = (id: string) => pagina.querySelector<HTMLInputElement>(`#${id}`)!;
  const boton = (dice: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === dice);

  async function abrir(direccion = '/prediccion?escenario=abc123') {
    harness = await RouterTestingHarness.create(direccion);
    pagina = harness.routeNativeElement!;
  }

  async function abrirCon(cuerpo: PrediccionGuardada) {
    await abrir();
    http.expectOne({ method: 'GET', url: API }).flush(cuerpo);
    harness.detectChanges();
  }

  function escribir(id: string, valor: string) {
    campo(id).value = valor;
    campo(id).dispatchEvent(new Event('input'));
    harness.detectChanges();
  }

  function generar() {
    boton('Generar predicción')!.click();
    harness.detectChanges();
    return http.expectOne({ method: 'POST', url: API });
  }

  async function fallar(codigo: string, mensaje: string, status = 422) {
    generar().flush({ codigo, mensaje }, { status, statusText: 'x' });
    harness.detectChanges();
    await harness.fixture.whenStable();
  }

  it('sin escenario en la dirección no pide nada y lleva a importar', async () => {
    await abrir('/prediccion');
    expect(texto()).toContain('primero importa la planilla');
    expect(pagina.querySelector('a.boton')!.getAttribute('href')).toBe('/importar');
    expect(pagina.querySelector('form')).toBeNull();
  });

  it('sin predicción muestra los parámetros de la API y ningún resultado', async () => {
    await abrirCon(SIN_PREDICCION);
    const valores = [...pagina.querySelectorAll<HTMLInputElement>('input[type=text]')].map((i) => [
      i.id,
      i.value,
    ]);
    expect(valores).toEqual([
      ['INGRESOS-ICI', '60'],
      ['INGRESOS-ICD', '0'],
      ['INGRESOS-INF', '0'],
      ['N_SIMULACIONES', '20'],
      ['SEMILLA', '12345'], // sin punto de miles: la API lo leería como decimal
      ['MAX_CREDITOS', '23'],
      ['N_OPTATIVOS', '4'],
      ['RUIDO_PROB', '0,1'],
      ['RUIDO_PRIORIDAD', '0,1'],
      ['PESO_PRERREQ', '0,05'],
    ]);
    expect(pagina.querySelector<HTMLSelectElement>('select')!.value).toBe('true');
    expect(campo('PROB_DEL_CURSO_REAL').checked).toBe(true);
    expect(campo('RESTRINGIR_HOM_ADELANTO').checked).toBe(false);
    expect(pagina.querySelector('details')!.open).toBe(false);
    expect(texto()).toContain('Todavía no hay una predicción');
    expect(pagina.querySelector('app-matriz-demanda')).toBeNull();
  });

  it('al abrirla, la cabecera lleva a las pantallas con ese escenario', async () => {
    await abrirCon(SIN_PREDICCION);
    expect(TestBed.inject(EscenarioService).ultimo()).toBe('abc123');
    const marco = TestBed.createComponent(App);
    await marco.whenStable();
    // El marco trae su propia salida de rutas: abre la página otra vez.
    http.expectOne('/api/escenarios/abc123/prediccion').flush(SIN_PREDICCION);
    const enlaces = [...(marco.nativeElement as HTMLElement).querySelectorAll('nav a')];
    expect(
      enlaces.map((a) => [limpio(a), a.getAttribute('href'), a.getAttribute('aria-current')]),
    ).toEqual([
      ['Inicio', '/inicio?escenario=abc123', null],
      ['Importar', '/importar', null],
      ['Predicción', '/prediccion?escenario=abc123', 'page'],
      ['Horario', '/horario?escenario=abc123', null],
      ['Diagnósticos', '/diagnosticos?escenario=abc123', null],
      ['Profesores', '/profesores?escenario=abc123', null],
      ['Consultas', '/consultas', null],
      ['Cuentas', '/cuentas', null],
    ]);
  });

  it('con un segundo semestre guardado, lo muestra y lo envía', async () => {
    await abrirCon({ ...SIN_PREDICCION, parametros: { ...PARAMETROS, PERIODO_IMPAR: false } });
    expect(pagina.querySelector('select')!.value).toBe('false');
    const pedido = generar();
    expect(pedido.request.body.parametros.PERIODO_IMPAR).toBe(false);
    pedido.flush(CON_PREDICCION);
  });

  it('cada campo tiene su etiqueta', async () => {
    await abrirCon(SIN_PREDICCION);
    for (const c of pagina.querySelectorAll<HTMLInputElement>('input, select')) {
      expect(c.labels!.length, c.id).toBe(1);
    }
  });

  it('con predicción muestra su texto tal cual y la tabla, sin dividir por las réplicas', async () => {
    await abrirCon(CON_PREDICCION);
    const resumen = pagina.querySelector('.texto')!;
    expect(resumen.textContent).toBe(CON_PREDICCION.prediccion!.texto);
    expect(getComputedStyle(resumen).whiteSpace).toBe('pre-wrap');
    const filas = (donde: string) =>
      [...pagina.querySelectorAll(`${donde} tr`)].map((f) => [...f.children].map(limpio));
    expect(filas('thead')).toEqual([
      [
        'Asignatura',
        'Semestre',
        'Malla prom.',
        'Total sin HOM prom.',
        'HOM prom.',
        'max_real alumnos',
        'Reprueban prom.',
        'AAA1001 sem. 3',
        'AAA1001 sem. 5',
      ],
    ]);
    expect(filas('tbody')).toEqual([
      ['AAA1001 ICI', '3', '60,4', '1.234,5', '0', '61', '≈0', '1', '0,13'],
      ['AAA1001 INF', '5', '0', '1.234,5', '0', '61', '≈0', '≈0', '≈1'],
    ]);
    expect(boton('Generar predicción')).toBeDefined();
    const enlace = [...pagina.querySelectorAll('a')].find((a) => limpio(a) === 'Ver el horario')!;
    expect(enlace.getAttribute('href')).toBe('/horario?escenario=abc123');
  });

  it('un texto con etiquetas HTML se ve como texto', async () => {
    const malo = '<img src=x onerror=alert(1)> <b>MAT2002</b>';
    await abrirCon({
      ...CON_PREDICCION,
      prediccion: {
        ...CON_PREDICCION.prediccion!,
        texto: malo,
        etiquetas: [{ clave: malo, carrera: 'ICI', sem: 1 }],
      },
    });
    expect(pagina.querySelector('.texto')!.textContent).toBe(malo);
    expect(pagina.querySelector('img')).toBeNull();
  });

  it('envía la versión y los 11 parámetros como se escribieron, y muestra lo que devuelve la API', async () => {
    await abrirCon(SIN_PREDICCION);
    escribir('N_SIMULACIONES', '5');
    escribir('INGRESOS-INF', ' 7 ');
    escribir('RUIDO_PROB', '0,15');
    const periodo = pagina.querySelector('select')!;
    periodo.value = 'false';
    periodo.dispatchEvent(new Event('change'));
    campo('PROB_DEL_CURSO_REAL').click();
    campo('RESTRINGIR_HOM_ADELANTO').click();

    const pedido = generar();
    expect(pedido.request.body).toEqual({
      version: 3,
      parametros: {
        N_SIMULACIONES: '5',
        SEMILLA: '12345',
        MAX_CREDITOS: '23',
        RUIDO_PROB: '0,15',
        RUIDO_PRIORIDAD: '0,1',
        PESO_PRERREQ: '0,05',
        PROB_DEL_CURSO_REAL: false,
        N_OPTATIVOS: '4',
        INGRESOS: { ICI: '60', ICD: '0', INF: ' 7 ' },
        PERIODO_IMPAR: false,
        RESTRINGIR_HOM_ADELANTO: true,
      },
    });
    const parametros = { ...PARAMETROS, N_SIMULACIONES: 5, INGRESOS: { ICI: 60, ICD: 0, INF: 7 } };
    pedido.flush({ ...CON_PREDICCION, parametros, fotografia: {}, avisos: [] });
    harness.detectChanges();
    expect(campo('INGRESOS-INF').value).toBe('7');
    expect(limpio(pagina.querySelector('.avance'))).toBe('Predicción lista');
    expect(pagina.querySelectorAll('tbody tr').length).toBe(2);

    // La siguiente va con la versión nueva.
    const otro = generar();
    expect(otro.request.body.version).toBe(4);
    otro.flush(CON_PREDICCION);
  });

  it('«Valores por defecto» pone los que entrega la API, sin generar', async () => {
    await abrirCon({
      ...CON_PREDICCION,
      parametros: {
        ...PARAMETROS,
        SEMILLA: 99,
        PERIODO_IMPAR: false,
        INGRESOS: { ICI: 5, ICD: 0, INF: 7 },
      },
    });
    expect(campo('SEMILLA').value).toBe('99');
    escribir('N_SIMULACIONES', '3');
    boton('Valores por defecto')!.click();
    harness.detectChanges();
    http.expectNone(API); // no genera
    expect(campo('SEMILLA').value).toBe('12345');
    expect(campo('N_SIMULACIONES').value).toBe('20');
    expect(campo('INGRESOS-ICI').value).toBe('60');
    expect(campo('INGRESOS-INF').value).toBe('0');
    expect(pagina.querySelector('select')!.value).toBe('true');
    expect(pagina.querySelector('.texto')).not.toBeNull(); // la última predicción sigue a la vista

    const pedido = generar();
    expect(pedido.request.body.parametros).toMatchObject({
      SEMILLA: '12345',
      N_SIMULACIONES: '20',
      PERIODO_IMPAR: true,
      INGRESOS: { ICI: '60', ICD: '0', INF: '0' },
    });
    pedido.flush(CON_PREDICCION);
  });

  it('mientras genera, «Valores por defecto» no cambia nada', async () => {
    await abrirCon(SIN_PREDICCION);
    escribir('SEMILLA', '7');
    const pedido = generar();
    boton('Valores por defecto')!.click();
    harness.detectChanges();
    expect(campo('SEMILLA').value).toBe('7');
    pedido.flush(CON_PREDICCION);
  });

  it('mientras genera lo dice, esconde lo anterior y no envía otro pedido', async () => {
    await abrirCon(CON_PREDICCION);
    const pedido = generar();
    expect(limpio(pagina.querySelector('.avance'))).toContain('Simulando…');
    expect(pagina.querySelector('progress')!.hasAttribute('value')).toBe(false);
    expect(pagina.querySelector('table')).toBeNull();
    expect(pagina.querySelector('.texto')).toBeNull();
    expect(boton('Generando…')!.getAttribute('aria-disabled')).toBe('true');
    expect(boton('Generando…')!.disabled).toBe(false); // conserva el foco
    boton('Generando…')!.click();
    harness.detectChanges();
    http.expectNone(API);
    pedido.flush(CON_PREDICCION);
  });

  it('lo que se cambia mientras genera no se pisa', async () => {
    await abrirCon(SIN_PREDICCION);
    const pedido = generar();
    escribir('SEMILLA', '99');
    pedido.flush(CON_PREDICCION);
    harness.detectChanges();
    expect(campo('SEMILLA').value).toBe('99');
    expect(pagina.querySelector('table')).not.toBeNull();
  });

  describe('un parámetro que la API rechaza', () => {
    it('muestra su mensaje junto al campo, con el foco, y conserva lo escrito y lo anterior', async () => {
      await abrirCon(CON_PREDICCION);
      escribir('N_SIMULACIONES', '500');
      const mensaje = 'Réplicas: debe ser un entero entre 1 y 200.';
      await fallar('parametros_invalidos', mensaje);
      const replicas = campo('N_SIMULACIONES');
      expect(replicas.value).toBe('500');
      expect(replicas.getAttribute('aria-invalid')).toBe('true');
      const error = pagina.querySelector(`#${replicas.getAttribute('aria-describedby')}`);
      expect(limpio(error)).toBe(mensaje);
      expect(document.activeElement).toBe(replicas);
      expect(pagina.querySelectorAll('[aria-invalid]').length).toBe(1);
      expect(texto().split(mensaje).length).toBe(2); // una sola vez
      expect(pagina.querySelector('details')!.open).toBe(false);
      expect(pagina.querySelector('table')).not.toBeNull();
      // Al corregirlo y generar, el error desaparece.
      escribir('N_SIMULACIONES', '5');
      const pedido = generar();
      expect(pagina.querySelector('[aria-invalid]')).toBeNull();
      pedido.flush(CON_PREDICCION);
    });

    // Los mensajes de validar_parametros (backend/motor/prediccion/parametros.py).
    it.each([
      ['Ingresos INF: debe ser un entero entre 0 y 1000.', 'INGRESOS-INF', false],
      ['Semilla: debe ser un entero entre 0 y 2147483647.', 'SEMILLA', true],
      ['Tope de créditos: debe estar entre 1 y 60.', 'MAX_CREDITOS', true],
      ['Ruido de aprobación: debe estar entre 0 y 1.', 'RUIDO_PROB', true],
      ['Ruido de prioridad: debe estar entre 0 y 1.', 'RUIDO_PRIORIDAD', true],
      ['Peso por dependientes: debe estar entre 0 y 10.', 'PESO_PRERREQ', true],
      ['Optativos: debe ser un entero entre 0 y 10.', 'N_OPTATIVOS', true],
    ])('«%s» va en %s', async (mensaje, id, avanzado) => {
      await abrirCon(SIN_PREDICCION);
      await fallar('parametros_invalidos', mensaje);
      expect(pagina.querySelector('[aria-invalid]')!.id).toBe(id);
      expect(limpio(pagina.querySelector(`#${id}-error`))).toBe(mensaje);
      expect(pagina.querySelector('details')!.open).toBe(avanzado);
    });

    it('si no nombra un campo, se muestra bajo el botón', async () => {
      await abrirCon(SIN_PREDICCION);
      await fallar('parametros_invalidos', 'Faltan parámetros: SEMILLA.');
      expect(limpio(pagina.querySelector('.avance'))).toContain('Faltan parámetros: SEMILLA.');
      expect(pagina.querySelector('[aria-invalid]')).toBeNull();
    });
  });

  it('si otra persona cambió el escenario, muestra el mensaje y carga lo guardado', async () => {
    await abrirCon(SIN_PREDICCION);
    escribir('N_SIMULACIONES', '5');
    await fallar('version_desactualizada', 'El escenario cambió.', 409);
    expect(limpio(pagina.querySelector('.avance'))).toContain('El escenario cambió.');
    expect(campo('N_SIMULACIONES').value).toBe('5');
    boton('Cargar de nuevo')!.click();
    harness.detectChanges();
    expect(document.activeElement).toBe(pagina.querySelector('h1'));
    http.expectOne({ method: 'GET', url: API }).flush({ ...CON_PREDICCION, version: 9 });
    harness.detectChanges();
    expect(campo('N_SIMULACIONES').value).toBe('20');
    expect(boton('Cargar de nuevo')).toBeUndefined();
    const pedido = generar();
    expect(pedido.request.body.version).toBe(9);
    pedido.flush(CON_PREDICCION);
  });

  it.each([
    ['409 ocupado', 409, { codigo: 'escenario_ocupado', mensaje: 'Ya hay un cambio.' }, 'Ya hay'],
    ['422', 422, { codigo: 'prediccion_imposible', mensaje: 'Sin alumnos.' }, 'Sin alumnos.'],
    ['500', 500, { codigo: 'no_se_pudo_guardar', mensaje: 'No se guardó.' }, 'No se guardó.'],
    ['504 de un proxy', 504, '<html>Gateway Timeout</html>', 'error 504'],
    ['200 con otra forma', 200, { version: 5 }, 'no reconoce'],
    ['200 sin predicción', 200, { ...CON_PREDICCION, prediccion: {} }, 'no reconoce'],
  ])('%s al generar: muestra el error, conserva lo demás y permite reintentar', async (...caso) => {
    const [, status, cuerpo, dice] = caso;
    await abrirCon(CON_PREDICCION);
    escribir('N_SIMULACIONES', '5');
    generar().flush(cuerpo, { status, statusText: 'x' });
    harness.detectChanges();
    expect(limpio(pagina.querySelector('.avance'))).toContain(dice);
    expect(campo('N_SIMULACIONES').value).toBe('5');
    expect(pagina.querySelector('table')).not.toBeNull();
    expect(boton('Cargar de nuevo')).toBeUndefined();
    generar().flush(CON_PREDICCION);
    harness.detectChanges();
    expect(texto()).not.toContain('No se pudo generar');
  });

  it.each([
    [404, { codigo: 'escenario_no_encontrado', mensaje: 'Ese escenario no existe.' }, 'no existe'],
    [502, '<html>Bad Gateway</html>', 'error 502'],
    [200, { otra: 'cosa' }, 'no reconoce'],
    [200, null, 'no reconoce'],
    [200, { escenarioId: 'abc123', version: 3, parametros: PARAMETROS }, 'no reconoce'],
  ])('si falla la lectura (%s) lo dice y permite cargar de nuevo', async (status, cuerpo, dice) => {
    await abrir();
    expect(texto()).toContain('Cargando los parámetros…');
    http.expectOne(API).flush(cuerpo, { status, statusText: 'x' });
    harness.detectChanges();
    expect(limpio(pagina.querySelector('[role=status]'))).toContain(dice);
    expect(pagina.querySelector('form')).toBeNull();
    boton('Cargar de nuevo')!.click();
    harness.detectChanges();
    http.expectOne(API).flush(SIN_PREDICCION);
    harness.detectChanges();
    expect(pagina.querySelector('form')).not.toBeNull();
  });

  it('si se abre otro escenario, la predicción pendiente no pisa la pantalla', async () => {
    await abrirCon(SIN_PREDICCION);
    const pendiente = generar();
    await harness.navigateByUrl('/prediccion?escenario=otro');
    expect(pendiente.cancelled).toBe(true);
    http
      .expectOne('/api/escenarios/otro/prediccion')
      .flush({ ...SIN_PREDICCION, escenarioId: 'otro' });
    harness.detectChanges();
    expect(boton('Generar predicción')!.getAttribute('aria-disabled')).toBeNull();
    expect(pagina.querySelector('table')).toBeNull();
  });

  it('un lector ve la última predicción y su matriz, sin el formulario', async () => {
    TestBed.inject(SesionService).actual.set(sesionDe('lector'));
    await abrirCon(CON_PREDICCION);
    expect(pagina.querySelector('form')).toBeNull();
    expect(boton('Generar predicción')).toBeUndefined();
    expect(texto()).toContain('Última predicción');
    expect(texto()).toContain('solo un administrador puede generar otra');
    expect(harness.fixture.nativeElement.querySelector('app-matriz-demanda')).not.toBeNull();
  });
});
