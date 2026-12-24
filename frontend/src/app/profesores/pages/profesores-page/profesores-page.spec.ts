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
import {
  CargaProfesores,
  FilaCarga,
  ProfesoresEscenario,
} from '../../../escenario/interfaces/escenario';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { routes } from '../../../app.routes';
import { API_URL } from '../../../shared/api-url';
import { conCuenta, sesionDe } from '../../../shared/pruebas/cuenta';
import { SesionService } from '../../../shared/services/sesion.service';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios/abc123';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados, con la forma del ejemplo de specs/escenario-profesores.
const fila = (profesor: string, datos: Partial<FilaCarga> = {}): FilaCarga => ({
  profesor,
  sigla: profesor.slice(0, 1),
  tipo: '',
  catedra: 0,
  taller: 0,
  laboratorio: 0,
  bloques: 0,
  horas: null,
  paralelos: [],
  ...datos,
});
const CARGA: CargaProfesores = {
  escenarioId: 'abc123',
  version: 4,
  horasPorBloque: null,
  carga: [
    fila('ANA', {
      tipo: 'PLANTA',
      catedra: 3,
      bloques: 3,
      paralelos: ['AAA1001-01', 'DDD4004-01'],
    }),
    fila(HTML, { sigla: '', taller: 1, laboratorio: 2, bloques: 3, paralelos: ['BBB2002-01'] }),
  ],
};
const PROFESORES: ProfesoresEscenario = {
  escenarioId: 'abc123',
  version: 4,
  actividades: [],
  dudosos: [
    {
      codigo: 'mas_de_dos_nombres',
      paralelo: 'AAA1001-01',
      texto: 'AAA1001-01 tiene tres nombres en Profesores: no se sabe cuál dicta el taller.',
    },
  ],
};

describe('La pantalla Profesores', () => {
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

  afterEach(() => {
    pagina?.remove();
    http.verify();
  });

  const limpio = (e: Element | null | undefined) =>
    (e?.textContent ?? '').replace(/\s+/g, ' ').trim();
  const texto = (selector?: string) => limpio(selector ? pagina.querySelector(selector) : pagina);
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === nombre)!;
  const pulsar = (e: Element) => {
    (e as HTMLElement).click();
    harness.detectChanges();
  };
  const responder = (pedido: TestRequest, cuerpo: object) => {
    pedido.flush(cuerpo);
    harness.detectChanges();
  };
  const filas = () =>
    [...pagina.querySelectorAll('tbody tr')].map((tr) =>
      [...tr.querySelectorAll('th, td')].map(limpio),
    );
  const escribir = (valor: string) => {
    const campo = pagina.querySelector<HTMLInputElement>('#horas-por-bloque')!;
    campo.value = valor;
    campo.dispatchEvent(new Event('input'));
    harness.detectChanges();
  };

  async function abrir(carga: CargaProfesores = CARGA, profesores = PROFESORES) {
    harness = await RouterTestingHarness.create('/profesores?escenario=abc123');
    pagina = harness.routeNativeElement!;
    document.body.append(pagina);
    expect(texto('[role=status]')).toBe('Leyendo a los profesores…');
    responder(http.expectOne(`${API}/profesores/carga`), carga);
    responder(http.expectOne(`${API}/profesores`), profesores);
  }

  it('sin escenario en la dirección no pide nada y lleva a importar', async () => {
    harness = await RouterTestingHarness.create('/profesores');
    pagina = harness.routeNativeElement!;
    expect(texto()).toContain('primero importa la planilla');
    expect(pagina.querySelector('a.principal')!.getAttribute('href')).toBe('/importar');
  });

  it('muestra la carga en bloques y avisa que faltan las horas por bloque', async () => {
    await abrir();
    expect(TestBed.inject(EscenarioService).ultimo()).toBe('abc123');
    expect(texto('[role=status]')).toBe('2 profesores 1 caso dudoso');
    expect(filas()).toEqual([
      ['ANA A · Planta', '3', '—sin dato', '3', '0', '0', 'AAA1001-01, DDD4004-01'],
      [`${HTML} sin sigla`, '3', '—sin dato', '0', '1', '2', 'BBB2002-01'],
    ]);
    // Un nombre con HTML se ve como texto.
    expect(pagina.querySelector('tbody img')).toBeNull();
    expect(texto('app-horas-bloque')).toContain('Falta saber cuántas horas vale un bloque');
    // Cada paralelo abre su clase en el horario.
    expect(pagina.querySelector('tbody a')!.getAttribute('href')).toBe(
      '/horario?escenario=abc123&clase=AAA1001-01',
    );
  });

  it('fija las horas por bloque con la coma decimal y vuelve a pedir la carga', async () => {
    await abrir();
    pulsar(boton('Fijar las horas por bloque'));
    const campo = pagina.querySelector<HTMLInputElement>('#horas-por-bloque')!;
    expect(campo.getAttribute('type')).toBe('text');
    expect(document.activeElement).toBe(campo);

    // Lo que no se lee como número va tal como se escribió: el error es el de la API (13h).
    escribir('abc');
    pulsar(boton('Guardar'));
    const mal = http.expectOne(`${API}/configuracion`);
    expect(mal.request.body).toEqual({ version: 4, horasPorBloque: 'abc' });
    mal.flush(
      {
        codigo: 'pedido_mal_formado',
        mensaje: 'Pedido mal formado: horasPorBloque tiene que ser un número.',
      },
      { status: 422, statusText: 'x' },
    );
    harness.detectChanges();
    expect(texto('app-horas-bloque [role=status]')).toBe(
      'No se pudieron guardar las horas por bloque. Pedido mal formado: horasPorBloque tiene que ser un número.',
    );
    expect(campo.getAttribute('aria-invalid')).toBe('true');
    expect(document.contains(campo)).toBe(true);

    escribir('1,5');
    pulsar(boton('Guardar'));
    const p = http.expectOne(`${API}/configuracion`);
    expect(p.request.method).toBe('PATCH');
    expect(p.request.body).toEqual({ version: 4, horasPorBloque: 1.5 });
    expect(texto('app-horas-bloque [role=status]')).toBe('Guardando…');
    responder(p, { escenarioId: 'abc123', version: 5, configuracion: { horasPorBloque: 1.5 } });
    responder(http.expectOne(`${API}/profesores/carga`), {
      ...CARGA,
      version: 5,
      horasPorBloque: 1.5,
      carga: CARGA.carga.map((f) => ({ ...f, horas: f.bloques * 1.5 })),
    });
    expect(texto('app-horas-bloque')).toBe('Un bloque vale 1,5 horas. Cambiar Quitar');
    expect(filas().map((f) => f[2])).toEqual(['4,5', '4,5']);
    expect(document.activeElement).toBe(boton('Cambiar'));

    // Cambiarla parte con el valor de ahora, y se envía con la versión nueva.
    pulsar(boton('Cambiar'));
    expect(pagina.querySelector<HTMLInputElement>('#horas-por-bloque')!.value).toBe('1,5');
    escribir('2');
    pulsar(boton('Guardar'));
    expect(http.expectOne(`${API}/configuracion`).request.body).toEqual({
      version: 5,
      horasPorBloque: 2,
    });
  });

  it('«Quitar» deja la carga en bloques, y el foco va a «Fijar las horas por bloque»', async () => {
    await abrir({ ...CARGA, horasPorBloque: 2 });
    pulsar(boton('Quitar'));
    const p = http.expectOne(`${API}/configuracion`);
    expect(p.request.body).toEqual({ version: 4, quitarHorasPorBloque: true });
    responder(p, { escenarioId: 'abc123', version: 5, configuracion: {} });
    responder(http.expectOne(`${API}/profesores/carga`), { ...CARGA, version: 5 });
    expect(texto('app-horas-bloque')).toContain('Falta saber cuántas horas vale un bloque');
    expect(document.activeElement).toBe(boton('Fijar las horas por bloque'));
  });

  it('si «Quitar» falla, dice que no se pudieron quitar (revisión, R3)', async () => {
    await abrir({ ...CARGA, horasPorBloque: 2 });
    pulsar(boton('Quitar'));
    expect(texto('app-horas-bloque [role=status]')).toBe('Quitando…');
    http
      .expectOne(`${API}/configuracion`)
      .flush({ codigo: 'x', mensaje: 'Se cortó.' }, { status: 500, statusText: 'x' });
    harness.detectChanges();
    expect(texto('app-horas-bloque [role=status]')).toBe(
      'No se pudieron quitar las horas por bloque. Se cortó.',
    );
    // Después, fijarlas vuelve a decir «guardar».
    pulsar(boton('Cambiar'));
    escribir('abc');
    pulsar(boton('Guardar'));
    http
      .expectOne(`${API}/configuracion`)
      .flush(
        { codigo: 'pedido_mal_formado', mensaje: 'No es un número.' },
        { status: 422, statusText: 'x' },
      );
    harness.detectChanges();
    expect(texto('app-horas-bloque [role=status]')).toBe(
      'No se pudieron guardar las horas por bloque. No es un número.',
    );
  });

  it('si se quitaron y falla leer la carga, dice que se quitaron (revisión, R3)', async () => {
    await abrir({ ...CARGA, horasPorBloque: 2 });
    pulsar(boton('Quitar'));
    responder(http.expectOne(`${API}/configuracion`), {
      escenarioId: 'abc123',
      version: 5,
      configuracion: {},
    });
    http
      .expectOne(`${API}/profesores/carga`)
      .flush({ codigo: 'x', mensaje: 'Se cortó.' }, { status: 500, statusText: 'x' });
    harness.detectChanges();
    expect(texto('.cabecera [role=status]')).toBe(
      'Las horas por bloque se quitaron, pero no se pudo leer la carga de nuevo. Se cortó.',
    );
  });

  it('si se guardaron y falla leer la carga, no dice que no se guardaron', async () => {
    await abrir();
    pulsar(boton('Fijar las horas por bloque'));
    escribir('2');
    pulsar(boton('Guardar'));
    responder(http.expectOne(`${API}/configuracion`), {
      escenarioId: 'abc123',
      version: 5,
      configuracion: { horasPorBloque: 2 },
    });
    http
      .expectOne(`${API}/profesores/carga`)
      .flush({ codigo: 'x', mensaje: 'Se cortó.' }, { status: 500, statusText: 'x' });
    harness.detectChanges();
    expect(texto('.cabecera [role=status]')).toBe(
      'Las horas por bloque se guardaron, pero no se pudo leer la carga de nuevo. Se cortó.',
    );
    expect(texto('app-horas-bloque')).not.toContain('No se pudieron guardar');
    // «Reintentar» desaparece al pulsarlo: el foco pasa al título.
    const reintentar = boton('Reintentar');
    reintentar.focus();
    pulsar(reintentar);
    expect(document.activeElement).toBe(pagina.querySelector('h1'));
    responder(http.expectOne(`${API}/profesores/carga`), { ...CARGA, version: 5 });
    responder(http.expectOne(`${API}/profesores`), { ...PROFESORES, version: 5 });
    expect(texto('.cabecera [role=status]')).toContain('2 profesores');
  });

  it('si otra ventana cambió el escenario, lo dice y ofrece cargar de nuevo', async () => {
    await abrir();
    pulsar(boton('Fijar las horas por bloque'));
    escribir('2');
    pulsar(boton('Guardar'));
    http
      .expectOne(`${API}/configuracion`)
      .flush(
        { codigo: 'version_desactualizada', mensaje: 'Otra persona lo cambió.' },
        { status: 409, statusText: 'x' },
      );
    harness.detectChanges();
    expect(texto('app-horas-bloque [role=status]')).toContain('Otra persona lo cambió.');
    expect(texto('.cabecera [role=status]')).toContain('El horario cambió');
    pulsar(boton('Cargar de nuevo'));
    expect(document.activeElement).toBe(pagina.querySelector('h1'));
    responder(http.expectOne(`${API}/profesores/carga`), { ...CARGA, version: 6 });
    responder(http.expectOne(`${API}/profesores`), { ...PROFESORES, version: 6 });
    expect(texto('.cabecera [role=status]')).toContain('2 profesores');
  });

  it('si otra ventana cambió el escenario entre guardar y volver a leer, lo dice', async () => {
    await abrir();
    pulsar(boton('Fijar las horas por bloque'));
    escribir('2');
    pulsar(boton('Guardar'));
    responder(http.expectOne(`${API}/configuracion`), {
      escenarioId: 'abc123',
      version: 5,
      configuracion: { horasPorBloque: 2 },
    });
    // La carga llega con otra versión: los casos dudosos que se ven pueden ser de antes.
    responder(http.expectOne(`${API}/profesores/carga`), {
      ...CARGA,
      version: 6,
      horasPorBloque: 2,
    });
    expect(texto('.cabecera [role=status]')).toContain('El horario cambió');
    expect(boton('Cargar de nuevo')).toBeTruthy();
  });

  it('lista los casos dudosos con el enlace a su paralelo', async () => {
    await abrir();
    const dudoso = pagina.querySelector('.dudosos li')!;
    expect(limpio(dudoso)).toBe(`${PROFESORES.dudosos[0].texto} · AAA1001-01`);
    expect(dudoso.querySelector('a')!.getAttribute('href')).toBe(
      '/horario?escenario=abc123&clase=AAA1001-01',
    );
  });

  it('un caso de la hoja sin clases no lleva al horario', async () => {
    const texto1 = 'GGG6006-01: la tabla nombra CATEDRA, que no tiene clases.';
    await abrir(CARGA, {
      ...PROFESORES,
      dudosos: [{ codigo: 'tabla_sin_clases', paralelo: 'GGG6006-01', texto: texto1 }],
    });
    expect(limpio(pagina.querySelector('.dudosos li'))).toBe(texto1);
    expect(pagina.querySelector('.dudosos a')).toBeNull();
  });

  it('sin casos dudosos, lo dice', async () => {
    await abrir(CARGA, { ...PROFESORES, dudosos: [] });
    expect(texto('#titulo-dudosos + p + p')).toBe('Ningún caso dudoso.');
  });

  it('si la API falla, muestra su mensaje y permite reintentar', async () => {
    harness = await RouterTestingHarness.create('/profesores?escenario=abc123');
    pagina = harness.routeNativeElement!;
    http
      .expectOne(`${API}/profesores/carga`)
      .flush({ codigo: 'x', mensaje: 'No está.' }, { status: 404, statusText: 'x' });
    http.expectOne(`${API}/profesores`).flush(PROFESORES);
    harness.detectChanges();
    expect(texto('[role=status]')).toBe('No se pudo leer a los profesores. No está.');
    pulsar(boton('Reintentar'));
    responder(http.expectOne(`${API}/profesores/carga`), CARGA);
    responder(http.expectOne(`${API}/profesores`), PROFESORES);
    expect(filas().length).toBe(2);
  });

  it('un lector ve las horas por bloque, sin poder cambiarlas', async () => {
    TestBed.inject(SesionService).actual.set(sesionDe('lector'));
    await abrir({ ...CARGA, horasPorBloque: 1.5 });
    expect(texto('app-horas-bloque')).toBe('Un bloque vale 1,5 horas.');
    expect(pagina.querySelector('app-horas-bloque button')).toBeNull();
    expect(texto()).not.toContain('orrég');
  });

  it('un lector sin escenario no se manda a importar', async () => {
    TestBed.inject(SesionService).actual.set(sesionDe('lector'));
    harness = await RouterTestingHarness.create('/profesores');
    pagina = harness.routeNativeElement!;
    expect(pagina.querySelector('a[href="/escenarios"]')).toBeTruthy();
    expect(pagina.querySelector('a[href="/importar"]')).toBeNull();
  });
});
