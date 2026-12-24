import { Location, registerLocaleData } from '@angular/common';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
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
import { escenarioInterceptor } from '../../../escenario/interceptors/escenario.interceptor';
import { Carga } from '../../../escenario/interfaces/carga';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { API_URL } from '../../../shared/api-url';
import { sesionInterceptor } from '../../../shared/interceptors/sesion.interceptor';
import { Sesion } from '../../../shared/interfaces/sesion';
import { sesionDe } from '../../../shared/pruebas/cuenta';
import { SesionService } from '../../../shared/services/sesion.service';
import { EscenarioResumen } from '../../interfaces/escenarios';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test';
const ESCENARIOS = `${API}/escenarios`;
const CARGAS = `${API}/historico/cargas`;
const ACCIONES = `${API}/acciones`;
const A = 'aaaaaa11111111111111111111111111';
const B = 'bbbbbb22222222222222222222222222';
const BORRADO = 'cccccc33333333333333333333333333';

const escenario = (
  escenarioId: string,
  cambios: Partial<EscenarioResumen> = {},
): EscenarioResumen => ({
  escenarioId,
  version: 4,
  creado: '2026-12-20T14:02:00+00:00',
  actualizado: '2026-12-20T14:02:00+00:00',
  conPrediccion: true,
  archivado: [],
  ...cambios,
});
const carga = (n: number, cambios: Partial<Carga> = {}): Carga => ({
  carga: n,
  periodo: '2027-1',
  vigente: true,
  archivada: '2026-12-21T10:00:00+00:00',
  escenarioId: A,
  version: 4,
  conPrediccion: true,
  ...cambios,
});

/** Con la aplicación completa: el menú, los guards, los interceptores y la pantalla. */
describe('Escenarios', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<App>;
  let pagina: HTMLElement;

  beforeAll(() =>
    Promise.all([
      import('./escenarios-page'),
      import('../../../inicio/pages/inicio-page/inicio-page'),
      import('../../../profesores/pages/profesores-page/profesores-page'),
    ]),
  );

  beforeEach(() => {
    sessionStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([sesionInterceptor, escenarioInterceptor])),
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
  const texto = (selector = 'main') => limpio(pagina.querySelector(selector));
  const url = () => TestBed.inject(Router).url;
  const vueltas = async () => {
    for (let i = 0; i < 10; i++) {
      await new Promise((r) => setTimeout(r));
      fixture.detectChanges();
    }
  };
  const entrar = async (tipo: Sesion['tipo'], cambios?: Partial<Sesion>) => {
    TestBed.inject(SesionService).actual.set(sesionDe(tipo, cambios));
    await vueltas();
  };
  const ir = async (direccion: string) => {
    void TestBed.inject(Router).navigateByUrl(direccion);
    await vueltas();
  };
  const pide = (method: string, direccion: string) =>
    http.expectOne((p) => p.method === method && p.url === direccion);
  const responder = async (pedido: TestRequest, cuerpo: object | null) => {
    pedido.flush(cuerpo);
    await vueltas();
  };
  const fallar = async (pedido: TestRequest, status: number, codigo: string, mensaje = codigo) => {
    pedido.flush({ codigo, mensaje }, { status, statusText: 'x' });
    await vueltas();
  };
  /** Las dos lecturas de un administrador. */
  const leer = async (escenarios: EscenarioResumen[], cargas: Carga[] = [], ilegibles = 0) => {
    pide('GET', ESCENARIOS).flush({ escenarios, ilegibles });
    await responder(pide('GET', CARGAS), { cargas });
  };
  const abrir = async (escenarios: EscenarioResumen[], cargas: Carga[] = [], ilegibles = 0) => {
    await entrar('administrador');
    await ir('/escenarios');
    await leer(escenarios, cargas, ilegibles);
  };
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll<HTMLButtonElement>('main button')].find(
      (b) => (b.getAttribute('aria-label') ?? limpio(b)) === nombre || limpio(b) === nombre,
    )!;
  const pulsar = async (nombre: string) => {
    boton(nombre).click();
    await vueltas();
  };
  const campo = () => pagina.querySelector<HTMLInputElement>('#periodo');
  const escribir = async (periodo: string) => {
    campo()!.value = periodo;
    campo()!.dispatchEvent(new Event('input'));
    await vueltas();
  };
  /** Hasta la pregunta, sin confirmar. */
  const preguntarArchivar = async (periodo = '2027-1', id = 'aaaaaa') => {
    await pulsar(`Archivar: escenario ${id}`);
    await escribir(periodo);
    await pulsar('Continuar');
  };
  const recordar = (id: string) => TestBed.inject(EscenarioService).ultimo.set(id);
  const guardado = () => sessionStorage.getItem('docencia.ultimo');

  describe('la lista', () => {
    it('un lector la ve y abre un horario, sin acciones ni pedidos del histórico', async () => {
      await entrar('lector');
      await ir('/inicio');
      pagina.querySelector<HTMLAnchorElement>('main a[href="/escenarios"]')!.click();
      await vueltas();
      expect(url()).toBe('/escenarios');
      await responder(pide('GET', ESCENARIOS), {
        escenarios: [
          escenario(A, { archivado: [{ carga: 1, periodo: '2027-1', vigente: true, version: 4 }] }),
        ],
        ilegibles: 0,
      });
      expect(texto()).toContain('Archivado para 2027-1');
      expect(pagina.querySelector(`main a[href="/horario?escenario=${A}"]`)?.textContent).toContain(
        'Abrir horario',
      );
      expect([...pagina.querySelectorAll('main button')].map(limpio)).toEqual(['Actualizar']);
      expect(texto()).not.toContain('Cargas archivadas');
      expect(texto()).not.toContain('Quién hizo qué');
    });

    it('dice cuántos no se pueden leer, y que no se sabe qué está archivado', async () => {
      await abrir([escenario(A, { archivado: null })], [], 2);
      expect(texto()).toContain('no se sabe qué escenarios están archivados');
      expect(texto()).toContain('Hay 2 escenarios guardados que no se pueden leer');
      await pulsar('Borrar: escenario aaaaaa');
      expect(texto('.panel')).toContain('no se sabe si este escenario está ahí');
      expect(texto('.panel')).not.toContain('no se ha archivado');
    });

    it('avisa si cambió después de archivarse, y no muestra las reemplazadas', async () => {
      await abrir([
        escenario(A, {
          archivado: [
            { carga: 2, periodo: '2027-1', vigente: true, version: 3 },
            { carga: 1, periodo: '2026-2', vigente: false, version: 1 },
          ],
        }),
      ]);
      const fila = texto('li.escenario');
      expect(fila).toContain('Archivado para 2027-1 Cambió después de archivarse');
      expect(fila).not.toContain('2026-2');
    });

    it('si las cargas no se pueden leer, la lista se ve, y archivar no sigue', async () => {
      await entrar('administrador');
      await ir('/escenarios');
      pide('GET', ESCENARIOS).flush({ escenarios: [escenario(A)], ilegibles: 0 });
      await fallar(pide('GET', CARGAS), 500, 'historico_ilegible', 'No se pudo leer.');
      expect(texto()).toContain('No se pudieron leer las cargas archivadas. No se pudo leer.');
      await preguntarArchivar();
      expect(texto('.panel')).toContain('no se sabe si ese periodo ya tiene una');
    });

    it('vacía, ofrece importar solo a quien puede', async () => {
      await abrir([]);
      expect(pagina.querySelector('main a[href="/importar"]')).toBeTruthy();
    });
  });

  describe('borrar', () => {
    it('pregunta antes; cancelar no manda nada y confirmar manda la versión', async () => {
      recordar(A);
      await abrir([
        escenario(A, { archivado: [{ carga: 1, periodo: '2027-1', vigente: true, version: 4 }] }),
      ]);
      expect(texto('li.escenario')).toContain('El que tienes abierto');
      await pulsar('Borrar: escenario aaaaaa');
      expect(texto('.panel')).toContain(
        '¿Borrar el escenario aaaaaa, importado el 20 de diciembre',
      );
      expect(texto('.panel')).toContain('2027-1 sigue en el histórico y en Consultas');
      expect(texto('.panel')).toContain('hasta 30 días');
      await pulsar('Cancelar');
      expect(pagina.querySelector('.panel')).toBeNull();

      await pulsar('Borrar: escenario aaaaaa');
      await pulsar('Sí, borrar el escenario');
      const pedido = pide('DELETE', `${ESCENARIOS}/${A}`);
      expect(pedido.request.params.toString()).toBe('version=4&confirmar=true');
      await responder(pedido, null);
      await leer([]);
      expect(texto('.nota')).toBe('Escenario aaaaaa borrado.');
      expect(document.activeElement).toBe(pagina.querySelector('.nota'));
      expect(guardado()).toBeNull();
      expect(TestBed.inject(EscenarioService).ultimo()).toBeUndefined();
    });

    it('sin archivar, dice que en el histórico no queda nada', async () => {
      await abrir([escenario(A)]);
      await pulsar('Borrar: escenario aaaaaa');
      expect(texto('.panel')).toContain('este escenario no se ha archivado');
    });

    it('borrar otro no olvida el que está abierto', async () => {
      recordar(B);
      await abrir([escenario(A), escenario(B)]);
      await pulsar('Borrar: escenario aaaaaa');
      await pulsar('Sí, borrar el escenario');
      await responder(pide('DELETE', `${ESCENARIOS}/${A}`), null);
      await leer([escenario(B)]);
      expect(guardado()).toBe(B);
    });

    it('con otra versión recarga, pregunta de nuevo y no reintenta', async () => {
      await abrir([escenario(A)]);
      await pulsar('Borrar: escenario aaaaaa');
      await pulsar('Sí, borrar el escenario');
      await fallar(pide('DELETE', `${ESCENARIOS}/${A}`), 409, 'version_desactualizada');
      await pulsar('Sí, borrar el escenario'); // todavía recarga: no manda nada
      http.expectNone(`${ESCENARIOS}/${A}`);
      await leer([escenario(A, { version: 5 })]);
      expect(texto('.panel')).toContain('cambió mientras decidías. Revisa y confirma otra vez');
      await pulsar('Sí, borrar el escenario');
      const pedido = pide('DELETE', `${ESCENARIOS}/${A}`);
      expect(pedido.request.params.get('version')).toBe('5');
      await responder(pedido, null);
      await leer([]);
    });

    it('si al recargar ya no está, lo dice y no pregunta', async () => {
      await abrir([escenario(A)]);
      await pulsar('Borrar: escenario aaaaaa');
      await pulsar('Sí, borrar el escenario');
      await fallar(pide('DELETE', `${ESCENARIOS}/${A}`), 409, 'version_desactualizada');
      await leer([]);
      expect(pagina.querySelector('.panel')).toBeNull();
      expect(texto('.nota')).toContain('ya no está');
    });

    it.each([
      [500, 'accion_sin_registro', 'La acción se hizo, pero no se anotó.'],
      [404, 'escenario_no_encontrado', 'No existe ese escenario.'],
    ])('%i %s: el mensaje, recarga y no repite', async (status, codigo, mensaje) => {
      recordar(A);
      await abrir([escenario(A)]);
      await pulsar('Borrar: escenario aaaaaa');
      await pulsar('Sí, borrar el escenario');
      await fallar(pide('DELETE', `${ESCENARIOS}/${A}`), status, codigo, mensaje);
      expect(pagina.querySelector('.panel')).toBeNull();
      await leer([]);
      expect(texto('.nota')).toBe(mensaje);
      expect(guardado()).toBeNull();
    });

    it('si se corta la conexión, dice que pudo hacerse, recarga y no repite', async () => {
      await abrir([escenario(A)]);
      await pulsar('Borrar: escenario aaaaaa');
      await pulsar('Sí, borrar el escenario');
      pide('DELETE', `${ESCENARIOS}/${A}`).error(new ProgressEvent('error'));
      await vueltas();
      await leer([escenario(A)]);
      expect(texto('.nota')).toBe(
        'Se cortó la conexión o el servidor no respondió bien. Puede que se haya hecho: revisa la lista antes de repetirlo.',
      );
      expect(pagina.querySelector('.panel')).toBeNull();
    });

    it('ocupado: el mensaje, y el panel sigue abierto sin recargar', async () => {
      await abrir([escenario(A)]);
      await pulsar('Borrar: escenario aaaaaa');
      await pulsar('Sí, borrar el escenario');
      await fallar(pide('DELETE', `${ESCENARIOS}/${A}`), 409, 'escenario_ocupado', 'En curso.');
      expect(texto('.panel')).toContain('No se borró. En curso.');
    });

    it('el segundo clic de un doble clic no confirma', async () => {
      await abrir([escenario(A)]);
      await pulsar('Borrar: escenario aaaaaa');
      boton('Sí, borrar el escenario').dispatchEvent(
        new MouseEvent('click', { bubbles: true, detail: 2 }),
      );
      await vueltas();
      http.expectNone(`${ESCENARIOS}/${A}`);
    });
  });

  describe('archivar', () => {
    it('un periodo sin carga: pregunta, archiva y vuelve a leer', async () => {
      await abrir([escenario(A)]);
      await preguntarArchivar(' 2027-1 ');
      expect(texto('.panel')).toContain('¿Archivar el escenario aaaaaa para 2027-1?');
      expect(texto('.panel')).toContain('2027-1 no tiene carga vigente');
      expect(texto('.panel')).not.toContain('No tiene predicción');
      await pulsar('Sí, archivar');
      const pedido = pide('POST', CARGAS);
      expect(pedido.request.body).toEqual({ escenarioId: A, version: 4, periodo: '2027-1' });
      await responder(pedido, {
        carga: 1,
        periodo: '2027-1',
        reemplaza: null,
        conPrediccion: true,
      });
      await leer([escenario(A)], [carga(1)]);
      expect(texto('.nota')).toBe('Archivado para 2027-1, con cifras de alumnos.');
    });

    it('si el periodo ya tiene carga, dice cuál y que no se puede volver a ella', async () => {
      await abrir([escenario(A)], [carga(1, { escenarioId: BORRADO })]);
      await preguntarArchivar();
      const pregunta = texto('.panel');
      expect(pregunta).toContain('2027-1 ya tiene una carga, archivada el 21 de diciembre');
      expect(pregunta).toContain('desde el escenario cccccc');
      expect(pregunta).toContain('Su escenario ya no está en la lista');
      await pulsar('Sí, reemplazar la carga');
      await responder(pide('POST', CARGAS), {
        carga: 2,
        periodo: '2027-1',
        reemplaza: 1,
        conPrediccion: true,
      });
      await leer([escenario(A)]);
      expect(texto('.nota')).toContain('Reemplazó a la carga anterior.');
    });

    it('el mismo escenario sin cambios: la carga será igual', async () => {
      await abrir([escenario(A)], [carga(1)]);
      await preguntarArchivar();
      expect(texto('.panel')).toContain('la carga nueva será igual');
    });

    it('sin predicción, avisa antes y se archiva sin cifras', async () => {
      await abrir([escenario(A, { conPrediccion: false })]);
      await preguntarArchivar();
      expect(texto('.panel')).toContain('No tiene predicción: se archiva el horario, sin cifras');
      await pulsar('Sí, archivar');
      await responder(pide('POST', CARGAS), {
        carga: 1,
        periodo: '2027-1',
        reemplaza: null,
        conPrediccion: false,
      });
      await leer([escenario(A)]);
      expect(texto('.nota')).toContain('sin cifras de alumnos');
    });

    it('con la fotografía desactualizada no se archiva, y lleva al horario', async () => {
      await abrir([escenario(A)]);
      await preguntarArchivar();
      await pulsar('Sí, archivar');
      await fallar(pide('POST', CARGAS), 409, 'fotografia_desactualizada', 'Regenérala.');
      expect(texto('.panel')).toContain('No se archivó. Regenérala.');
      expect(pagina.querySelector(`.panel a[href="/horario?escenario=${A}"]`)).toBeTruthy();
    });

    it('un periodo mal escrito no pregunta ni pide nada', async () => {
      await abrir([escenario(A)]);
      await preguntarArchivar('2027');
      expect(texto('.panel')).toContain('El periodo se escribe con el año y el semestre');
      expect(campo()!.value).toBe('2027');
      expect(document.activeElement).toBe(campo());
    });

    it('si el periodo no calza, vuelve al campo con lo escrito', async () => {
      await abrir([escenario(A)]);
      await preguntarArchivar();
      await pulsar('Sí, archivar');
      await fallar(pide('POST', CARGAS), 422, 'periodo_no_calza', 'La planilla es de 2026-2.');
      expect(texto('#error-periodo')).toBe('La planilla es de 2026-2.');
      expect(campo()!.value).toBe('2027-1');
      expect(document.activeElement).toBe(campo());
    });

    it('la pregunta para otro periodo no trae el error del anterior', async () => {
      await abrir([escenario(A)]);
      await preguntarArchivar('2026-2');
      await pulsar('Sí, archivar');
      await fallar(pide('POST', CARGAS), 422, 'periodo_no_calza', 'La planilla es de 2027-1.');
      await escribir('2027-1');
      await pulsar('Continuar');
      expect(texto('.panel')).toContain('¿Archivar el escenario aaaaaa para 2027-1?');
      expect(texto('.panel')).not.toContain('No se archivó');
      // Si vuelve a fallar, se ve de nuevo.
      await pulsar('Sí, archivar');
      await fallar(pide('POST', CARGAS), 409, 'escenario_ocupado', 'En curso.');
      expect(texto('.panel')).toContain('No se archivó. En curso.');
    });

    it('si el escenario de la carga que se reemplaza cambió, avisa que no quedará igual', async () => {
      await abrir([escenario(A, { version: 5 })], [carga(1)]);
      await preguntarArchivar();
      expect(texto('.panel')).toContain('al archivarlo de nuevo no quedará igual');
      expect(texto('.panel')).not.toContain('la carga nueva será igual');
    });

    it('con otra versión vuelve a preguntar; sin las cargas no deja confirmar', async () => {
      await abrir([escenario(A)]);
      await preguntarArchivar();
      await pulsar('Sí, archivar');
      await fallar(pide('POST', CARGAS), 409, 'version_desactualizada');
      pide('GET', ESCENARIOS).flush({ escenarios: [escenario(A, { version: 5 })], ilegibles: 0 });
      await fallar(pide('GET', CARGAS), 500, 'historico_ilegible');
      expect(texto('.panel')).toContain('¿Archivar el escenario aaaaaa para 2027-1?');
      expect(texto('.panel')).toContain('no se sabe si 2027-1 ya tiene una');
      await pulsar('Sí, archivar');
      http.expectNone(CARGAS);
    });
  });

  describe('si al recargar la lista falla, lo que se ve es de antes', () => {
    /** Se archivó desde otra parte: las cargas se leen, y la lista no. */
    const abrirDesactualizada = async () => {
      await abrir([escenario(A)]);
      await pulsar('Actualizar');
      pide('GET', ESCENARIOS).flush(
        { codigo: 'sin_carpeta', mensaje: 'Falta la carpeta.' },
        { status: 503, statusText: 'x' },
      );
      await responder(pide('GET', CARGAS), { cargas: [carga(1, { escenarioId: B })] });
      expect(texto()).toContain('Lo que se ve es de antes');
    };

    it('borrar no afirma que el escenario no se ha archivado', async () => {
      await abrirDesactualizada();
      await pulsar('Borrar: escenario aaaaaa');
      expect(texto('.panel')).toContain('no se sabe si este escenario está en el histórico');
      expect(texto('.panel')).not.toContain('no se ha archivado');
    });

    it('archivar no afirma que el escenario de la otra carga falta', async () => {
      await abrirDesactualizada();
      await preguntarArchivar();
      expect(texto('.panel')).toContain('No se pudo comprobar si su escenario sigue guardado');
      expect(texto('.panel')).not.toContain('ya no está en la lista');
    });
  });

  describe('quitar', () => {
    const quitarLa = (n: number) =>
      [...pagina.querySelectorAll<HTMLButtonElement>('li.carga button')].filter(
        (b) => limpio(b) === 'Quitar…',
      )[n];
    const preguntar = async (n = 0) => {
      quitarLa(n).click();
      await vueltas();
    };

    it('la vigente: el periodo queda sin carga y la anterior no vuelve sola', async () => {
      await abrir(
        [escenario(A), escenario(B, { version: 7 })],
        [carga(2), carga(1, { vigente: false, escenarioId: B })],
      );
      await preguntar();
      const pregunta = texto('.panel');
      expect(pregunta).toContain('¿Quitar la carga de 2027-1, archivada el 21 de diciembre');
      expect(pregunta).toContain('2027-1 queda sin carga');
      expect(pregunta).toContain('no vuelve sola');
      expect(pregunta).toContain('su escenario, bbbbbb');
      expect(pregunta).toContain('Su escenario cambió después');
      expect(pregunta).not.toContain('ya no está en la lista');
      await pulsar('Sí, quitar la carga');
      const pedido = pide('DELETE', `${CARGAS}/2`);
      expect(pedido.request.params.toString()).toBe('confirmar=true');
      await responder(pedido, { carga: 2, periodo: '2027-1', eraVigente: true, anterior: 1 });
      await leer([escenario(A)], [carga(1, { vigente: false })]);
      expect(texto('.nota')).toBe('Carga quitada: 2027-1 quedó sin carga vigente.');
      expect(texto('app-cargas-archivadas')).toContain('Sin carga vigente: no sale en Consultas');
      await preguntar();
      expect(texto('.panel')).toContain('2027-1 ya está sin carga vigente, y sigue así');
    });

    it('avisa si el escenario de la anterior, o el de la propia, ya no está en la lista', async () => {
      await abrir(
        [escenario(A)],
        [carga(2, { escenarioId: BORRADO }), carga(1, { vigente: false, escenarioId: BORRADO })],
      );
      expect(pagina.querySelector(`main a[href*="${BORRADO}"]`)).toBeNull();
      await preguntar();
      expect(texto('.panel')).toContain('no podrás recuperar esa carga anterior');
      expect(texto('.panel')).toContain('si la quitas, no podrás archivarla de nuevo');
      await preguntar(1);
      expect(texto('.panel')).toContain('No es la vigente: la de 2027-1 no cambia');
    });

    it('el segundo clic de un doble clic no confirma', async () => {
      await abrir([escenario(A)], [carga(1)]);
      await preguntar();
      boton('Sí, quitar la carga').dispatchEvent(
        new MouseEvent('click', { bubbles: true, detail: 2 }),
      );
      await vueltas();
      http.expectNone(`${CARGAS}/1`);
    });

    it('sin la lista, no afirma que el escenario falta', async () => {
      await entrar('administrador');
      await ir('/escenarios');
      await fallar(pide('GET', ESCENARIOS), 500, 'sin_carpeta', 'Falta la carpeta.');
      await responder(pide('GET', CARGAS), { cargas: [carga(1)] });
      await preguntar();
      expect(texto('.panel')).toContain('No se pudo comprobar si el escenario de esta carga');
      expect(texto('.panel')).not.toContain('ya no está en la lista');
    });

    it.each([
      [404, 'carga_no_encontrada'],
      [500, 'accion_sin_registro'],
    ])('%i %s: el mensaje, recarga y no repite', async (status, codigo) => {
      await abrir([escenario(A)], [carga(1)]);
      await preguntar();
      await pulsar('Sí, quitar la carga');
      await fallar(pide('DELETE', `${CARGAS}/1`), status, codigo, 'El mensaje.');
      await leer([escenario(A)]);
      expect(texto('.nota')).toBe('El mensaje.');
    });
  });

  describe('quién hizo qué', () => {
    const abrirla = async () => {
      pagina.querySelector('details')!.open = true;
      await vueltas();
    };
    const ACCION = {
      fecha: '2026-12-24T15:10:00+00:00',
      persona: 'otra@ejemplo.invalid',
      accion: 'archivar',
      escenarioId: A,
      version: 4,
      carga: 1,
      periodo: '2027-1',
    };

    it('se pide al abrirla', async () => {
      await abrir([escenario(A)]);
      await abrirla();
      await responder(pide('GET', ACCIONES), { acciones: [ACCION] });
      expect(texto('app-acciones-hechas')).toContain(
        'otra@ejemplo.invalid archivó el escenario aaaaaa para 2027-1',
      );
    });

    it('una acción que la pantalla no conoce sale con su nombre y su periodo', async () => {
      await abrir([escenario(A)]);
      await abrirla();
      const otra = { ...ACCION, accion: 'quitar_alumnos', escenarioId: null };
      await responder(pide('GET', ACCIONES), { acciones: [otra] });
      expect(texto('app-acciones-hechas')).toContain(
        'otra@ejemplo.invalid quitar_alumnos · 2027-1',
      );
    });

    it('si la cuenta pasa a lector, no quedan personas, cargas ni acciones', async () => {
      await abrir([escenario(A)], [carga(1)]);
      await abrirla();
      await responder(pide('GET', ACCIONES), { acciones: [ACCION] });
      await entrar('lector', { correo: 'administrador@ejemplo.invalid' });
      await responder(pide('GET', ESCENARIOS), { escenarios: [escenario(A)], ilegibles: 0 });
      expect(url()).toBe('/escenarios');
      expect(texto()).not.toContain('otra@ejemplo.invalid');
      expect(texto()).not.toContain('Cargas archivadas');
      expect([...pagina.querySelectorAll('main button')].map(limpio)).toEqual(['Actualizar']);
    });
  });

  describe('otra persona entra con la pantalla abierta', () => {
    it('el campo es otro y está cerrado; lo que respondan a la anterior no se muestra', async () => {
      await abrir([escenario(A)]);
      await pulsar('Archivar: escenario aaaaaa');
      await escribir('2027-1');
      const anterior = campo()!;
      await entrar('administrador', { correo: 'otra@ejemplo.invalid' });
      expect(anterior.isConnected).toBe(false);
      expect(campo()).toBeNull();
      await leer([escenario(A)]);
      await pulsar('Archivar: escenario aaaaaa');
      expect(campo()).not.toBe(anterior);
      expect(campo()!.value).toBe('');
    });

    it('la respuesta de una acción de la anterior se descarta', async () => {
      await abrir([escenario(A)]);
      await preguntarArchivar();
      await pulsar('Sí, archivar');
      const pedido = pide('POST', CARGAS);
      await entrar('administrador', { correo: 'otra@ejemplo.invalid' });
      await leer([escenario(A)]);
      await responder(pedido, {
        carga: 1,
        periodo: '2027-1',
        reemplaza: null,
        conPrediccion: true,
      });
      expect(texto()).not.toContain('Archivado para');
    });
  });

  describe('un escenario que ya no existe', () => {
    it('desde otra pantalla: lo olvida y llega a la lista con el aviso', async () => {
      await entrar('lector');
      await ir('/inicio');
      recordar(A);
      http.match((p) => p.url.startsWith(`${ESCENARIOS}/${A}`));
      await ir(`/profesores?escenario=${A}`);
      expect(guardado()).toBe(A);
      http
        .match((p) => p.url.startsWith(`${ESCENARIOS}/${A}`))
        .forEach((p) => {
          if (!p.cancelled)
            p.flush(
              { codigo: 'escenario_no_encontrado', mensaje: 'x' },
              { status: 404, statusText: 'x' },
            );
        });
      await vueltas();
      expect(url()).toBe('/escenarios');
      expect(guardado()).toBeNull();
      await responder(pide('GET', ESCENARIOS), { escenarios: [], ilegibles: 0 });
      expect(texto()).toContain('Ese escenario ya no existe.');
      TestBed.inject(Location).back();
      await vueltas();
      // «Atrás» no devuelve al borrado. Se mira la dirección: aquí el router no escucha al navegador.
      expect(TestBed.inject(Location).path()).toBe('/inicio');
    });

    it('desde Inicio, con el último en lugar de la dirección', async () => {
      await entrar('lector');
      recordar(A);
      await ir('/inicio');
      const pedidos = http.match((p) => p.url.startsWith(`${ESCENARIOS}/${A}`));
      expect(pedidos).toHaveLength(2);
      await fallar(pedidos[0], 404, 'escenario_no_encontrado');
      expect(url()).toBe('/escenarios');
      await responder(pide('GET', ESCENARIOS), { escenarios: [], ilegibles: 0 });
    });

    it('también si se pedía un archivo: el error llega como Blob', async () => {
      await entrar('lector');
      await ir(`/inicio?escenario=${A}`);
      http.match((p) => p.url.startsWith(`${ESCENARIOS}/${A}`));
      const exportar = `${ESCENARIOS}/${A}/exportar`;
      TestBed.inject(HttpClient)
        .post(exportar, {}, { responseType: 'blob' })
        .subscribe({ error: () => undefined });
      const cuerpo = new Blob(['{"codigo":"escenario_no_encontrado","mensaje":"x"}']);
      pide('POST', exportar).flush(cuerpo, { status: 404, statusText: 'x' });
      await vueltas();
      expect(url()).toBe('/escenarios');
      await responder(pide('GET', ESCENARIOS), { escenarios: [], ilegibles: 0 });
    });

    it('un 404 atrasado de otro escenario no saca a nadie de donde está', async () => {
      await entrar('lector');
      await ir(`/inicio?escenario=${B}`);
      const deB = http.match((p) => p.url.startsWith(`${ESCENARIOS}/${B}`));
      TestBed.inject(EscenarioService).vigencia(A).subscribe();
      await fallar(pide('GET', `${ESCENARIOS}/${A}/vigencia`), 404, 'escenario_no_encontrado');
      expect(url()).toBe(`/inicio?escenario=${B}`);
      expect(deB.every((p) => !p.cancelled)).toBe(true);
    });
  });
});
