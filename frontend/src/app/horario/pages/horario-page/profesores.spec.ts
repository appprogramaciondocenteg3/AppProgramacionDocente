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
  ActividadProfesor,
  Entrada,
  Escenario,
  OpcionesEdicion,
  ProfesoresEscenario,
  SalaMismoBloque,
} from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { conCuenta } from '../../../shared/pruebas/cuenta';

const API = 'https://api.ejemplo.test/escenarios/abc123';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados (specs/interfaz-profesores).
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
const OTRA = entrada('DDD4004-01', { bloque: 12, fila: 14, profesores: ['BETO'] });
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
    entradas: [
      CLASE,
      entrada('CCC3003-01', { bloque: 11, fila: 13, columna: 13, actividad: 'TALLER' }),
      OTRA,
      entrada('EEE5005-01', { bloque: 20, fila: 22, profesores: ['ZOE'] }),
    ],
    excluidas: [],
    cursoParalelos: {
      CCC3003: ['CCC3003-01'],
      DDD4004: ['DDD4004-01'],
      EEE5005: ['EEE5005-01'],
    },
  },
  asignaturas: ['CCC3003', 'DDD4004', 'EEE5005'].map((asignatura) => ({
    asignatura,
    nombre: `Nombre de ${asignatura}`,
    semestre: '3',
    carreras: ['ICI'],
    tipo: 'NORMAL',
  })),
  profesores: [
    { sigla: 'E', nombre: 'EVA LUNA', tipo: 'PLANTA', noPuede: [0, 1] },
    { sigla: 'B', nombre: 'BETO', tipo: 'AGREGADO', noPuede: [0] },
    { sigla: 'Z', nombre: 'ZOE', tipo: 'PLANTA', noPuede: [] },
  ],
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

const actividad = (
  paralelo: string,
  act: string,
  profesores: string[],
  origen: ActividadProfesor['origen'] = 'deducida',
): ActividadProfesor => ({ paralelo, actividad: act, profesores, origen });
const PROFESORES: ProfesoresEscenario = {
  escenarioId: 'abc123',
  version: 2,
  actividades: [
    actividad('CCC3003-01', 'CATEDRA', ['EVA LUNA']),
    actividad('CCC3003-01', 'TALLER', [HTML], 'hoja'),
    // Una ayudantía de la hoja: no ata al profesor y no se corrige (R-PRO-01).
    actividad('CCC3003-01', 'AYUDANTIA', ['ZOE'], 'hoja'),
    actividad('DDD4004-01', 'CATEDRA', ['BETO']),
  ],
  dudosos: [],
};

describe('Profesores en el horario', () => {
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
      /\/(vigencia|analisis|choques|diagnosticos|candidatos|ediciones)$/.test(r.url),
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
  const profesores = () => http.expectOne(`${API}/profesores`);
  const lineas = () => [...pagina.querySelectorAll('app-profesor-actividad li p')].map(limpio);
  const estado = () => texto('app-profesor-actividad [role=status]');
  const escribir = (valor: string) => {
    const campo = pagina.querySelector<HTMLInputElement>('app-profesor-actividad input')!;
    campo.value = valor;
    campo.dispatchEvent(new Event('input'));
    harness.detectChanges();
  };

  async function abrir(ruta = '/horario?escenario=abc123&clase=CCC3003-01', cambios = {}) {
    harness = await RouterTestingHarness.create(ruta);
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina);
    responder(http.expectOne(API), { ...ESCENARIO, ...cambios });
  }

  describe('el detalle de la clase', () => {
    it('dice quién dicta cada actividad y de dónde sale, sin la ayudantía', async () => {
      await abrir();
      expect(texto('app-profesor-actividad')).toContain('Buscando quién dicta cada actividad');
      const p = profesores();
      expect(p.request.method).toBe('GET');
      responder(p, PROFESORES);
      expect(texto('app-profesor-actividad h3')).toBe('Profesor por actividad');
      // Un nombre con HTML se ve como texto.
      expect(lineas()).toEqual([
        'Cátedra: EVA LUNA · deducido de la planilla',
        `Taller: ${HTML} · de la hoja ProfesoresPorActividad`,
      ]);
      expect(pagina.querySelector('app-profesor-actividad img')).toBeNull();
      // Es de todo el horario: al pasar a otra clase no se pide de nuevo.
      pulsar(pagina.querySelector('[data-celda="14-3"]')!);
      expect(lineas()).toEqual(['Cátedra: BETO · deducido de la planilla']);
      http.expectNone(`${API}/profesores`);
    });

    it('corrige el profesor de una actividad, lo dice y se deshace', async () => {
      await abrir();
      responder(profesores(), PROFESORES);
      pulsar(boton('Corregir el profesor de la cátedra'));
      const campo = pagina.querySelector<HTMLInputElement>('app-profesor-actividad input')!;
      expect(campo.value).toBe('EVA LUNA');
      expect(document.activeElement).toBe(campo);
      escribir(' EVA LUNA,  ana rojas , ');
      pulsar(boton('Guardar'));

      const p = http.expectOne(`${API}/cambios`);
      expect(p.request.body).toEqual({
        version: 2,
        cambio: {
          tipo: 'profesor',
          paralelo: 'CCC3003-01',
          actividad: 'CATEDRA',
          profesores: ['EVA LUNA', 'ana rojas'],
        },
      });
      expect(estado()).toContain('Aplicando la corrección');
      expect(bloqueado(boton('Guardar'))).toBe(true);

      const textoCambio = 'CCC3003-01 cátedra: EVA LUNA → EVA LUNA, ANA ROJAS';
      responder(p, {
        ...ESCENARIO,
        version: 3,
        catalogo: {
          ...ESCENARIO.catalogo,
          entradas: [
            { ...CLASE, profesores: ['EVA LUNA', 'ANA ROJAS'] },
            ...ESCENARIO.catalogo.entradas.slice(1),
          ],
        },
        edicion: { pendientes: [{ texto: textoCambio }], porDeshacer: 1 },
      });
      expect(estado()).toBe(`Aplicado: ${textoCambio}`);
      expect(pagina.querySelector('app-profesor-actividad input')).toBeNull();
      expect(texto('app-detalle-clase dl')).toContain('EVA LUNA, ANA ROJAS');
      // La versión nueva trae el origen nuevo.
      const corregido = {
        ...PROFESORES,
        version: 3,
        actividades: [
          actividad('CCC3003-01', 'CATEDRA', ['EVA LUNA', 'ANA ROJAS'], 'editada'),
          ...PROFESORES.actividades.slice(1),
        ],
      };
      responder(profesores(), corregido);
      expect(lineas()[0]).toBe('Cátedra: EVA LUNA, ANA ROJAS · corregido en la app');
      // Como tras las otras ediciones, el foco queda en el título del detalle, que sigue abierto.
      expect(document.activeElement).toBe(pagina.querySelector('app-detalle-clase h2'));

      pulsar(boton('Deshacer (1)'));
      const d = http.expectOne(`${API}/deshacer`);
      expect(d.request.body).toEqual({ version: 3 });
      responder(d, { ...ESCENARIO, version: 4 });
      expect(estado()).toBe('');
      // Mientras llega la lista nueva se ve la anterior, pero no se corrige sobre ella (P4).
      const corregir = boton('Corregir el profesor de la cátedra');
      expect(bloqueado(corregir)).toBe(true);
      expect(texto('app-profesor-actividad')).toContain('Leyendo quién dicta cada actividad…');
      pulsar(corregir);
      expect(pagina.querySelector('app-profesor-actividad form')).toBeNull();
      responder(profesores(), { ...PROFESORES, version: 4 });
      expect(bloqueado(boton('Corregir el profesor de la cátedra'))).toBe(false);
      expect(lineas()[0]).toBe('Cátedra: EVA LUNA · deducido de la planilla');
    });

    it('si la API no deja, muestra su mensaje y el campo sigue con lo escrito', async () => {
      await abrir();
      responder(profesores(), PROFESORES);
      pulsar(boton('Corregir el profesor de la cátedra'));
      escribir('BETO');
      pulsar(boton('Guardar'));
      const mensaje = 'BETO ya hace clases en Lu 1 - 2 (DDD4004-01).';
      fallar(http.expectOne(`${API}/cambios`), 422, 'ocupado', mensaje);
      expect(estado()).toBe(`No se pudo corregir. ${mensaje}`);
      expect(pagina.querySelector<HTMLInputElement>('app-profesor-actividad input')!.value).toBe(
        'BETO',
      );
      // Las otras ediciones no lo muestran como suyo.
      expect(texto('app-editar-clase [role=status]')).toBe('');
      // Cancelar lo cierra sin enviar nada, y el foco vuelve a «Corregir».
      pulsar(boton('Cancelar'));
      expect(pagina.querySelector('app-profesor-actividad form')).toBeNull();
      expect(document.activeElement).toBe(boton('Corregir el profesor de la cátedra'));
    });

    it('Esc cierra el campo y no el detalle', async () => {
      await abrir();
      responder(profesores(), PROFESORES);
      pulsar(boton('Corregir el profesor del taller'));
      const campo = pagina.querySelector('app-profesor-actividad input')!;
      campo.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      harness.detectChanges();
      expect(pagina.querySelector('app-profesor-actividad form')).toBeNull();
      expect(texto('app-detalle-clase h2')).toBe('CCC3003-01');
    });

    it('«Ver en la semana» marca al profesor y abre su pestaña de la lista', async () => {
      await abrir();
      responder(profesores(), PROFESORES);
      const ver = boton('Ver a EVA LUNA en la semana');
      pulsar(ver);
      expect(boton('Profesores').getAttribute('aria-pressed')).toBe('true');
      expect(texto('.vista')).toContain('EVA LUNA');
      // Bajo 1280 px la lista estaba plegada: se abre.
      expect(boton('Ocultar la lista').getAttribute('aria-expanded')).toBe('true');
      const eva = [
        ...pagina.querySelectorAll<HTMLInputElement>('app-lista-lateral label input'),
      ].find((i) => limpio(i.closest('label'))!.startsWith('EVA LUNA'))!;
      expect(eva.checked).toBe(true);
      // La hoja del detalle la taparía: se cierra, y el foco va a su casilla (revisión, R2).
      expect(pagina.querySelector('app-detalle-clase')).toBeNull();
      expect(document.activeElement).toBe(eva);
    });

    it('con una búsqueda que no lo nombra, se ve igual (está marcado) y recibe el foco (revisión, R2)', async () => {
      await abrir();
      responder(profesores(), PROFESORES);
      pulsar(boton('Elegir qué se ve'));
      pulsar(boton('Profesores'));
      const buscar = pagina.querySelector<HTMLInputElement>(
        'app-lista-lateral input[type=search]',
      )!;
      buscar.value = 'ANA';
      buscar.dispatchEvent(new Event('input'));
      harness.detectChanges();
      pulsar(boton('Ver a EVA LUNA en la semana'));
      harness.detectChanges();
      const eva = pagina.querySelector<HTMLInputElement>('app-lista-lateral input[data-profesor]')!;
      expect(limpio(eva.closest('label'))).toMatch(/^EVA LUNA/);
      expect(
        pagina.querySelector<HTMLInputElement>('app-lista-lateral input[type=search]')!.value,
      ).toBe('ANA');
      expect(document.activeElement).toBe(
        [
          ...pagina.querySelectorAll<HTMLInputElement>('app-lista-lateral input[data-profesor]'),
        ].find((i) => limpio(i.closest('label'))!.startsWith('EVA LUNA')),
      );
    });

    it('dos escrituras del mismo profesor dan un solo «Ver a …» (revisión, R4)', async () => {
      const taller = entrada('CCC3003-01', {
        bloque: 11,
        fila: 13,
        columna: 13,
        actividad: 'TALLER',
        profesores: ['Eva  Luna', 'ANA ROJAS'],
      });
      await abrir(undefined, {
        catalogo: {
          ...ESCENARIO.catalogo,
          entradas: [CLASE, taller, ...ESCENARIO.catalogo.entradas.slice(2)],
        },
      });
      responder(profesores(), PROFESORES);
      expect(
        [...pagina.querySelectorAll('app-detalle-clase .ver-profesores button')].map(limpio),
      ).toEqual(['Ver a EVA LUNA en la semana', 'Ver a ANA ROJAS en la semana']);
    });

    it('sin predicción no deja corregir y dice por qué', async () => {
      await abrir(undefined, { fotografia: null });
      responder(profesores(), PROFESORES);
      const corregir = boton('Corregir el profesor de la cátedra');
      expect(bloqueado(corregir)).toBe(true);
      expect(texto('app-profesor-actividad')).toContain(
        'Para editar una clase hace falta la predicción.',
      );
      pulsar(corregir);
      expect(pagina.querySelector('app-profesor-actividad form')).toBeNull();
    });

    it('si falla la lectura, lo dice y se reintenta', async () => {
      await abrir();
      fallar(profesores(), 500, 'x', 'Falló.');
      expect(texto('app-profesor-actividad')).toContain(
        'No se pudo leer quién dicta cada actividad. Falló.',
      );
      pulsar(pagina.querySelector('app-profesor-actividad button')!);
      responder(profesores(), PROFESORES);
      expect(lineas().length).toBe(2);
    });
  });

  it('quien no tiene sigla toma su tipo de `profesoresSinSigla` y entra en «Marcar planta»', async () => {
    await abrir('/horario?escenario=abc123', {
      catalogo: {
        ...ESCENARIO.catalogo,
        entradas: [
          ...ESCENARIO.catalogo.entradas,
          entrada('DDD4004-01', { bloque: 30, fila: 32, profesores: ['Zoé Nueva'] }),
        ],
      },
      // Cruza por nombre comparable, como `profesores[]`.
      profesoresSinSigla: [{ nombre: 'ZOE NUEVA', tipo: 'PLANTA' }],
    });
    pulsar(boton('Profesores'));
    const zoe = [...pagina.querySelectorAll('app-lista-lateral label')]
      .map(limpio)
      .find((l) => l!.startsWith('ZOÉ NUEVA'));
    // Sin sigla, pero con su etiqueta.
    expect(zoe).toMatch(/^ZOÉ NUEVA 1 clase.* Planta$/);
    pulsar(boton('Marcar planta (3)'));
    expect(texto('.vista')).toContain('ZOÉ NUEVA');
  });

  describe('la pestaña Profesores', () => {
    const celda = (bloque: number) =>
      pagina.querySelector(`[data-salas="${bloque}"]`)!.closest('td')!;
    const nombres = () =>
      [...pagina.querySelectorAll('app-lista-lateral label')].map((l) =>
        limpio(l.querySelector('span')),
      );

    beforeEach(async () => {
      await abrir('/horario?escenario=abc123');
      pulsar(boton('Profesores'));
    });

    it('lista a cada uno con su tipo, y «Marcar planta» suma los de planta', () => {
      expect([...pagina.querySelectorAll('app-lista-lateral label')].map(limpio)).toEqual([
        'BETO 1 clase · B Agregado',
        'EVA LUNA 1 clase · E Planta',
        'ZOE 1 clase · Z Planta',
      ]);
      pulsar(boton('Marcar agregados (1)'));
      pulsar(boton('Marcar planta (2)'));
      expect(limpio(boton('Desmarcar todos (3)'))).toBe('Desmarcar todos (3)');
      expect(texto('.vista')).toContain('clases de BETO, EVA LUNA, ZOE');
    });

    it('raya fuerte donde no puede ninguno, suave donde no pueden algunos', () => {
      expect(celda(0).classList).not.toContain('no-puede');
      pulsar(pagina.querySelectorAll('app-lista-lateral input[type=checkbox]')[1]); // EVA
      expect(celda(0).classList).toContain('no-puede');
      expect(celda(1).classList).toContain('no-puede');
      expect(celda(2).classList).not.toContain('no-puede');
      expect(texto('.vista')).toContain('rayado donde no pueden');
      // Con un solo marcado no se repite quién: solo para el lector.
      expect(texto(`td:has([data-salas="0"]) .no-pueden`)).toBe(
        'El profesor marcado no puede en este bloque.',
      );

      pulsar(pagina.querySelectorAll('app-lista-lateral input[type=checkbox]')[0]); // BETO
      expect(celda(0).classList).toContain('no-puede');
      expect(celda(1).classList).toContain('no-pueden-algunos');
      expect(limpio(celda(1).querySelector('.no-pueden'))).toBe('no puede: E');
      expect(limpio(celda(0).querySelector('.no-pueden'))).toBe('no pueden: B, E');
    });

    it('al mover no raya: la semana ya marca los destinos', () => {
      pulsar(pagina.querySelectorAll('app-lista-lateral input[type=checkbox]')[1]); // EVA
      expect(celda(0).classList).toContain('no-puede');
      pulsar(pagina.querySelector(`[data-celda="${CLASE.fila}-${CLASE.columna}"]`)!);
      responder(profesores(), PROFESORES);
      const lunes12 = celda(0);
      pulsar(boton('Mover esta clase'));
      // Lo que pide mover tiene su prueba en mover.spec.ts.
      http.match((r) => /\/(sugerencias|salas-libres|alumnos-en-comun)$/.test(r.url));
      expect(lunes12.classList).not.toContain('no-puede');
      expect(lunes12.querySelector('.no-pueden')).toBeNull();
      expect(texto('.vista')).not.toContain('rayado donde no pueden');
    });

    it('buscar acorta la lista sin perder a los marcados', () => {
      pulsar(pagina.querySelectorAll('app-lista-lateral input[type=checkbox]')[0]); // BETO
      const buscar = pagina.querySelector<HTMLInputElement>('[aria-label="Buscar profesor"]')!;
      buscar.value = 'lúna';
      buscar.dispatchEvent(new Event('input'));
      harness.detectChanges();
      expect(nombres().map((n) => n!.split(' ')[0])).toEqual(['BETO', 'EVA']);
      buscar.value = 'xyz';
      buscar.dispatchEvent(new Event('input'));
      harness.detectChanges();
      expect(nombres().map((n) => n!.split(' ')[0])).toEqual(['BETO']);
    });
  });
});
