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
import { routes } from '../../../app.routes';
import {
  Conflicto,
  Entrada,
  Escenario,
  Simulacion,
  Sugerencia,
  Vigencia,
} from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { conCuenta, sesionDe } from '../../../shared/pruebas/cuenta';
import { SesionService } from '../../../shared/services/sesion.service';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test/escenarios/abc123';
const HTML = '<img src=x onerror="alert(1)">';

// Datos inventados. 7 réplicas: 21 alumnos simulados son 3, y dividir dos veces se nota.
const R = 7;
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
  est: null,
  ...datos,
});
const CLASE = entrada('CCC3003-01', { bloque: 8, fila: 10, profesores: ['Eva Luna'] });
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
      entrada('CCC3003-01', { bloque: 11, fila: 13, columna: 13 }),
      entrada('DDD4004-01', { bloque: 12, fila: 14 }),
    ],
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
  profesores: [
    { sigla: 'E', nombre: 'EVA LUNA', tipo: '', noPuede: [] },
    { sigla: 'B', nombre: 'BRUNO DIAZ', tipo: '', noPuede: [] },
  ],
  bloquesProtegidos: [24],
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
    replicas: R,
    busquedaLocal: true,
  },
  edicion: { pendientes: [], porDeshacer: 0 },
};
/** La clase ya movida a Mi 1 - 2, en LAB 1. */
const movido = (version: number, textos = ['CCC3003-01: Ma 3 - 4 → Mi 1 - 2']): Escenario => ({
  ...ESCENARIO,
  version,
  catalogo: {
    ...ESCENARIO.catalogo,
    entradas: [
      { ...CLASE, bloque: 14, fila: 18, columna: 13 },
      ...ESCENARIO.catalogo.entradas.slice(1),
    ],
  },
  edicion: { pendientes: textos.map((texto) => ({ texto })), porDeshacer: textos.length },
});
/** Lo que devuelve aceptar una disponibilidad: el mismo horario, con otra versión. */
const ACEPTADO: Escenario = {
  ...ESCENARIO,
  version: 3,
  edicion: { pendientes: [{ texto: 'Eva Luna' }], porDeshacer: 1 },
};

const NO_DISPONIBLE: Conflicto = {
  codigo: 'no_disponible',
  texto: 'Eva Luna no está disponible en ese bloque',
  profesor: 'Eva Luna',
};
const sugerencia = (
  idHasta: number,
  delta: number,
  datos: Partial<Sugerencia> = {},
): Sugerencia => ({
  idHasta,
  deltaAlumnosConChoque: delta,
  conflictosDetallados: [],
  bloqueado: false,
  motivo: null,
  ...datos,
});
// En el orden de la API, que no es el de la diferencia: 2 va antes que 5.
const SUGERENCIAS = [
  sugerencia(14, -21),
  sugerencia(1, 0),
  sugerencia(2, 14),
  sugerencia(5, 7),
  sugerencia(20, -28, { conflictosDetallados: [NO_DISPONIBLE] }),
  sugerencia(24, -35, { bloqueado: true, motivo: 'Ju 7 - 8 es clave protegida de la Escuela' }),
  sugerencia(30, -35, { bloqueado: true, motivo: 'Eva Luna ya hace clases ahí (ZZZ1001-01)' }),
];
const cifras = (alumnosConChoque: number, choques: number, ventanasPorAlumno: number) => ({
  alumnosConChoque,
  choques,
  ventanasPorAlumno,
  desbalance: 1,
});
// Ya dividido por las réplicas.
const SIMULACION: Simulacion = {
  version: 2,
  forma: 'repartir',
  antes: cifras(10, 12, 2),
  despues: cifras(7.5, 8, 2.5),
  delta: -2.5,
  deltaVentanas: 0.5,
  deltaDesbalance: 0,
  reubicados: null,
};

describe('Mover una clase', () => {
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
    // Lo que pide el resto de la página tiene su prueba en otros archivos.
    http.match((r) =>
      /\/(vigencia|analisis|choques|diagnosticos|ediciones|alumnos-en-comun|candidatos|profesores)$/.test(
        r.url,
      ),
    );
    http.verify();
    vi.useRealTimers();
  });

  const limpio = (e: Element | null | undefined) => e?.textContent!.replace(/\s+/g, ' ').trim();
  const texto = (selector: string) => limpio(pagina.querySelector(selector));
  const textos = (selector: string) => [...pagina.querySelectorAll(selector)].map(limpio);
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === nombre)!;
  const pulsar = (elemento: Element) => {
    (elemento as HTMLElement).click();
    harness.detectChanges();
  };
  const tecla = (key: string, desde: Element = document.body, datos: KeyboardEventInit = {}) => {
    const evento = new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true, ...datos });
    desde.dispatchEvent(evento);
    harness.detectChanges();
    return evento;
  };
  const elegirOpcion = (valor: string) => {
    const lista = pagina.querySelector<HTMLSelectElement>('app-panel-mover .campo select')!;
    lista.value = valor;
    lista.dispatchEvent(new Event('change'));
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
  const celda = (bloque: number) =>
    pagina.querySelectorAll('app-semana tbody tr')[bloque % 7].querySelectorAll('td')[
      Math.floor(bloque / 7)
    ];

  async function abrir(cambios: Partial<Escenario> = {}, clase = 'CCC3003-01') {
    harness = await RouterTestingHarness.create(`/horario?escenario=abc123&clase=${clase}`);
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina);
    responder(http.expectOne(API), { ...ESCENARIO, ...cambios });
  }

  /** Responde las salas libres de todos los bloques. `misma`: la sala de origen está libre. */
  function responderSalas({ vacios = [] as number[], misma = true, version = 2 } = {}) {
    for (;;) {
      const pedidos = http.match((r) => r.url === `${API}/salas-libres`);
      if (!pedidos.length) break;
      expect(pedidos.length).toBeLessThanOrEqual(4);
      for (const p of pedidos) {
        const bloque = Number(p.request.params.get('bloque'));
        const salas = [
          ...(misma ? [{ columna: 4, misma: true }] : []),
          { columna: 9, misma: false },
          { columna: 14, misma: false },
        ];
        p.flush({ version, bloque, salas: vacios.includes(bloque) ? [] : salas });
      }
    }
    harness.detectChanges();
  }

  const responderSugerencias = (datos = {}) =>
    responder(pedido('sugerencias'), {
      version: 2,
      replicas: R,
      externo: false,
      sugerencias: SUGERENCIAS,
      ...datos,
    });

  async function entrar(salas: { vacios?: number[]; misma?: boolean } = {}) {
    await abrir();
    pulsar(boton('Mover esta clase'));
    responderSugerencias();
    responderSalas(salas);
  }
  const elegir = (bloque: number) => pulsar(celda(bloque).querySelector('button.destino')!);
  const simular = (datos: Partial<Simulacion> = {}) =>
    responder(pedido('simular'), { ...SIMULACION, ...datos });

  describe('los destinos', () => {
    it('mientras se estiman, lo dice; después muestra la diferencia por semestre', async () => {
      await abrir();
      pulsar(boton('Mover esta clase'));
      expect(texto('app-barra-mover')).toContain('Estimando cada destino');
      expect(texto('app-panel-mover [role=status]')).toContain('puede tardar varios segundos');
      const p = pedido('sugerencias');
      expect(p.request.body).toEqual({ paralelo: 'CCC3003-01', bloqueDesde: 8 });
      responder(p, { version: 2, replicas: R, externo: false, sugerencias: SUGERENCIAS });
      responderSalas();
      expect(limpio(celda(2))).toBe('Lunes 5 - 6: ≈ +2 con choque · 3 salas libres');
      expect(celda(2).querySelector('.destino')!.classList).toContain('peor');
      expect(celda(1).querySelector('.destino')!.classList).toContain('igual');
      expect(celda(14).querySelector('.destino')!.classList).toContain('mejora');
    });

    it('marca el origen, los del mismo paralelo y los bloqueados con su motivo', async () => {
      await entrar({ vacios: [5] });
      expect(limpio(celda(8))).toContain('Origen');
      expect(limpio(celda(11))).toContain('CCC3003-01 ya tiene clase aquí');
      expect(limpio(celda(24))).toBe('Bloqueado Ju 7 - 8 es clave protegida de la Escuela');
      expect(limpio(celda(30))).toContain('ya hace clases ahí');
      expect(limpio(celda(5))).toBe('Bloqueado No hay salas libres');
      for (const b of [5, 8, 11, 24, 30]) expect(celda(b).querySelector('button')).toBeNull();
      expect(limpio(celda(20))).toContain('⚠ Profesor no disponible');
    });

    it('un bloque que la planilla no trae queda bloqueado; si fallan las salas, se leen de nuevo', async () => {
      await abrir();
      pulsar(boton('Mover esta clase'));
      responderSugerencias({ sugerencias: [sugerencia(14, 0), sugerencia(1, 0)] });
      const salas = http.match((r) => r.url === `${API}/salas-libres`);
      expect(salas[0].request.params.toString()).toBe('bloque=14&columna=3');
      fallar(salas[0], 422, 'movimiento_invalido', 'No encontré el bloque en la hoja.');
      expect(limpio(celda(14))).toContain('Bloqueado No encontré el bloque en la hoja.');
      expect(pagina.querySelector('app-panel-mover .mal')).toBeNull();
      fallar(salas[1], 500, 'x', 'Se cayó.');
      pulsar(boton('Leer las salas de nuevo'));
      responderSalas(); // solo la que faltaba
      expect(limpio(celda(1))).toContain('3 salas libres');
      expect(pagina.querySelector('app-panel-mover .mal')).toBeNull();
    });

    it('sugiere en el orden de la API, con los bloqueados aparte', async () => {
      await entrar();
      expect(textos('.sugerido b')).toEqual([
        'Miércoles 1 - 2',
        'Lunes 3 - 4',
        'Lunes 5 - 6',
        'Lunes 11 - 12',
      ]);
      expect(textos('.sugerido .delta')).toEqual(['-3', '0', '+2', '+1']);
      expect(texto('app-panel-mover summary')).toBe('Destinos bloqueados (3)');
    });

    it('un curso de servicio no tiene destinos, y lo dice', async () => {
      await abrir();
      pulsar(boton('Mover esta clase'));
      responderSugerencias({ externo: true, sugerencias: [] });
      expect(texto('app-panel-mover')).toContain('curso de servicio');
      expect(bloqueado(boton('Verificar todos'))).toBe(true);
    });

    it('si fallan, dice el motivo y se reintenta', async () => {
      await abrir();
      pulsar(boton('Mover esta clase'));
      fallar(pedido('sugerencias'), 500, 'x', 'Se cayó.');
      expect(texto('app-panel-mover .mal')).toBe('No se pudieron estimar los destinos. Se cayó.');
      pulsar(boton('Reintentar'));
      responderSugerencias();
      responderSalas();
      expect(textos('.sugerido').length).toBe(4);
    });

    it('sin profesor, quién la dictaría va en las consultas y nunca al mover', async () => {
      await abrir({}, 'DDD4004-01');
      pulsar(boton('Mover esta clase'));
      responderSugerencias();
      responderSalas();
      elegirOpcion('BRUNO DIAZ');
      const p = pedido('sugerencias');
      expect(p.request.body.profesorSupuesto).toBe('BRUNO DIAZ');
      const aviso = { ...NO_DISPONIBLE, profesor: 'BRUNO DIAZ', texto: 'BRUNO DIAZ no puede' };
      responder(p, {
        version: 2,
        replicas: R,
        externo: false,
        sugerencias: [sugerencia(20, 0, { conflictosDetallados: [aviso] })],
      });
      responderSalas();
      elegir(20);
      const s = pedido('simular');
      expect(s.request.body.profesorSupuesto).toBe('BRUNO DIAZ');
      responder(s, SIMULACION);
      expect(pagina.querySelector('.ocre input')).toBeNull();
      expect(texto('app-panel-mover .ocre')).toContain('la disponibilidad no cambia');
      pulsar(boton('Aplicar movimiento'));
      const m = pedido('cambios');
      expect(m.request.body.cambio).toEqual({
        tipo: 'mover',
        paralelo: 'DDD4004-01',
        bloqueDesde: 12,
        columna: 3,
        destino: 20,
        salaDestino: 4,
      });
    });
  });

  describe('la verificación', () => {
    it('sale sola al elegir, dice que trabaja y muestra las cifras sin dividirlas', async () => {
      await entrar();
      elegir(14);
      expect(texto('app-panel-mover')).toContain('Verificando con la simulación completa');
      expect(celda(14).querySelector('.giro')).not.toBeNull();
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      const p = pedido('simular');
      expect(p.request.body).toEqual({
        paralelo: 'CCC3003-01',
        bloqueDesde: 8,
        columna: 3,
        destino: 14,
        forma: 'repartir',
      });
      responder(p, SIMULACION);
      expect(
        [...pagina.querySelectorAll('app-panel-mover tbody tr')].map((f) =>
          [...f.children].map(limpio),
        ),
      ).toEqual([
        ['Alumnos con choque', '10', '7,5', '-2,5'],
        ['Choques', '12', '8', ''],
        ['Ventanas por alumno', '2', '2,5', '+0,5'],
        ['Desbalance entre paralelos', '1', '1', '0'],
      ]);
      expect(limpio(celda(14))).toContain('7,5 (-2,5) ✓ verificado');
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(false);
    });

    it('«solo a los afectados» se compara, y dice que al aplicar se reparte a todos', async () => {
      await entrar();
      elegir(14);
      simular();
      pulsar(pagina.querySelectorAll('input[name=forma]')[1]);
      const p = pedido('simular');
      expect(p.request.body.forma).toBe('afectados');
      responder(p, { ...SIMULACION, forma: 'afectados', delta: -1, reubicados: 3 });
      expect(texto('fieldset')).toContain('Cambiarían de paralelo 3 alumnos.');
      expect(texto('fieldset')).toContain('al aplicar se reparte de nuevo a todos');
      expect(texto('app-panel-mover tbody tr')).toContain('-1');
      expect(limpio(celda(14))).toContain('(-2,5)'); // en la semana, la que se aplicaría
    });

    it('si la API no deja, el destino queda bloqueado con el motivo', async () => {
      await entrar();
      elegir(14);
      fallar(pedido('simular'), 422, 'sin_sala_libre', 'No hay salas para las 2.');
      expect(limpio(celda(14))).toContain('No hay salas para las 2.');
      expect(boton('Aplicar movimiento')).toBeUndefined();
      pulsar(boton('Elegir otro bloque'));
      expect(textos('.sugerido').length).toBe(4);
    });

    it('si falla, se verifica de nuevo', async () => {
      await entrar();
      elegir(14);
      fallar(pedido('simular'), 500, 'x', 'Se cayó.');
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      pulsar(boton('Verificar de nuevo'));
      simular();
      expect(texto('app-panel-mover .bien')).toContain('Verificado');
    });

    it('«Verificar todos» va de a uno, cuenta, y el elegido pasa adelante', async () => {
      await entrar();
      pulsar(boton('Verificar todos'));
      expect(texto('app-barra-mover .texto')).toContain('0 de 5');
      const primero = pedido('simular'); // expectOne: solo hay uno en curso
      expect(primero.request.body.destino).toBe(14);
      elegir(5);
      http.expectNone(`${API}/simular`);
      responder(primero, SIMULACION);
      expect(texto('app-barra-mover .texto')).toContain('1 de 5');
      const segundo = pedido('simular');
      expect(segundo.request.body.destino).toBe(5);
      responder(segundo, SIMULACION);
      for (let i = 0; i < 3; i++) simular();
      expect(pagina.querySelectorAll('.verificado').length).toBe(5);
      expect(bloqueado(boton('Verificar todos'))).toBe(true);
    });

    it('«Detener» deja terminar el que está en curso y no pide más', async () => {
      await entrar();
      // Es el mismo botón: el foco del teclado sigue en él al empezar y al detener.
      const verificar = boton('Verificar todos');
      verificar.focus();
      pulsar(verificar);
      expect(document.activeElement).toBe(boton('Detener'));
      pulsar(boton('Detener'));
      expect(document.activeElement).toBe(boton('Verificar todos'));
      simular();
      http.expectNone(`${API}/simular`);
      expect(pagina.querySelectorAll('.verificado').length).toBe(1);
    });

    it('cancelar descarta lo que venía en camino', async () => {
      await entrar();
      elegir(14);
      const atrasada = pedido('simular');
      expect(tecla('Escape').defaultPrevented).toBe(true);
      expect(atrasada.cancelled).toBe(true);
      expect(pagina.querySelector('app-panel-mover')).toBeNull();
      expect(texto('app-detalle-clase h2')).toContain('CCC3003-01'); // ese Esc no cierra el detalle
    });
  });

  describe('aplicar', () => {
    it('mueve, muestra lo que cambió y deja deshacer', async () => {
      await entrar();
      elegir(14);
      simular();
      elegirOpcion('14');
      pulsar(boton('Aplicar movimiento'));
      expect(texto('app-panel-mover')).toContain('no cierres la página');
      expect(bloqueado(boton('Moviendo…'))).toBe(true);
      pulsar(boton('Moviendo…'));
      tecla('Escape'); // lo que ya va no se cancela
      expect(pagina.querySelector('app-panel-mover')).not.toBeNull();
      const p = pedido('cambios');
      expect(p.request.body).toMatchObject({
        version: 2,
        cambio: { destino: 14, salaDestino: 14 },
      });
      responder(p, movido(3));
      expect(texto('.hecho')).toBe(
        'Cambio aplicado. CCC3003-01 pasó a Miércoles 1 - 2. Alumnos con choque: 10 → 7,5 (-2,5).',
      );
      expect(document.activeElement).toBe(pagina.querySelector('.hecho'));
      expect(pagina.querySelector('app-panel-mover')).toBeNull();
      expect(limpio(celda(14))).toContain('CCC3003-01');

      pulsar(boton('Deshacer (1)'));
      expect(texto('.cifras [role=status]')).toContain('Deshaciendo');
      const d = pedido('deshacer');
      expect(d.request.body).toEqual({ version: 3 });
      responder(d, { ...ESCENARIO, version: 4 });
      expect(texto('.hecho')).toBe('Se deshizo el último cambio.');
      expect(limpio(celda(8))).toContain('CCC3003-01');
      expect(bloqueado(boton('Deshacer'))).toBe(true);
    });

    it('sin la sala de origen libre, hay que elegir una', async () => {
      await entrar({ misma: false });
      elegir(14);
      simular();
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      expect(texto('app-panel-mover')).toContain('Falta elegir la sala');
      elegirOpcion('9');
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(false);
    });

    it('con el profesor no disponible pide aceptar, y sigue con la versión que devolvió', async () => {
      await entrar();
      elegir(20);
      simular();
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      pulsar(pagina.querySelector('.ocre input')!);
      pulsar(boton('Aplicar movimiento'));
      const primero = pedido('cambios');
      expect(primero.request.body).toMatchObject({
        version: 2,
        cambio: { tipo: 'disponibilidad', sigla: 'E' },
      });
      responder(primero, ACEPTADO);
      const segundo = pedido('cambios');
      expect(segundo.request.body).toMatchObject({ version: 3, cambio: { tipo: 'mover' } });
      responder(segundo, movido(4, ['a', 'b']));
      expect(texto('.hecho')).toContain('pulsa «Deshacer» 2 veces');
    });

    it('si mover falla después de aceptar, dice que la disponibilidad quedó', async () => {
      await entrar();
      elegir(20);
      simular();
      pulsar(pagina.querySelector('.ocre input')!);
      pulsar(boton('Aplicar movimiento'));
      responder(pedido('cambios'), ACEPTADO);
      fallar(pedido('cambios'), 422, 'movimiento_invalido', 'Esa sala se ocupó.');
      expect(texto('app-panel-mover .ocre')).toContain('disponibilidad de Eva Luna sí quedó');
      expect(texto('app-panel-mover .mal')).toBe('No se movió la clase. Esa sala se ocupó.');
      // Los destinos se piden con el horario nuevo.
      responderSugerencias({ version: 3, sugerencias: [sugerencia(20, -28)] });
      responderSalas({ version: 3 });
      simular({ version: 3 });
      expect(pagina.querySelector('.cambio:not(.vacio)')).toBeNull();
      pulsar(boton('Aplicar movimiento'));
      expect(pedido('cambios').request.body).toMatchObject({
        version: 3,
        cambio: { tipo: 'mover' },
      });
    });

    it('si otra persona lo cambió, no se aplica y ofrece cargar la versión actual', async () => {
      await entrar();
      elegir(14);
      simular();
      pulsar(boton('Aplicar movimiento'));
      fallar(pedido('cambios'), 409, 'version_desactualizada', 'Cambió.');
      expect(texto('.cambio')).toContain('Otra persona cambió este escenario.');
      expect(texto('.cambio')).toContain('Tu cambio no se aplicó');
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      pulsar(boton('Cargar la versión actual'));
      responder(http.expectOne(API), { ...ESCENARIO, version: 9 });
      expect(pagina.querySelector('.cambio:not(.vacio)')).toBeNull();
      expect(pagina.querySelector('app-panel-mover')).toBeNull();
    });

    it('si se pierde la respuesta, no dice que falló ni deja repetir', async () => {
      await entrar();
      elegir(14);
      simular();
      pulsar(boton('Aplicar movimiento'));
      pedido('cambios').error(new ProgressEvent('error'));
      harness.detectChanges();
      expect(texto('.cambio')).toContain('No se sabe si tu cambio quedó aplicado');
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
    });

    it('con otro cambio en curso lo dice y se puede volver a intentar', async () => {
      await entrar();
      elegir(14);
      simular();
      pulsar(boton('Aplicar movimiento'));
      fallar(pedido('cambios'), 409, 'escenario_ocupado', 'Hay otro cambio en curso.');
      expect(texto('app-panel-mover .mal')).toContain('Hay otro cambio en curso.');
      pulsar(boton('Aplicar movimiento'));
      responder(pedido('cambios'), movido(3));
      expect(texto('.hecho')).toContain('Cambio aplicado');
    });

    it('otra versión en una consulta avisa que el horario cambió', async () => {
      await entrar();
      elegir(14);
      simular({ version: 5 });
      expect(texto('.cambio')).toContain('Cárgalo de nuevo');
      expect(pagina.querySelector('.verificado')).toBeNull();
    });
  });

  describe('Ctrl + Z', () => {
    const ctrlZ = (desde?: Element) => tecla('z', desde, { ctrlKey: true });

    it('deshace, pero no al escribir ni en el modo mover', async () => {
      await abrir(movido(3));
      ctrlZ(pagina.querySelector('input')!);
      http.expectNone(`${API}/deshacer`);
      expect(ctrlZ().defaultPrevented).toBe(true);
      fallar(pedido('deshacer'), 409, 'nada_que_deshacer', 'No hay nada.');
      expect(texto('.cifras .mal')).toBe('No se pudo deshacer. No hay nada.');
      pulsar(boton('Mover esta clase'));
      pedido('sugerencias');
      ctrlZ();
      http.expectNone(`${API}/deshacer`);
    });

    it('sin nada que deshacer no hace nada', async () => {
      await abrir();
      expect(ctrlZ().defaultPrevented).toBe(false);
    });
  });

  describe('la fotografía', () => {
    const vigencia = (v: Partial<Vigencia>) => responder(pedido('vigencia'), { version: 2, ...v });

    it('al día, lo dice', async () => {
      await abrir();
      vigencia({ alDia: true, motivo: '' });
      expect(texto('.al-dia')).toBe('✓ Fotografía al día');
    });

    it('desactualizada: muestra el motivo, no deja mover y se regenera', async () => {
      await abrir();
      vigencia({ alDia: false, motivo: 'cambió PREDICCION' });
      expect(texto('.vencida')).toContain('Motivo: cambió PREDICCION.');
      expect(boton('Mover esta clase')).toBeUndefined();
      pulsar(boton('Regenerar fotografía'));
      const p = pedido('fotografia');
      expect(p.request.body).toEqual({ version: 2 });
      responder(p, { ...ESCENARIO, version: 3 });
      expect(pagina.querySelector('.vencida')).toBeNull();
      expect(boton('Mover esta clase')).toBeDefined();
    });

    it('si se entera al mover, lo avisa y pregunta el motivo', async () => {
      await abrir();
      vigencia({ alDia: true, motivo: '' });
      pulsar(boton('Mover esta clase'));
      fallar(pedido('sugerencias'), 409, 'fotografia_desactualizada', 'No está al día.');
      vigencia({ alDia: false, motivo: 'cambió la configuración' });
      expect(texto('.vencida')).toContain('cambió la configuración');
      expect(boton('Regenerar fotografía')).toBeDefined();
    });

    it('si vence justo al aplicar, no deja repetirlo y ofrece regenerar', async () => {
      await abrir();
      vigencia({ alDia: true, motivo: '' });
      pulsar(boton('Mover esta clase'));
      responderSugerencias();
      responderSalas();
      elegir(14);
      simular();
      pulsar(boton('Aplicar movimiento'));
      fallar(pedido('cambios'), 409, 'fotografia_desactualizada', 'No está al día.');
      vigencia({ alDia: false, motivo: 'cambió la configuración' });
      expect(texto('app-panel-mover .mal')).toContain('No está al día.');
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      expect(boton('Regenerar fotografía')).toBeDefined();
    });

    it('sin predicción no se puede mover, y dice por qué', async () => {
      await abrir({ fotografia: null });
      expect(boton('Mover esta clase')).toBeUndefined();
      expect(texto('app-detalle-clase')).toContain('hace falta la predicción');
    });
  });

  it('muestra como texto el HTML que venga en el archivo', async () => {
    await entrar();
    elegir(14);
    simular();
    expect(textos('.campo option')).toContain(`${HTML} · capacidad 25`);
    expect(pagina.querySelector('img')).toBeNull();
  });

  describe('la excepción de la clave protegida', () => {
    const TEXTO = 'Ju 7 - 8 es clave protegida de la Escuela';
    const PROTEGIDA: Conflicto = { codigo: 'clave_protegida', texto: TEXTO, tipo: 'duro' };
    const OCUPADO: Conflicto = {
      codigo: 'ocupado',
      texto: 'Eva Luna ya hace clases',
      tipo: 'duro',
    };
    const entrarCon = async (conflictosDetallados: Conflicto[]) => {
      await abrir();
      pulsar(boton('Mover esta clase'));
      responderSugerencias({
        sugerencias: [
          sugerencia(24, -35, { bloqueado: true, motivo: TEXTO, conflictosDetallados }),
          sugerencia(2, 14),
        ],
      });
      responderSalas();
    };
    const marcar = (casilla: HTMLInputElement) => {
      casilla.checked = true;
      casilla.dispatchEvent(new Event('change'));
      harness.detectChanges();
    };
    const casillas = () => [
      ...pagina.querySelectorAll<HTMLInputElement>('app-panel-mover .ocre input'),
    ];

    it('se elige con aviso, después de los demás, y no se aplica sin confirmarla', async () => {
      await entrarCon([PROTEGIDA]);
      expect(limpio(celda(24))).toContain('⚠ Clave protegida');
      expect(celda(24).querySelector('.destino')!.classList).toContain('aviso');
      expect(textos('.sugerido b')).toEqual(['Lunes 5 - 6', 'Jueves 7 - 8']);
      elegir(24);
      simular();
      expect(texto('app-panel-mover .ocre')).toContain(TEXTO);
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      pulsar(boton('Aplicar movimiento'));
      http.expectNone(`${API}/cambios`);

      marcar(casillas()[0]);
      const motivo = pagina.querySelector('textarea')!;
      motivo.value = ' Única sala libre ';
      motivo.dispatchEvent(new Event('input'));
      harness.detectChanges();
      pulsar(boton('Aplicar movimiento'));
      const m = pedido('cambios');
      expect(m.request.body.cambio).toMatchObject({
        destino: 24,
        excepcion: { motivo: 'Única sala libre' },
      });
      responder(m, movido(3));
    });

    it('sin motivo va vacía; con otro bloque hay que confirmar de nuevo', async () => {
      await entrarCon([PROTEGIDA]);
      elegir(24);
      simular();
      marcar(casillas()[0]);
      const motivo = pagina.querySelector('textarea')!;
      motivo.value = 'Era para el jueves';
      motivo.dispatchEvent(new Event('input'));
      elegir(2);
      simular();
      expect(casillas()).toEqual([]);
      elegir(24);
      expect(pagina.querySelector('textarea')!.value).toBe('');
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      marcar(casillas()[0]);
      pulsar(boton('Aplicar movimiento'));
      const m = pedido('cambios');
      expect(m.request.body.cambio.excepcion).toEqual({});
      responder(m, movido(3));
    });

    it('la confirmación y el motivo no pasan a otra persona que entró en otra pestaña', async () => {
      await entrarCon([PROTEGIDA]);
      elegir(24);
      simular();
      marcar(casillas()[0]);
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(false);
      TestBed.inject(SesionService).actual.set(
        sesionDe('administrador', { correo: 'otra@ejemplo.invalid' }),
      );
      harness.detectChanges();
      expect(pagina.querySelector('app-panel-mover')).toBeNull();
      expect(boton('Mover esta clase')).toBeDefined();
    });

    it('si la cuenta cambia mientras se aplica, espera la respuesta', async () => {
      await entrarCon([PROTEGIDA]);
      elegir(24);
      simular();
      marcar(casillas()[0]);
      pulsar(boton('Aplicar movimiento'));
      const m = pedido('cambios');
      TestBed.inject(SesionService).actual.set(sesionDe('lector'));
      harness.detectChanges();
      responder(m, movido(3));
      expect(texto('.hecho')).toContain('Cambio aplicado.');
      expect(pagina.querySelector('app-panel-mover')).toBeNull();
    });

    it('si además el profesor no está disponible, hay que aceptar las dos cosas', async () => {
      await entrarCon([PROTEGIDA, NO_DISPONIBLE]);
      elegir(24);
      simular();
      expect(casillas().length).toBe(2);
      marcar(casillas()[0]);
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(true);
      marcar(casillas()[1]);
      pulsar(boton('Aplicar movimiento'));
      const primero = pedido('cambios');
      expect(primero.request.body.cambio.tipo).toBe('disponibilidad');
      responder(primero, ACEPTADO);
      const m = pedido('cambios');
      expect(m.request.body.cambio.excepcion).toEqual({});
      responder(m, movido(4));
    });

    it('si el profesor ya hace clases ahí, sigue bloqueado', async () => {
      await entrarCon([PROTEGIDA, OCUPADO]);
      expect(limpio(celda(24))).toContain('Bloqueado');
      expect(celda(24).querySelector('button')).toBeNull();
    });
  });

  describe('con una cuenta de lector', () => {
    const comoLector = () => TestBed.inject(SesionService).actual.set(sesionDe('lector'));
    /** Todo lo que cambia el escenario, en cualquier parte de la página. */
    const CAMBIA =
      /Mover|Asignar|Deshacer|egenerar|Generar|Corregir|Eliminar|Buscar clases|Cambiar|Guardar|Importar/;
    const queCambian = () => textos('button, a, summary').filter((t) => CAMBIA.test(t!));

    it('ve la clase y puede exportar, pero no se le ofrece ningún cambio', async () => {
      comoLector();
      await abrir({ edicion: { pendientes: [{ texto: 'Un cambio' }], porDeshacer: 1 } });
      expect(texto('app-detalle-clase')).toContain('Tu cuenta es de lector');
      responder(pedido('profesores'), {
        escenarioId: 'abc123',
        version: 2,
        actividades: [
          {
            paralelo: 'CCC3003-01',
            actividad: 'CATEDRA',
            profesores: ['EVA LUNA'],
            origen: 'deducida',
          },
        ],
        dudosos: [],
      });
      expect(texto('app-profesor-actividad')).toContain('EVA LUNA');
      expect(queCambian()).toEqual([]);
      expect(pagina.querySelector('app-editar-clase')).toBeNull();
      http.expectNone((r) => r.url.endsWith('/ediciones'));
      expect(texto('.acciones')).toContain('1 cambio aplicado');
      expect(boton('Exportar')).toBeDefined();
      tecla('z', document.body, { ctrlKey: true });
      http.expectNone(`${API}/deshacer`);
    });

    it('con la predicción vencida o sin ella, dice que le toca a un administrador', async () => {
      comoLector();
      await abrir();
      responder(pedido('vigencia'), { version: 2, alDia: false, motivo: 'cambió el horario' });
      expect(texto('.vencida')).toContain('Un administrador tiene que regenerar la fotografía.');
      expect(queCambian()).toEqual([]);
    });

    it('sin predicción no se le pide generarla', async () => {
      comoLector();
      await abrir({ fotografia: null });
      expect(texto('.cifras')).toContain('cuando un administrador genere la predicción');
      expect(queCambian()).toEqual([]);
    });

    it('si la cuenta pasa a lector mientras mueve una clase, sale del modo', async () => {
      await entrar();
      expect(pagina.querySelector('app-panel-mover')).not.toBeNull();
      comoLector();
      harness.detectChanges();
      expect(pagina.querySelector('app-panel-mover')).toBeNull();
      expect(queCambian()).toEqual([]);
    });
  });
});
