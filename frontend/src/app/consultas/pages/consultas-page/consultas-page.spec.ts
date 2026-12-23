import { registerLocaleData } from '@angular/common';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import {
  HttpTestingController,
  TestRequest,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter, withComponentInputBinding } from '@angular/router';
import { App } from '../../../app';
import { routes } from '../../../app.routes';
import { API_URL } from '../../../shared/api-url';
import { sesionInterceptor } from '../../../shared/interceptors/sesion.interceptor';
import { Sesion } from '../../../shared/interfaces/sesion';
import { sesionDe } from '../../../shared/pruebas/cuenta';
import { SesionService } from '../../../shared/services/sesion.service';
import { ESPERA_MAXIMA } from '../../services/consultas.service';
import { Carga, Resultado, Valor } from '../../interfaces/consulta';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test';
const CONSOLA = `${API}/historico/consola`;
const CARGAS = `${API}/historico/cargas`;
const ESQUEMA = `${API}/historico/esquema`;
const RUT = '11.111.111-1'; // inventado

const carga = (periodo: string, cambios: Partial<Carga> = {}): Carga => ({
  periodo,
  vigente: true,
  archivada: '2026-12-23T15:00:00+00:00',
  conPrediccion: true,
  ...cambios,
});
const VISTAS = [
  {
    nombre: 'salas',
    queEs: 'Las salas de la grilla.',
    columnas: [
      { nombre: 'nombre', queEs: 'Como viene en la planilla.', unidad: null },
      { nombre: 'capacidad', queEs: 'NULL si no se conoce.', unidad: 'alumnos' },
    ],
  },
];
const resultado = (
  filas: Valor[][],
  columnas = filas[0]?.map((_, i) => `c${i}`) ?? ['c0'],
  hayMas = false,
): Resultado => ({ columnas, filas, hayMas });
const muchas = (n: number) => Array.from({ length: n }, (_, i) => [i + 1]);

/** Con la aplicación completa: el menú, los guards y la pantalla. */
describe('Consultas', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<App>;
  let pagina: HTMLElement;

  beforeAll(() =>
    Promise.all([
      import('./consultas-page'),
      import('../../../inicio/pages/inicio-page/inicio-page'),
      import('../../../ingreso/ingreso.routes'),
      import('../../../ingreso/pages/ingreso-page/ingreso-page'),
    ]),
  );

  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([sesionInterceptor])),
        provideHttpClientTesting(),
        provideRouter(routes, withComponentInputBinding()),
        { provide: API_URL, useValue: API },
        { provide: LOCALE_ID, useValue: 'es-CL' },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(App);
    pagina = fixture.nativeElement;
    document.body.append(pagina);
  });

  afterEach(() => {
    pagina.remove();
    http.verify();
  });

  const limpio = (e: Element | null | undefined) =>
    (e?.textContent ?? '').replace(/\s+/g, ' ').trim();
  const url = () => TestBed.inject(Router).url;
  const vueltas = async () => {
    for (let i = 0; i < 10; i++) {
      await new Promise((r) => setTimeout(r));
      fixture.detectChanges();
    }
  };
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === nombre)!;
  const pulsar = async (nombre: string) => {
    boton(nombre).click();
    await vueltas();
  };
  const campo = () => pagina.querySelector<HTMLTextAreaElement>('#sql')!;
  const enviar = () => pagina.querySelector<HTMLButtonElement>('button[type=submit]')!;
  const escribir = (texto: string) => {
    campo().value = texto;
    campo().dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  const elegirPeriodo = async (periodo: string) => {
    const lista = pagina.querySelector<HTMLSelectElement>('#periodo-ejemplo')!;
    lista.value = periodo;
    lista.dispatchEvent(new Event('change'));
    await vueltas();
  };
  const responder = async (pedido: TestRequest, cuerpo: object) => {
    pedido.flush(cuerpo);
    await vueltas();
  };
  const fallar = async (pedido: TestRequest, status: number, codigo: string, mensaje: string) => {
    pedido.flush({ codigo, mensaje }, { status, statusText: 'x' });
    await vueltas();
  };
  const pide = (method: string, direccion: string) => http.expectOne({ method, url: direccion });
  const celdas = () =>
    [...pagina.querySelectorAll('tbody tr')].map((f) => [...f.querySelectorAll('td')].map(limpio));
  const seccion = () => pagina.querySelector('[aria-labelledby="titulo-resultado"]')!;

  async function ir(direccion: string, sesion?: Sesion) {
    if (sesion) TestBed.inject(SesionService).actual.set(sesion);
    void TestBed.inject(Router).navigateByUrl(direccion);
    await vueltas();
  }
  async function abrir(cargas = [carga('2027-1'), carga('2026-2')]) {
    await ir('/consultas', sesionDe('administrador'));
    pide('GET', CARGAS).flush({ cargas });
    await responder(pide('GET', ESQUEMA), { vistas: VISTAS });
  }
  async function mandar(sql = 'SELECT 1') {
    escribir(sql);
    enviar().click();
    await vueltas();
    return pide('POST', CONSOLA);
  }
  const correr = async (r: Resultado, sql?: string) => responder(await mandar(sql), r);

  describe('quién entra', () => {
    it('un administrador ve el enlace, los periodos vigentes y las tablas con su unidad', async () => {
      await abrir([
        carga('2027-1'),
        carga('2027-1', { vigente: false }),
        carga('2026-2', { conPrediccion: false }),
      ]);
      expect(limpio(pagina.querySelector('nav [aria-current]'))).toBe('Consultas');
      expect([...pagina.querySelectorAll('.periodos li')].map(limpio)).toEqual([
        '2027-1 archivado el 23 de diciembre de 2026, con predicción',
        '2026-2 archivado el 23 de diciembre de 2026, sin predicción',
      ]);
      const vista = limpio(pagina.querySelector('.vista'));
      expect(vista).toContain('capacidad NULL si no se conoce. Unidad: alumnos');
      expect(vista.match(/Unidad/g)).toHaveLength(1);
    });

    it('un lector no ve el enlace, y su dirección lo lleva a Inicio sin pedir nada', async () => {
      await ir('/consultas', sesionDe('lector'));
      expect(url()).toBe('/inicio');
      expect(limpio(pagina.querySelector('nav'))).not.toContain('Consultas');
    });

    it('decide el permiso de la API, no el tipo de cuenta', async () => {
      const permisos = { editar: true, administrarCuentas: true, usarConsultas: false };
      await ir('/consultas', sesionDe('administrador', { permisos }));
      expect(url()).toBe('/inicio');
      expect(limpio(pagina.querySelector('nav'))).not.toContain('Consultas');
    });
  });

  describe('la tabla', () => {
    it('muestra las filas en el orden de la API, sin forma de ordenarlas', async () => {
      await abrir();
      const p = await mandar('SELECT sala, uso FROM x');
      expect(p.request.body).toEqual({ sql: 'SELECT sala, uso FROM x' });
      await responder(p, resultado([['B', 2], ['A', 10.5]], ['sala', 'uso'])); // prettier-ignore
      expect([...pagina.querySelectorAll('thead th')].map(limpio)).toEqual(['sala', 'uso']);
      expect(celdas()).toEqual([
        ['B', '2'],
        ['A', '10,5'],
      ]);
      expect(limpio(seccion())).toContain('2 filas');
      expect(pagina.querySelector('table button, table a')).toBeNull();
      expect(boton('Siguiente')).toBeUndefined();
    });

    it('dos columnas con el mismo nombre salen las dos, cada una con lo suyo', async () => {
      await abrir();
      await correr(resultado([[1, 2, 'x']], ['bloque', 'bloque', 'sala']));
      expect([...pagina.querySelectorAll('thead th')].map(limpio)).toEqual([
        'bloque',
        'bloque',
        'sala',
      ]);
      expect(celdas()).toEqual([['1', '2', 'x']]);
    });

    it('un dato que falta no es un 0 ni un texto vacío', async () => {
      await abrir();
      await correr(resultado([[null, 0, '']]));
      expect(celdas()).toEqual([['sin dato', '0', '(vacío)']]);
      expect([...pagina.querySelectorAll('td')].map((c) => c.className)).toEqual([
        'aparte',
        'numero',
        'aparte',
      ]);
    });

    it('un valor con HTML se lee como texto, también en el nombre de una columna', async () => {
      const malo = '<img src=x onerror=alert(1)>';
      await abrir();
      await correr(resultado([[malo]], [malo]));
      expect(celdas()).toEqual([[malo]]);
      expect(limpio(pagina.querySelector('thead th'))).toBe(malo);
      expect(pagina.querySelector('img')).toBeNull();
    });

    it('una celda larga se corta a media línea, para que no parezca completa', async () => {
      await abrir();
      await correr(resultado([['larga']]));
      const alto = parseFloat(getComputedStyle(pagina.querySelector('td div')!).maxHeight);
      expect((alto / 1.4) % 1).toBeCloseTo(0.5); // 1.4 es la altura de línea de `body`
    });

    it('sin filas lo dice, con los nombres de las columnas', async () => {
      await abrir();
      await correr(resultado([], ['sala']));
      expect(limpio(seccion())).toContain('La consulta no encontró filas.');
      expect(limpio(pagina.querySelector('thead'))).toBe('sala');
    });

    it('si el texto cambia después de correr, dice que la tabla es de la anterior', async () => {
      const aviso = 'esta tabla es de la anterior';
      await abrir();
      await correr(resultado([[1]]), 'SELECT 1');
      expect(limpio(seccion())).not.toContain(aviso);
      escribir('SELECT 2');
      expect(limpio(seccion())).toContain(aviso);
    });
  });

  it('si se edita mientras corre, el resultado dice que es de la anterior', async () => {
    await abrir();
    const p = await mandar('SELECT 1');
    escribir('SELECT 2');
    await responder(p, resultado([[1]]));
    expect(limpio(seccion())).toContain('esta tabla es de la anterior');
  });

  describe('faltan filas', () => {
    it('avisa antes de la tabla, y ninguna cuenta parece el total', async () => {
      await abrir();
      await correr(resultado(muchas(5000), ['n'], true));
      const aviso = pagina.querySelector('.faltan')!;
      expect(limpio(aviso)).toContain('Faltan filas. Llegaron las primeras 5000');
      expect(aviso.closest('[role=status]')).not.toBeNull();
      expect(
        aviso.compareDocumentPosition(pagina.querySelector('table')!) &
          Node.DOCUMENT_POSITION_FOLLOWING,
      ).toBeTruthy();
      expect(limpio(pagina.querySelector('.cuantas'))).toBe('Primeras 5000 filas · faltan más');
      expect(limpio(pagina.querySelector('caption'))).toContain('faltan filas');
    });

    it('al llegar, lleva a la vista el resultado con la tabla ya dibujada', async () => {
      await abrir();
      const p = await mandar();
      let conTabla = false;
      seccion().scrollIntoView = () => (conTabla = !!pagina.querySelector('table'));
      await responder(p, resultado(muchas(5000), ['n'], true));
      expect(conTabla).toBe(true);
    });

    it('si la API cortó por tamaño, dice cuántas llegaron y no 5000', async () => {
      await abrir();
      await correr(resultado(muchas(37), ['n'], true));
      expect(limpio(pagina.querySelector('.cuantas'))).toBe('Primeras 37 filas · faltan más');
      expect(limpio(seccion())).not.toContain('5000');
      expect(limpio(seccion())).toContain('Aquí se cortó el resultado: faltan filas.');
    });

    it('con 5000 justas no hay aviso', async () => {
      await abrir();
      await correr(resultado(muchas(5000), ['n']));
      expect(limpio(pagina.querySelector('.cuantas'))).toBe('5000 filas');
      expect(limpio(seccion())).not.toMatch(/faltan/i);
    });

    it('va de a 200 filas, y la última página dice que ahí se cortó', async () => {
      await abrir();
      await correr(resultado(muchas(401), ['n'], true));
      expect(celdas()).toHaveLength(200);
      expect(limpio(pagina.querySelector('.paginas span'))).toBe(
        'Viendo de la 1 a la 200, de las 401 que llegaron · faltan más',
      );
      await pulsar('Anterior');
      expect(celdas()[0]).toEqual(['1']);
      const marco = pagina.querySelector('.marco')!;
      marco.scrollTop = 500;
      await pulsar('Siguiente');
      expect(celdas()[0]).toEqual(['201']);
      expect(marco.scrollTop).toBe(0); // si no, se saltaría las primeras sin verlas
      expect(pagina.querySelector('.corte')).toBeNull();
      await pulsar('Siguiente');
      expect(celdas()).toEqual([['401']]);
      expect(pagina.querySelector('.corte')).not.toBeNull();
      await pulsar('Siguiente');
      expect(celdas()).toEqual([['401']]);
      await correr(resultado(muchas(300), ['n']), 'SELECT 2');
      expect(celdas()[0]).toEqual(['1']); // un resultado nuevo empieza por el principio
      expect(limpio(pagina.querySelector('.paginas span'))).toBe(
        'Viendo de la 1 a la 200, de las 300 que llegaron',
      );
    });
  });

  describe('mientras corre', () => {
    it('no se manda otra, ni con el botón ni con Ctrl + Enter, y la tabla anterior se borra', async () => {
      await abrir();
      await correr(resultado([['vieja']]));
      const p = await mandar('SELECT 2');
      expect(celdas()).toEqual([]);
      expect(limpio(enviar())).toBe('Corriendo…');
      expect(enviar().getAttribute('aria-disabled')).toBe('true');
      expect(limpio(pagina)).toContain('Puede tardar unos 10 segundos. No se puede detener');
      enviar().click();
      campo().dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', ctrlKey: true }));
      await vueltas();
      await responder(p, resultado([['nueva']])); // `pide` y `verify` fallan si hubo más de uno
      expect(celdas()).toEqual([['nueva']]);
      expect(limpio(enviar())).toBe('Correr');
    });

    it('Ctrl + Enter también la corre', async () => {
      await abrir();
      escribir('SELECT 1');
      campo().dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', ctrlKey: true }));
      const envio = new Event('submit', { cancelable: true });
      campo().form!.dispatchEvent(envio);
      expect(envio.defaultPrevented).toBe(true); // el envío del navegador recargaría la página
      await vueltas();
      await responder(pide('POST', CONSOLA), resultado([[1]]));
      expect(celdas()).toEqual([['1']]);
    });

    it('al salir y volver sigue bloqueada, y sus filas no aparecen', async () => {
      await abrir();
      const p = await mandar();
      await ir('/inicio');
      expect(p.cancelled).toBe(false);
      await ir('/consultas');
      pide('GET', CARGAS).flush({ cargas: [carga('2027-1')] });
      await responder(pide('GET', ESQUEMA), { vistas: VISTAS });
      expect(campo().value).toBe('');
      expect(limpio(enviar())).toBe('Esperando la consulta anterior…');
      escribir('SELECT 2');
      enviar().click();
      await vueltas();
      http.expectNone((r) => r.url === CONSOLA && r.body.sql === 'SELECT 2');
      await responder(p, resultado([[RUT]]));
      expect(limpio(pagina)).not.toContain(RUT);
      expect(limpio(enviar())).toBe('Correr');
    });

    it.each([
      [422, 'sql_no_permitido', 'La consola solo lee el histórico: no se puede leer «x».'],
      [422, 'tiempo_agotado', 'La consulta tardó más de 10 segundos y se detuvo.'],
      [422, 'consulta_demasiado_compleja', 'La consulta es demasiado grande para el servidor.'],
      [409, 'consola_ocupada', 'Hay otras consultas corriendo.'],
    ])(
      'un %s %s se muestra con su mensaje, y lo escrito sigue',
      async (estado, codigo, mensaje) => {
        await abrir();
        await correr(resultado([['vieja']]));
        await fallar(await mandar('SELECT mal'), estado, codigo, mensaje);
        expect(limpio(pagina.querySelector('[role=alert] .error'))).toBe(mensaje);
        expect(pagina.querySelector('table')).toBeNull();
        expect(campo().value).toBe('SELECT mal');
        await correr(resultado([[1]]), 'SELECT 1'); // se puede corregir y repetir
        expect(pagina.querySelector('.error')).toBeNull();
      },
    );

    it('sin respuesta, se libera y dice que puede seguir corriendo', async () => {
      await abrir();
      (await mandar()).error(new ProgressEvent('error'));
      await vueltas();
      expect(limpio(pagina.querySelector('.error'))).toContain(
        'La consulta puede seguir corriendo unos segundos en el servidor',
      );
      expect(limpio(enviar())).toBe('Correr');
    });

    it('si el servidor nunca responde, se libera sola', async () => {
      await abrir();
      vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval'] });
      try {
        escribir('SELECT 1');
        enviar().click();
        const p = pide('POST', CONSOLA);
        vi.advanceTimersByTime(ESPERA_MAXIMA - 1);
        fixture.detectChanges();
        expect(limpio(enviar())).toBe('Corriendo…');
        vi.advanceTimersByTime(1);
        expect(p.cancelled).toBe(true);
      } finally {
        vi.useRealTimers();
      }
      await vueltas();
      expect(limpio(enviar())).toBe('Correr');
      expect(limpio(pagina.querySelector('.error'))).toMatch(
        /No hay conexión.*puede seguir corriendo/,
      );
    });

    it('una respuesta sin `hayMas` no se toma por completa', async () => {
      await abrir();
      await responder(await mandar(), { columnas: ['a'], filas: [[1]] });
      expect(pagina.querySelector('table')).toBeNull();
      expect(limpio(pagina.querySelector('.error'))).toContain('no reconoce');
    });
  });

  describe('lo que puede traer un RUT', () => {
    const OTRA = 'otra@ejemplo.invalid';
    const entra = async () => {
      TestBed.inject(SesionService).revisar();
      await responder(pide('GET', `${API}/sesion`), sesionDe('administrador', { correo: OTRA }));
    };

    it('si entra otra persona, no quedan el SQL ni las filas ni el periodo elegido', async () => {
      await abrir();
      await elegirPeriodo('2026-2');
      await correr(resultado([[RUT]]), `SELECT '${RUT}'`);
      await pulsar('Salas más usadas'); // la pregunta de reemplazar también se cierra
      expect(pagina.querySelector('.pregunta')).not.toBeNull();
      await entra();
      expect(url()).toBe('/consultas');
      expect(campo().value).toBe('');
      expect(pagina.querySelector('table, .pregunta')).toBeNull();
      expect(limpio(pagina)).not.toContain(RUT);
      await responder(pide('GET', CARGAS), { cargas: [carga('2027-1'), carga('2026-2')] });
      await pulsar('Bloques más usados');
      expect(campo().value).toContain("IN ('2027-1')");
    });

    it('el campo de la otra persona es nuevo: «Rehacer» no devuelve lo que escribió la primera', async () => {
      await abrir();
      escribir(`SELECT '${RUT}'`);
      const antes = campo();
      await entra();
      await responder(pide('GET', CARGAS), { cargas: [] });
      expect(antes.isConnected).toBe(false);
      expect(campo().value).toBe('');
    });

    it('la respuesta que esperaba la primera no le aparece a la segunda, y mientras no va otra', async () => {
      await abrir();
      const p = await mandar(`SELECT '${RUT}'`);
      await entra();
      await responder(pide('GET', CARGAS), { cargas: [] });
      expect(p.cancelled).toBe(false);
      expect(limpio(enviar())).toBe('Esperando la consulta anterior…');
      await responder(p, resultado([[RUT]]));
      expect(limpio(pagina)).not.toContain(RUT);
      expect(limpio(enviar())).toBe('Correr');
    });

    it('los periodos se leen de nuevo, y la lectura de la primera se corta', async () => {
      await ir('/consultas', sesionDe('administrador'));
      const primera = pide('GET', CARGAS);
      await responder(pide('GET', ESQUEMA), { vistas: VISTAS });
      await entra();
      expect(primera.cancelled).toBe(true);
      await responder(pide('GET', CARGAS), { cargas: [carga('2027-1')] });
      expect(pagina.querySelectorAll('.periodos li')).toHaveLength(1);
      TestBed.inject(SesionService).actual.set(null);
      await vueltas();
      expect(pagina.querySelector('.periodos')).toBeNull();
    });

    it('un error de la primera tampoco', async () => {
      await abrir();
      await fallar(await mandar(), 422, 'sql_invalido', `no such column: ${RUT}`);
      expect(limpio(pagina)).toContain(RUT);
      await entra();
      await responder(pide('GET', CARGAS), { cargas: [] });
      expect(limpio(pagina)).not.toContain(RUT);
    });

    it('si la sesión termina, se borra sin esperar a salir de la pantalla', async () => {
      await abrir();
      await correr(resultado([[RUT]]), `SELECT '${RUT}'`);
      TestBed.inject(SesionService).actual.set(null);
      await vueltas();
      expect(url()).toBe('/consultas');
      expect(pagina.querySelector('table')).toBeNull();
      expect(campo().value).toBe('');
    });

    it('nada queda en el navegador, ni en la dirección ni en la consola', async () => {
      const consola = (['log', 'info', 'warn', 'error', 'debug'] as const).map((m) =>
        vi.spyOn(console, m),
      );
      await abrir();
      await correr(resultado([[RUT]]), `SELECT '${RUT}'`);
      await ir('/inicio');
      expect(JSON.stringify({ ...localStorage, ...sessionStorage })).toBe('{}');
      expect(JSON.stringify(consola.map((c) => c.mock.calls))).not.toContain(RUT);
      consola.forEach((c) => c.mockRestore());
      expect(url()).toBe('/inicio');
      await ir('/consultas');
      pide('GET', CARGAS).flush({ cargas: [] });
      await responder(pide('GET', ESQUEMA), { vistas: VISTAS });
      expect(url()).toBe('/consultas');
      expect(limpio(pagina)).not.toContain(RUT);
    });

    it('el campo no se recuerda ni se manda a un corrector', async () => {
      await abrir();
      expect(campo().getAttribute('autocomplete')).toBe('off');
      expect(campo().getAttribute('spellcheck')).toBe('false');
    });
  });

  describe('los ejemplos', () => {
    it('traen el periodo más nuevo, y elegir uno no lo corre', async () => {
      await abrir();
      await pulsar('Salas más usadas');
      expect(campo().value).toContain("WHERE s.periodo IN ('2027-1') AND s.replica_de IS NULL");
      expect(boton('Salas más usadas').getAttribute('aria-pressed')).toBe('true');
      http.expectNone(CONSOLA);
    });

    it('de uno intacto a otro no pregunta, y el periodo nuevo se escribe en él', async () => {
      await abrir();
      await pulsar('Salas más usadas');
      await pulsar('Bloques más usados');
      await elegirPeriodo('2026-2');
      expect(campo().value).toContain("WHERE b.periodo IN ('2026-2')");
    });

    it('pregunta antes de reemplazar algo escrito, y el periodo no lo toca', async () => {
      await abrir();
      escribir('SELECT mío');
      await elegirPeriodo('2026-2');
      expect(campo().value).toBe('SELECT mío');
      await pulsar('Salas más usadas');
      expect(campo().value).toBe('SELECT mío');
      await pulsar('Conservar lo mío');
      expect(campo().value).toBe('SELECT mío');
      expect(document.activeElement).toBe(campo());
      await pulsar('Salas más usadas');
      await pulsar('Reemplazar');
      expect(campo().value).toContain("IN ('2026-2')");
      expect(document.activeElement).toBe(campo());
    });

    it('si se sigue escribiendo, la pregunta se cierra', async () => {
      await abrir();
      escribir('SELECT mío');
      await pulsar('Salas más usadas');
      escribir('SELECT mío, y más');
      expect(pagina.querySelector('.pregunta')).toBeNull();
    });

    it('un periodo con otra forma no se ofrece: no llega al SQL', async () => {
      await abrir([carga("2027-1') --"), carga('2026-2')]);
      const opciones = [...pagina.querySelectorAll('#periodo-ejemplo option')].map(limpio);
      expect(opciones).toEqual(['2026-2']);
    });

    it('uno editado ya es texto propio', async () => {
      await abrir();
      await pulsar('Salas más usadas');
      escribir(`${campo().value} -- mío`);
      await pulsar('Bloques más usados');
      expect(pagina.querySelector('.pregunta')).not.toBeNull();
      expect(campo().value).toContain('-- mío');
    });

    it('sin predicción, avisa solo en los que la necesitan', async () => {
      await abrir([carga('2027-1', { conPrediccion: false })]);
      await pulsar('Alumnos predichos por paralelo');
      expect(limpio(pagina)).toContain('El periodo 2027-1 se archivó sin predicción');
      await pulsar('Bloques más usados');
      expect(limpio(pagina)).not.toContain('se archivó sin predicción');
    });

    it('sin periodos no se ofrecen, y la consola sigue', async () => {
      await abrir([]);
      expect(limpio(pagina)).toContain('Todavía no hay periodos archivados');
      expect(pagina.querySelector('.ejemplos')).toBeNull();
      await correr(resultado([[1]]));
      expect(celdas()).toEqual([['1']]);
    });
  });

  it('una respuesta con otra forma es una falla, no una pantalla rota', async () => {
    await ir('/consultas', sesionDe('administrador'));
    await responder(pide('GET', CARGAS), { cargas: [{ periodo: 2027 }] });
    await responder(pide('GET', ESQUEMA), { vistas: [{ nombre: 'salas' }] });
    expect(limpio(pagina).match(/no reconoce/g)).toHaveLength(2);
    await responder(await mandar(), { columnas: ['a'], filas: [1], hayMas: false });
    expect(limpio(pagina.querySelector('.error'))).toContain('no reconoce');
  });

  it('si no se pueden leer los periodos ni las tablas, lo dice y se puede repetir', async () => {
    await ir('/consultas', sesionDe('administrador'));
    await fallar(pide('GET', CARGAS), 500, 'historico_ilegible', 'No se pudo leer el histórico.');
    await fallar(pide('GET', ESQUEMA), 500, 'x', 'Falla del esquema.');
    expect(limpio(pagina)).toContain('archivados. No se pudo leer el histórico.');
    expect(limpio(pagina)).not.toContain('Todavía no hay periodos');
    boton('Leer de nuevo').focus();
    await pulsar('Leer de nuevo');
    expect(document.activeElement).toBe(pagina.querySelector('h1')); // el botón desaparece
    await responder(pide('GET', CARGAS), { cargas: [carga('2027-1')] });
    boton('Leer de nuevo').focus();
    await pulsar('Leer de nuevo');
    expect(document.activeElement).toBe(pagina.querySelector('app-panel-esquema summary'));
    await responder(pide('GET', ESQUEMA), { vistas: VISTAS });
    expect(boton('Leer de nuevo')).toBeUndefined();
    expect(pagina.querySelectorAll('.vista')).toHaveLength(1);
  });
});
