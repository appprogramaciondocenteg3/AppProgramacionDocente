import { registerLocaleData } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { routes } from '../../../app.routes';
import { Asignatura, Entrada, Escenario } from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { ESPERA_CHOQUES } from './horario-page';
import { conCuenta } from '../../../shared/pruebas/cuenta';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados. El lunes 1 - 2 tiene cinco clases: tres del semestre 1 y dos del 2.
const entrada = (paralelo: string, columna: number, datos: Partial<Entrada> = {}): Entrada => ({
  paralelo,
  bloque: 0,
  actividad: 'CATEDRA',
  profesor: '',
  sala: `SALA ${columna}`,
  fila: 2,
  columna,
  replica: false,
  columnaReal: null,
  est: null,
  salaVisible: `SALA ${columna}`,
  pideA3: false,
  profesores: [],
  texto: paralelo,
  ...datos,
});
const asignatura = (sigla: string, nombre: string, semestre: string): Asignatura => ({
  asignatura: sigla,
  nombre,
  semestre,
  carreras: ['ICI'],
  tipo: 'NORMAL',
});
const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 1,
  catalogo: {
    entradas: [
      entrada('EEE5005-01', 5, { profesores: ['EVA LUNA', 'ANA PEREZ'] }),
      entrada('AAA1001-01', 1, { profesores: ['ANA PEREZ'] }),
      entrada('BBB2002-01', 2, { pideA3: true, salaVisible: 'A3★' }),
      entrada('CCC3003-01', 3, { actividad: 'AYUDANTIA' }),
      entrada('DDD4004-01', 4),
      entrada('AAA1001-01', 1, { fila: 10, bloque: 8 }),
      entrada('EEE5005-01', 5, { fila: 10, bloque: 8 }),
    ],
    excluidas: [],
    cursoParalelos: {
      AAA1001: ['AAA1001-01'],
      BBB2002: ['BBB2002-01'],
      CCC3003: ['CCC3003-01'],
      DDD4004: ['DDD4004-01'],
      EEE5005: ['EEE5005-01'],
    },
  },
  asignaturas: [
    asignatura('AAA1001', 'Álgebra Inventada', '2'),
    asignatura('BBB2002', 'Base Inventada', '2'),
    asignatura('CCC3003', 'Cálculo Inventado', '1'),
    asignatura('DDD4004', 'Datos Inventados', '1'),
    asignatura('EEE5005', 'Economía Inventada', '1'),
  ],
  profesores: [],
  bloquesProtegidos: [],
  salas: [1, 2, 3, 4, 5].map((columna) => ({
    columna: columna + 1,
    nombre: `SALA ${columna}`,
    nombreVisible: `SALA ${columna}`,
    capacidad: columna === 3 ? null : columna * 10,
    pool: false,
    genesis: false,
    replicaDe: null,
  })),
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

describe('Las vistas de la semana y los paneles', () => {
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
    http.match((r) => /\/(vigencia|ediciones|diagnosticos|candidatos|profesores)$/.test(r.url));
    http.verify();
    vi.useRealTimers();
  });

  const limpio = (e: Element | null | undefined) => e?.textContent!.replace(/\s+/g, ' ').trim();
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === nombre)!;
  const pulsar = (elemento: HTMLElement) => {
    elemento.click();
    harness.detectChanges();
  };
  const esc = () => {
    (document.activeElement ?? document.body).dispatchEvent(
      new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }),
    );
    harness.detectChanges();
  };
  const celda = (dia = 0, bloque = 0) =>
    pagina.querySelectorAll('app-semana tbody tr')[bloque].querySelectorAll('td')[dia];
  const enElBloque = () => [...celda().querySelectorAll('.clase b')].map(limpio);
  const clase = (fila: number, columna: number) =>
    pagina.querySelector<HTMLElement>(`[data-celda="${fila}-${columna}"]`)!;
  const mas = () => celda().querySelector<HTMLElement>('.mas')!;
  const detallada = () => pagina.querySelector('table')!.classList.contains('detallada');
  const detalle = () => limpio(pagina.querySelector('app-detalle-clase h2'));
  /** Qué rodea a la semana, según las clases que leen los estilos. */
  const alrededor = () => {
    const { classList } = pagina.querySelector('.tablero')!;
    return {
      lista: !classList.contains('sin-lista'),
      panel: !classList.contains('sin-panel'),
      ampliada: pagina.querySelector('.primera')!.classList.contains('ampliada'),
    };
  };

  async function abrir(cambios: Partial<Escenario> = {}) {
    harness = await RouterTestingHarness.create('/horario?escenario=abc123');
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina); // sin esto no hay foco
    http.expectOne(`${API}/abc123`).flush({ ...ESCENARIO, ...cambios });
    harness.detectChanges();
  }
  async function abrirConTodas(cambios: Partial<Escenario> = {}) {
    await abrir(cambios);
    pulsar(boton('Todas'));
  }

  describe('Compacta y Detallada', () => {
    it('parte en Compacta, y la elección se conserva al filtrar, al recargar y en otro escenario', async () => {
      await abrir();
      expect(detallada()).toBe(false);
      expect(boton('Compacta').getAttribute('aria-pressed')).toBe('true');
      pulsar(boton('Detallada'));
      expect(detallada()).toBe(true);
      expect(boton('Compacta').getAttribute('aria-pressed')).toBe('false');
      expect(boton('Detallada').getAttribute('aria-pressed')).toBe('true');

      pulsar(boton('Todas'));
      expect(detallada()).toBe(true);

      vi.advanceTimersByTime(ESPERA_CHOQUES);
      const otra = { version: 9, replicas: null, bloques: [] };
      http.expectOne(`${API}/abc123/choques`).flush(otra);
      harness.detectChanges();
      pulsar(boton('Cargar de nuevo'));
      http.expectOne(`${API}/abc123`).flush({ ...ESCENARIO, version: 9 });
      harness.detectChanges();
      expect(detallada()).toBe(true);

      await harness.navigateByUrl('/horario?escenario=otro');
      http.expectOne(`${API}/otro`).flush({ ...ESCENARIO, escenarioId: 'otro' });
      harness.detectChanges();
      expect(detallada()).toBe(true);
      pulsar(boton('Compacta'));
      expect(detallada()).toBe(false);
    });

    it('cada clase dice su nombre y quién la dicta; la ficha agrega actividad y capacidad', async () => {
      await abrirConTodas();
      pulsar(boton('Detallada'));
      const ficha = (columna: number) =>
        [...clase(2, columna).querySelector('.ficha')!.children].map(limpio);
      expect(ficha(1)).toEqual([
        'Álgebra Inventada',
        'Cátedra · ANA PEREZ',
        'SALA 1 · capacidad 10',
      ]);
      expect(ficha(5)[1]).toBe('Cátedra · EVA LUNA, ANA PEREZ');
      // Pide A3: la capacidad de su sala de la planilla no es la suya.
      expect(ficha(2)).toEqual(['Base Inventada', 'Cátedra', 'A3★']);
      // Sin profesor ni capacidad en la planilla, no dice nada de eso.
      expect(ficha(3)).toEqual(['Cálculo Inventado', 'Ayudantía', 'SALA 3']);
    });

    it('lo que repite la ficha no lo lee el lector de pantalla', async () => {
      await abrirConTodas();
      const copia = clase(2, 1).cloneNode(true) as HTMLElement;
      copia.querySelectorAll('[aria-hidden]').forEach((e) => e.remove());
      expect(limpio(copia)).toBe('AAA1001-01 cát SALA 1 Álgebra Inventada ANA PEREZ');
    });

    it('muestra como texto el HTML que venga en el nombre, el profesor y la sala', async () => {
      const [primera, ...otras] = ESCENARIO.asignaturas;
      await abrirConTodas({
        asignaturas: [{ ...primera, nombre: HTML }, ...otras],
        catalogo: {
          ...ESCENARIO.catalogo,
          entradas: [entrada('AAA1001-01', 1, { profesores: [HTML], salaVisible: HTML })],
        },
      });
      pulsar(boton('Detallada'));
      expect(limpio(clase(2, 1).querySelector('.nombre'))).toBe(HTML);
      expect(limpio(clase(2, 1).querySelector('.profesor'))).toContain(HTML);
      expect(pagina.querySelector('img')).toBeNull();
    });

    it('cambiar de vista, plegar, ampliar o abrir un bloque no vuelve a pedir los choques', async () => {
      await abrirConTodas();
      vi.advanceTimersByTime(ESPERA_CHOQUES);
      http.expectOne(`${API}/abc123/choques`).flush({ version: 1, replicas: null, bloques: [] });
      harness.detectChanges();
      pulsar(mas());
      for (const b of ['Detallada', 'Compacta', 'Filtros', 'Panel', 'Ampliar la semana']) {
        pulsar(boton(b));
      }
      vi.advanceTimersByTime(ESPERA_CHOQUES * 2);
      http.expectNone(`${API}/abc123/choques`);
    });
  });

  describe('«+N más»', () => {
    it('con tres clases no sale', async () => {
      await abrir();
      expect(enElBloque()).toEqual(['CCC3003-01', 'DDD4004-01', 'EEE5005-01']);
      expect(mas()).toBeNull();
    });

    it('con cinco muestra tres; al abrirlo, el foco pasa a la cuarta', async () => {
      await abrirConTodas();
      expect(enElBloque()).toEqual(['AAA1001-01', 'BBB2002-01', 'CCC3003-01']);
      expect(limpio(mas())).toBe('+2 más clases de Lunes 1 - 2');
      expect(mas().getAttribute('aria-expanded')).toBe('false');

      pulsar(mas());
      expect(enElBloque().length).toBe(5);
      expect(limpio(mas())).toBe('Ver menos clases de Lunes 1 - 2');
      expect(mas().getAttribute('aria-expanded')).toBe('true');
      expect(document.activeElement).toBe(clase(2, 4));

      mas().focus();
      pulsar(mas());
      expect(enElBloque().length).toBe(3);
      expect(document.activeElement).toBe(mas());
    });

    it('en Detallada se ven todas, sin botón', async () => {
      await abrirConTodas();
      pulsar(boton('Detallada'));
      expect(enElBloque().length).toBe(5);
      expect(mas()).toBeNull();
    });

    it('los botones de día cuentan también las escondidas', async () => {
      await abrirConTodas();
      expect(pagina.querySelector('.dias button')!.getAttribute('aria-label')).toBe(
        'Lunes, 5 clases',
      );
    });

    it('si la clase elegida queda escondida al marcar otras, su bloque se abre', async () => {
      await abrir();
      pulsar(clase(2, 5));
      pulsar(boton('Todas'));
      expect(enElBloque()).toContain('EEE5005-01');
      pulsar(boton('Cerrar'));
      expect(document.activeElement).toBe(clase(2, 5));
    });

    it('si la clase elegida quedó tras «Ver menos», al cerrar el detalle el foco va a «+N más»', async () => {
      await abrirConTodas();
      pulsar(mas());
      pulsar(clase(2, 5));
      pulsar(mas());
      expect(enElBloque()).not.toContain('EEE5005-01');
      boton('Cerrar').focus();
      pulsar(boton('Cerrar'));
      expect(document.activeElement).toBe(mas());
    });

    it('elegir una de las que se ven no abre su bloque', async () => {
      await abrirConTodas();
      pulsar(clase(2, 1));
      expect(enElBloque().length).toBe(3);
    });
  });

  describe('la ficha rápida', () => {
    it('se abre hacia arriba si abajo no cabe', async () => {
      await abrir();
      const tabla = pagina.querySelector('table')!;
      const en = (top: number) => {
        clase(2, 5).getBoundingClientRect = () => ({ top }) as DOMRect;
        clase(2, 5).dispatchEvent(new Event('pointerover', { bubbles: true }));
        harness.detectChanges();
        return tabla.classList.contains('ficha-arriba');
      };
      expect(en(innerHeight - 40)).toBe(true);
      expect(en(100)).toBe(false);
    });
  });

  describe('los paneles y «Ampliar»', () => {
    it('cada panel se pliega y se vuelve a abrir', async () => {
      await abrir();
      expect(alrededor()).toEqual({ lista: true, panel: true, ampliada: false });
      pulsar(boton('Filtros'));
      expect(alrededor()).toEqual({ lista: false, panel: true, ampliada: false });
      expect(boton('Filtros').getAttribute('aria-expanded')).toBe('false');
      pulsar(boton('Panel'));
      expect(alrededor()).toEqual({ lista: false, panel: false, ampliada: false });
      expect(boton('Panel').getAttribute('aria-expanded')).toBe('false');
      pulsar(boton('Filtros'));
      pulsar(boton('Panel'));
      expect(alrededor()).toEqual({ lista: true, panel: true, ampliada: false });
      for (const b of ['Filtros', 'Panel']) {
        expect(pagina.querySelector('#' + boton(b).getAttribute('aria-controls'))).not.toBeNull();
      }
    });

    it.each([
      [1280, 'none', 'flex'],
      [1279, 'block', 'none'],
    ])('a %i px, plegada: detalle %s y botones %s', async (px, panel, botones) => {
      await abrir();
      pulsar(clase(2, 5)); // bajo 1280 px el detalle sale solo con una clase elegida
      pulsar(boton('Panel'));
      const marco = document.createElement('iframe');
      marco.style.cssText = `width: ${px}px; border: 0`;
      document.body.append(marco);
      const { head, body, defaultView } = marco.contentDocument!;
      head.append(...[...document.head.querySelectorAll('style')].map((e) => e.cloneNode(true)));
      body.append(pagina.cloneNode(true));
      const display = (selector: string) =>
        defaultView!.getComputedStyle(body.querySelector(selector)!).display;
      expect(display('#panel-derecho')).toBe(panel);
      expect(display('.mini')).toBe(botones);
      marco.remove();
    });

    it('«Ampliar» deja solo la semana; el mismo botón lo deshace y los paneles quedan como estaban', async () => {
      await abrir();
      pulsar(boton('Filtros'));
      pulsar(boton('Ampliar la semana'));
      expect(alrededor()).toEqual({ lista: false, panel: false, ampliada: true });
      expect(boton('Filtros')).toBeUndefined();
      expect(boton('Panel')).toBeUndefined();
      pulsar(boton('Salir de la semana ampliada'));
      expect(alrededor()).toEqual({ lista: false, panel: true, ampliada: false });
    });

    it('Esc sale primero de «Ampliar» y después cierra el detalle', async () => {
      await abrir();
      pulsar(clase(2, 5));
      pulsar(boton('Ampliar la semana'));
      expect(alrededor()).toEqual({ lista: false, panel: false, ampliada: true });
      esc();
      expect(alrededor()).toEqual({ lista: true, panel: true, ampliada: false });
      expect(detalle()).toBe('EEE5005-01');
      esc();
      expect(detalle()).toBeUndefined();
    });

    it('si al recargar falla, la cabecera vuelve: sin la semana no está el botón «Salir»', async () => {
      await abrir();
      pulsar(boton('Ampliar la semana'));
      vi.advanceTimersByTime(ESPERA_CHOQUES);
      const otra = { version: 9, replicas: null, bloques: [] };
      http.expectOne(`${API}/abc123/choques`).flush(otra);
      harness.detectChanges();
      pulsar(boton('Cargar de nuevo'));
      http.expectOne(`${API}/abc123`).flush(null, { status: 500, statusText: 'Error' });
      harness.detectChanges();
      expect(pagina.querySelector('.primera')!.classList).not.toContain('ampliada');
    });

    it('elegir una clase muestra su detalle aunque el panel esté plegado o la semana, ampliada', async () => {
      await abrir();
      pulsar(boton('Panel'));
      pulsar(clase(2, 5));
      expect(alrededor().panel).toBe(true);
      expect(document.activeElement).toBe(pagina.querySelector('app-detalle-clase h2'));

      // También al pulsar de nuevo la misma.
      pulsar(boton('Ampliar la semana'));
      pulsar(clase(2, 5));
      expect(alrededor()).toEqual({ lista: true, panel: true, ampliada: false });
      expect(document.activeElement).toBe(pagina.querySelector('app-detalle-clase h2'));
    });
  });
});
