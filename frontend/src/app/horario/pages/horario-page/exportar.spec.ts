import { registerLocaleData } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { API_URL } from '../../../shared/api-url';
import { routes } from '../../../app.routes';
import { Entrada, Escenario, Exportables } from '../../../escenario/interfaces/escenario';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios/abc123';

const clase = (paralelo: string, columna: number): Entrada => ({
  paralelo,
  bloque: 0,
  actividad: 'CATEDRA',
  profesor: 'EVA LUNA',
  profesores: ['EVA LUNA'],
  sala: 'LAB 1',
  salaVisible: 'LAB 1',
  pideA3: false,
  texto: '',
  fila: 2,
  columna,
  replica: false,
  columnaReal: null,
  est: null,
});

const asignatura = (id: string, semestre: string) => ({
  asignatura: id,
  nombre: id,
  semestre,
  carreras: [],
  tipo: '',
});

// Dos pendientes y un solo paso de deshacer, como al agregar a un paralelo sin clases.
const ESCENARIO = {
  escenarioId: 'abc123',
  version: 7,
  catalogo: {
    entradas: [clase('AAA1001-01', 3), clase('BBB2002-01', 8)],
    excluidas: [],
    cursoParalelos: { AAA1001: ['AAA1001-01'], BBB2002: ['BBB2002-01'] },
  },
  salas: [
    {
      columna: 4,
      nombre: 'LAB 1',
      nombreVisible: 'LAB 1',
      capacidad: null,
      pool: false,
      genesis: false,
      replicaDe: null,
    },
  ],
  asignaturas: [asignatura('AAA1001', '1'), asignatura('BBB2002', '2')],
  profesores: [],
  bloquesProtegidos: [],
  avisos: [],
  informe: { errores: [], avisos: [], hojas: [], hojasNoLeidas: [] },
  fotografia: null,
  edicion: { pendientes: [{ texto: 'Primero' }, { texto: 'Segundo' }], porDeshacer: 1 },
} as unknown as Escenario;

const tabla = (id: string, hoja: string, motivo: string | null = null) => ({
  tabla: id,
  hoja,
  disponible: !motivo,
  motivo,
});
const EXPORTABLES: Exportables = {
  escenarioId: 'abc123',
  version: 7,
  tablas: [
    tabla('celdas', 'Celdas cambiadas'),
    tabla('estimacion', 'Estimación', 'Falta la fotografía.'),
    tabla('horarios', 'Horarios'),
    tabla('semana', 'Semana'),
    tabla('nueva', 'Una hoja nueva'),
  ],
  cambios: { celdas: 4, marcasA3: 1, excepciones: 0 },
};

describe('HorarioPage: exportar', () => {
  let http: HttpTestingController;
  let harness: RouterTestingHarness;
  let pagina: HTMLElement;
  let descargas: string[];
  // jsdom no implementa los métodos de <dialog> ni las URL de un Blob.
  const { showModal, close } = HTMLDialogElement.prototype;
  const { createObjectURL, revokeObjectURL } = URL;

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    HTMLDialogElement.prototype.showModal = vi.fn();
    HTMLDialogElement.prototype.close = vi.fn();
    URL.createObjectURL = vi.fn(() => 'blob:x');
    URL.revokeObjectURL = vi.fn();
    descargas = [];
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
      this: HTMLAnchorElement,
    ) {
      descargas.push(this.download);
    });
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
    http.match((r) => /\/(vigencia|ediciones|diagnosticos|candidatos|profesores)$/.test(r.url));
    http.verify();
    Object.assign(HTMLDialogElement.prototype, { showModal, close });
    Object.assign(URL, { createObjectURL, revokeObjectURL });
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  const texto = (selector: string) =>
    pagina.querySelector(selector)?.textContent!.replace(/\s+/g, ' ').trim() ?? '';
  const boton = (nombre: string, donde = '') =>
    [...pagina.querySelectorAll<HTMLButtonElement>(`${donde} button`)].find((b) =>
      (b.getAttribute('aria-label') ?? b.textContent!).includes(nombre),
    )!;
  const fila = (hoja: string) =>
    [...pagina.querySelectorAll('dialog li')].find(
      (f) => f.querySelector('b')!.textContent === hoja,
    )!;
  const casilla = (e: Element) => e.querySelector<HTMLInputElement>('input')!;
  const pulsar = (e: HTMLElement) => {
    e.click();
    harness.detectChanges();
  };

  async function abrir(direccion = '', cambios: Partial<Escenario> = {}) {
    harness = await RouterTestingHarness.create(`/horario?escenario=abc123${direccion}`);
    harness.detectChanges();
    http.expectOne(API).flush({ ...ESCENARIO, ...cambios });
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
  }

  async function abrirDialogo(cambios: Partial<Exportables> = {}) {
    pulsar(boton('Exportar', '.acciones'));
    http.expectOne(`${API}/exportar`).flush({ ...EXPORTABLES, ...cambios });
    harness.detectChanges();
  }

  const entregar = (nombre: string) => {
    http.expectOne({ method: 'POST', url: `${API}/exportar` }).flush(new Blob(['x']), {
      headers: { 'Content-Disposition': `attachment; filename="${nombre}"` },
    });
    harness.detectChanges();
  };

  it('la franja cuenta los pasos de deshacer, no los pendientes', async () => {
    await abrir();
    expect(texto('.acciones small')).toBe('1 cambio aplicado');
    expect(pagina.textContent).not.toContain('Guardar');
  });

  it('sin cambios lo dice, y se puede exportar igual', async () => {
    await abrir('', { edicion: { pendientes: [], porDeshacer: 0 } });
    expect(texto('.acciones small')).toBe('Sin cambios');
    expect(boton('Exportar').getAttribute('aria-disabled')).toBeNull();
  });

  it('ofrece las tablas de la API, también una que no conoce, con el motivo de la bloqueada', async () => {
    await abrir();
    await abrirDialogo();
    expect(texto('dialog')).toContain('4 celdas cambiadas, 1 marca A3 y 0 excepciones');
    expect(casilla(fila('Estimación')).disabled).toBe(true);
    expect(fila('Estimación').textContent).toContain('Falta la fotografía.');
    expect(fila('Estimación').querySelector('button')).toBeNull();
    expect(casilla(fila('Una hoja nueva')).checked).toBe(true);
    expect(boton('Descargar Excel').textContent).toContain('4 hojas');
  });

  it('baja el Excel con las tablas marcadas y lo marcado en la lista', async () => {
    await abrir();
    await abrirDialogo();
    expect(fila('Horarios').textContent).toContain('lo marcado en la lista: 1 asignatura');
    pulsar(casilla(fila('Una hoja nueva')));
    const lab = [...pagina.querySelectorAll('dialog .campos label')].find((l) =>
      l.textContent!.includes('Laboratorio'),
    )!;
    expect(casilla(lab).checked).toBe(false);
    pulsar(casilla(lab));
    pulsar(boton('Descargar Excel'));
    pulsar(boton('Descargar Excel')); // mientras baja no se pide otra vez
    // expectOne: falla si salieron dos.
    const { body } = http.expectOne({ method: 'POST', url: `${API}/exportar` }).request;
    expect(body).toEqual({
      tablas: ['celdas', 'horarios', 'semana'],
      formato: 'xlsx',
      seleccion: { asignaturas: ['AAA1001'], profesores: [], salas: [], campos: { LAB: true } },
    });
  });

  it('«CSV» baja solo esa tabla, con punto y coma y el nombre que da la API', async () => {
    await abrir();
    await abrirDialogo();
    pulsar(boton('CSV de Celdas cambiadas'));
    const pedido = http.expectOne({ method: 'POST', url: `${API}/exportar` });
    expect(pedido.request.body).toMatchObject({
      tablas: ['celdas'],
      formato: 'csv',
      separador: ';',
    });
    pedido.flush(new Blob(['x']), {
      headers: { 'Content-Disposition': 'attachment; filename="escenario-v7-celdas.csv"' },
    });
    harness.detectChanges();
    expect(descargas).toEqual(['escenario-v7-celdas.csv']);
    expect(texto('footer')).toContain('Se descargó escenario-v7-celdas.csv.');
    expect(texto('.acciones small')).toBe('1 cambio aplicado');
  });

  it('muestra el mensaje de la API aunque el error llegue como archivo', async () => {
    await abrir();
    await abrirDialogo();
    pulsar(boton('Descargar Excel'));
    const error = { codigo: 'fotografia_desactualizada', mensaje: 'Regenera la fotografía.' };
    http
      .expectOne({ method: 'POST', url: `${API}/exportar` })
      .flush(new Blob([JSON.stringify(error)]), { status: 409, statusText: 'Conflict' });
    await vi.waitFor(() => {
      harness.detectChanges();
      expect(texto('footer')).toContain('No se pudo exportar. Regenera la fotografía.');
    });
    expect(descargas).toEqual([]);
    expect(boton('Descargar Excel').getAttribute('aria-disabled')).toBeNull();
  });

  it('sin nada marcado, Horarios y Semana se bloquean y no van', async () => {
    await abrir();
    pulsar(boton('Ninguna', 'app-lista-lateral'));
    await abrirDialogo();
    for (const hoja of ['Horarios', 'Semana']) {
      expect(casilla(fila(hoja)).disabled).toBe(true);
      expect(fila(hoja).textContent).toContain('Marca asignaturas, profesores o salas');
    }
    pulsar(boton('Descargar Excel'));
    const { body } = http.expectOne({ method: 'POST', url: `${API}/exportar` }).request;
    expect(body.tablas).toEqual(['celdas', 'nueva']);
  });

  it('con una combinación van también sus asignaturas, aunque no estén marcadas', async () => {
    await abrir('&combinacion=AAA1001-01,BBB2002-01');
    // Al abrir solo está marcado el semestre 1: BBB2002 es del 2.
    await abrirDialogo();
    expect(fila('Semana').textContent).toContain('Trae la combinación que se ve.');
    pulsar(boton('CSV de Semana'));
    const { body } = http.expectOne({ method: 'POST', url: `${API}/exportar` }).request;
    expect(body.seleccion).toMatchObject({
      asignaturas: ['AAA1001', 'BBB2002'],
      combinacion: ['AAA1001-01', 'BBB2002-01'],
    });
    http.match((r) => r.url === `${API}/diagnosticos/combinaciones`); // la barra de la combinación
  });

  it('con otra versión en el servidor no baja nada y ofrece cargar de nuevo', async () => {
    await abrir();
    await abrirDialogo({ version: 8 });
    expect(pagina.querySelectorAll('dialog li').length).toBe(0);
    pulsar(boton('Cargar de nuevo', 'dialog'));
    expect(pagina.querySelector('dialog')).toBeNull();
    http.expectOne(API);
  });

  it('si el horario cambió con el diálogo abierto, el archivo no se guarda', async () => {
    await abrir();
    await abrirDialogo();
    pulsar(boton('Descargar Excel'));
    entregar('escenario-v8.xlsx');
    expect(descargas).toEqual([]);
    expect(texto('dialog')).toContain('El horario cambió desde que lo abriste');
  });

  it('Ctrl + Z dentro del diálogo no deshace', async () => {
    await abrir();
    await abrirDialogo();
    const tecla = () =>
      new KeyboardEvent('keydown', { key: 'z', ctrlKey: true, bubbles: true, cancelable: true });
    boton('Cerrar', 'dialog').dispatchEvent(tecla());
    http.expectNone(`${API}/deshacer`);
    pagina.querySelector('h1')!.dispatchEvent(tecla()); // fuera sí: la prueba distingue
    http.expectOne(`${API}/deshacer`);
    harness.detectChanges();
    expect(boton('Exportar', '.acciones').getAttribute('aria-disabled')).toBe('true');
  });
});
