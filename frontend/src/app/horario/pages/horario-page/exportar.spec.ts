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
import { conCuenta } from '../../../shared/pruebas/cuenta';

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

const RESUMEN = {
  alumnos: 30,
  alumnosConChoque: 10,
  porcentajeConChoque: 33,
  choques: 12,
  ventanasPorAlumno: 2,
  desbalance: 1,
  choquesTop: [],
};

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
    expect(pagina.querySelector('dialog .falta')).toBeNull();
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
    // Horarios trae las asignaturas completas (R-EXP-01), no solo esos paralelos.
    expect(fila('Horarios').textContent).toContain(
      'todos los paralelos de las asignaturas de la combinación: 2 asignaturas',
    );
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

  it('si el horario cambió al bajar, el foco no se sale del diálogo', async () => {
    await abrir();
    await abrirDialogo();
    pagina.querySelector('dialog')!.setAttribute('open', ''); // showModal está simulado
    boton('Descargar Excel').focus();
    expect(document.activeElement).toBe(boton('Descargar Excel'));
    pulsar(boton('Descargar Excel'));
    entregar('escenario-v8.xlsx');
    expect(document.activeElement).toBe(pagina.querySelector('dialog'));
  });

  it('una respuesta que no es el archivo no se guarda como si lo fuera', async () => {
    await abrir();
    await abrirDialogo();
    pulsar(boton('Descargar Excel'));
    http
      .expectOne({ method: 'POST', url: `${API}/exportar` })
      .flush(new Blob(['<html>portal</html>'], { type: 'text/html' }));
    harness.detectChanges();
    expect(descargas).toEqual([]);
    expect(texto('footer')).toContain('No se pudo exportar. El servidor respondió algo');
  });

  it('sin conexión al bajar, lo dice y se puede reintentar', async () => {
    await abrir();
    await abrirDialogo();
    pulsar(boton('CSV de Celdas cambiadas'));
    http
      .expectOne({ method: 'POST', url: `${API}/exportar` })
      .error(new ProgressEvent('error'), { status: 0 });
    await vi.waitFor(() => {
      harness.detectChanges();
      expect(texto('footer')).toContain('No hay conexión con el servidor');
    });
    pulsar(boton('CSV de Celdas cambiadas'));
    entregar('escenario-v7-celdas.csv');
    expect(descargas).toEqual(['escenario-v7-celdas.csv']);
    expect(texto('footer')).not.toContain('No hay conexión');
  });

  it('cerrar el diálogo cancela la descarga', async () => {
    await abrir();
    await abrirDialogo();
    pulsar(boton('Descargar Excel'));
    const pedido = http.expectOne({ method: 'POST', url: `${API}/exportar` });
    pagina.querySelector('dialog')!.dispatchEvent(new Event('cancel', { cancelable: true })); // Esc
    harness.detectChanges();
    expect(pagina.querySelector('dialog')).toBeNull();
    expect(pedido.cancelled).toBe(true);
    expect(descargas).toEqual([]);
  });

  it('con un profesor y una sala marcados, van en el pedido y la columna Profesor parte marcada', async () => {
    const salas = [{ ...ESCENARIO.salas[0], columna: 9 }];
    const profesor = { sigla: 'E', nombre: 'EVA LUNA', bloques: [], tipo: 'Planta' };
    await abrir('', { salas, profesores: [profesor] } as unknown as Partial<Escenario>);
    const marcar = (pestana: string, nombre: string) => {
      pulsar(boton(pestana, 'app-lista-lateral .pestanas'));
      pulsar(
        casilla(
          [...pagina.querySelectorAll('app-lista-lateral label')].find((l) =>
            l.textContent!.includes(nombre),
          )!,
        ),
      );
    };
    pulsar(boton('Ninguna', 'app-lista-lateral'));
    marcar('Profesores', 'EVA LUNA');
    marcar('Salas', 'LAB 1');
    marcar('Salas', 'A3');
    await abrirDialogo();
    const columna = [...pagina.querySelectorAll('dialog .campos label')].find((l) =>
      l.textContent!.includes('Profesor'),
    )!;
    expect(casilla(columna).checked).toBe(true);
    pulsar(boton('CSV de Horarios'));
    const { body } = http.expectOne({ method: 'POST', url: `${API}/exportar` }).request;
    expect(body.seleccion).toEqual({
      asignaturas: [],
      profesores: ['EVA LUNA'],
      salas: [9, 'A3'],
      campos: {},
    });
  });

  it('en el modo mover no se abre', async () => {
    const fotografia = { resumen: RESUMEN, replicas: 20 } as unknown as Escenario['fotografia'];
    await abrir('&clase=AAA1001-01&bloque=0', { fotografia });
    expect(boton('Exportar', '.acciones').getAttribute('aria-disabled')).toBeNull();
    pulsar(boton('Mover esta clase'));
    expect(boton('Exportar', '.acciones').getAttribute('aria-disabled')).toBe('true');
    pulsar(boton('Exportar', '.acciones'));
    expect(pagina.querySelector('app-exportar')).toBeNull();
    http.match(() => true);
  });

  it('avisa que una disponibilidad aceptada no va en ningún archivo', async () => {
    const pendientes = [
      { texto: 'B disponible en Mi 7 - 8', tipo: 'disponibilidad' },
      { texto: 'Otro', tipo: 'a3' },
    ];
    await abrir('', { edicion: { pendientes, porDeshacer: 2 } });
    await abrirDialogo();
    expect(texto('dialog .falta')).toBe(
      'Una disponibilidad aceptada no va en ningún archivo: anótala en la planilla a mano.',
    );
  });

  it('mientras se genera la predicción no se abre', async () => {
    await abrir();
    pulsar(boton('Generar predicción'));
    expect(boton('Exportar', '.acciones').getAttribute('aria-disabled')).toBe('true');
    http.expectOne(`${API}/prediccion`);
  });

  it('tras cerrar el aviso de otra versión no se vuelve a abrir: hay que cargar de nuevo', async () => {
    await abrir();
    await abrirDialogo({ version: 8 });
    pulsar(boton('Cerrar', 'dialog'));
    expect(boton('Exportar', '.acciones').getAttribute('aria-disabled')).toBe('true');
    pulsar(boton('Exportar', '.acciones'));
    expect(pagina.querySelector('dialog')).toBeNull();
  });

  it('si falla la lista de tablas, «Reintentar» la pide otra vez', async () => {
    await abrir();
    pulsar(boton('Exportar', '.acciones'));
    http
      .expectOne(`${API}/exportar`)
      .flush({ codigo: 'x', mensaje: 'No se pudo leer.' }, { status: 500, statusText: 'Error' });
    harness.detectChanges();
    expect(texto('dialog')).toContain('No se pudo ver qué se puede exportar. No se pudo leer.');
    pulsar(boton('Reintentar', 'dialog'));
    http.expectOne(`${API}/exportar`).flush(EXPORTABLES);
    harness.detectChanges();
    expect(pagina.querySelectorAll('dialog li').length).toBe(5);
  });

  it('abrir el diálogo no corre la franja: su etiqueta no ocupa lugar', async () => {
    await abrir();
    await abrirDialogo();
    expect(getComputedStyle(pagina.querySelector('app-exportar')!).display).toBe('contents');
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
