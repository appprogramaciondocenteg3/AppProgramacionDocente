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
  AlumnosEnComun,
  Entrada,
  Escenario,
  SalaLibre,
  Simulacion,
  Sugerencia,
} from '../../../escenario/interfaces/escenario';
import { API_URL } from '../../../shared/api-url';
import { conCuenta } from '../../../shared/pruebas/cuenta';

registerLocaleData(localeEsCl);

/**
 * El modo mover con las consultas de la 13e2 y la matrícula de la 13e (Sesión 16d2). Lo demás del
 * modo mover se prueba en `mover.spec.ts`.
 */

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
// Est. 30: es matrícula, no se divide.
const CLASE = entrada('CCC3003-01', { bloque: 8, fila: 10, profesores: ['Eva Luna'], est: 30 });
const sala = (columna: number, nombre: string, capacidad: number | null) => ({
  columna,
  nombre,
  nombreVisible: nombre,
  capacidad,
  pool: false,
  genesis: false,
  replicaDe: null,
});
const asignatura = (sigla: string, semestre: string) => ({
  asignatura: sigla,
  nombre: `Nombre de ${sigla}`,
  semestre,
  carreras: ['ICI'],
  tipo: 'NORMAL',
});
const ESCENARIO: Escenario = {
  escenarioId: 'abc123',
  version: 2,
  catalogo: {
    entradas: [
      CLASE,
      entrada('DDD4004-01', { bloque: 12, fila: 14 }),
      // De otro semestre: no se ve al abrir, pero comparte alumnos.
      entrada('EEE5005-01', { bloque: 14, fila: 18, columna: 9 }),
      // Su réplica en otra sala: va una sola vez.
      entrada('EEE5005-01', { bloque: 14, fila: 18, columna: 10, replica: true, columnaReal: 9 }),
      entrada('FFF6006-01', { bloque: 14, fila: 18, columna: 4 }),
    ],
    excluidas: [],
    cursoParalelos: {
      CCC3003: ['CCC3003-01'],
      DDD4004: ['DDD4004-01'],
      EEE5005: ['EEE5005-01'],
      FFF6006: ['FFF6006-01'],
    },
  },
  asignaturas: [
    asignatura('CCC3003', '3'),
    asignatura('DDD4004', '3'),
    asignatura('EEE5005', '5'),
    asignatura('FFF6006', '3'),
  ],
  profesores: [{ sigla: 'E', nombre: 'EVA LUNA', tipo: '', noPuede: [] }],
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
    replicas: R,
    busquedaLocal: true,
  },
  edicion: { pendientes: [], porDeshacer: 0 },
};

// En alumnos simulados.
const EN_COMUN: AlumnosEnComun = {
  version: 2,
  replicas: R,
  paralelo: 'CCC3003-01',
  comunes: [
    { paralelo: 'DDD4004-01', alumnos: 14 },
    { paralelo: 'EEE5005-01', alumnos: 7 },
  ],
};
const sugerencia = (idHasta: number, delta: number, despues: number): Sugerencia => ({
  idHasta,
  deltaAlumnosConChoque: delta,
  conflictosDetallados: [],
  bloqueado: false,
  motivo: null,
  alumnosConChoqueDespues: despues,
});
// En alumnos simulados: hoy 70 (10 ÷ 7).
const SUGERENCIAS = {
  version: 2,
  replicas: R,
  externo: false,
  sugerencias: [sugerencia(14, -21, 49), sugerencia(1, 0, 70), sugerencia(2, 14, 84)],
  alumnosConChoqueAhora: 70,
};
const cifras = (alumnosConChoque: number, choques: number) => ({
  alumnosConChoque,
  choques,
  ventanasPorAlumno: 2,
  desbalance: 1,
});
// Ya dividido por las réplicas.
const SIMULACION: Simulacion = {
  version: 2,
  forma: 'repartir',
  antes: cifras(10, 12),
  despues: cifras(7, 8.5),
  delta: -3,
  deltaVentanas: 0,
  deltaDesbalance: 0,
  reubicados: null,
  deltaChoques: -3.5,
  cambianDeParalelo: 4.5,
};
const libre = (columna: number, capacidad: number | null, cabe: boolean, misma = false) =>
  ({ columna, nombre: `Sala ${columna}`, capacidad, genesis: false, misma, cabe }) as SalaLibre;

describe('Mover con las consultas nuevas', () => {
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
      /\/(vigencia|analisis|choques|diagnosticos|ediciones|candidatos|profesores)$/.test(r.url),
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
  const bloqueado = (b: Element) => b.getAttribute('aria-disabled') === 'true';
  const responder = (pedido: TestRequest, cuerpo: object) => {
    pedido.flush(cuerpo);
    harness.detectChanges();
  };
  const pedido = (ruta: string) => http.expectOne((r) => r.url === `${API}/${ruta}`);
  const celda = (bloque: number) =>
    pagina.querySelectorAll('app-semana tbody tr')[bloque % 7].querySelectorAll('td')[
      Math.floor(bloque / 7)
    ];
  /** Una fila de la tabla «Antes y después». */
  const fila = (nombre: string) =>
    [...pagina.querySelectorAll('app-panel-mover tbody tr')]
      .map((f) => [...f.children].map(limpio))
      .find((f) => f[0] === nombre);
  const lista = () => pagina.querySelector<HTMLSelectElement>('app-panel-mover .campo select')!;
  const elegirOpcion = (valor: string) => {
    lista().value = valor;
    lista().dispatchEvent(new Event('change'));
    harness.detectChanges();
  };

  async function abrir(cambios: Partial<Escenario> = {}) {
    harness = await RouterTestingHarness.create('/horario?escenario=abc123&clase=CCC3003-01');
    harness.detectChanges();
    pagina = harness.routeNativeElement!;
    document.body.append(pagina);
    responder(http.expectOne(API), { ...ESCENARIO, ...cambios });
  }

  /** Responde las salas libres de todos los bloques; `salas(bloque)` dice cuáles. */
  function responderSalas(salas: (bloque: number) => SalaLibre[] = () => [libre(4, 40, true)]) {
    for (;;) {
      const pedidos = http.match((r) => r.url === `${API}/salas-libres`);
      if (!pedidos.length) break;
      for (const p of pedidos) {
        const bloque = Number(p.request.params.get('bloque'));
        p.flush({ version: 2, bloque, salas: salas(bloque) });
      }
    }
    harness.detectChanges();
  }

  async function entrar(
    salas?: (bloque: number) => SalaLibre[],
    cambios: Partial<Escenario> = {},
  ): Promise<void> {
    await abrir(cambios);
    pulsar(boton('Mover esta clase'));
    responder(pedido('alumnos-en-comun'), EN_COMUN);
    responder(pedido('sugerencias'), SUGERENCIAS);
    responderSalas(salas);
  }
  const elegir = (bloque: number) => pulsar(celda(bloque).querySelector('button.destino')!);

  describe('las clases en rojo', () => {
    it('salen al instante, sin esperar los destinos, también las que no se ven', async () => {
      await abrir();
      expect(limpio(celda(14))).not.toContain('EEE5005-01');
      pulsar(boton('Mover esta clase'));
      const p = pedido('alumnos-en-comun');
      expect(p.request.method).toBe('GET');
      expect(p.request.params.toString()).toBe('paralelo=CCC3003-01');
      responder(p, EN_COMUN);
      // Las sugerencias siguen en camino.
      expect(texto('app-barra-mover')).toContain('Estimando cada destino');
      // La semana va por filas: Mi 1 - 2 antes que Ma 11 - 12.
      expect(textos(`app-semana td .comunes li`)).toEqual([
        'EEE5005-01 1 alumno en común',
        'DDD4004-01 2 alumnos en común',
      ]);
      // La réplica no se repite y la que no comparte alumnos sigue en gris.
      expect(celda(14).querySelectorAll('.comunes li').length).toBe(1);
      expect(celda(12).querySelector('.clases')).toBeNull();
      expect(limpio(celda(14).querySelector('.clases'))).toBe('FFF6006-01');
      responder(pedido('sugerencias'), SUGERENCIAS);
      responderSalas();
      expect(limpio(celda(12))).toContain('DDD4004-01 2 alumnos en común');
    });

    it('al cancelar, una respuesta que venía en camino no aparece', async () => {
      await abrir();
      pulsar(boton('Mover esta clase'));
      const p = pedido('alumnos-en-comun');
      pulsar(boton('Cancelar'));
      expect(p.cancelled).toBe(true);
      expect(pedido('sugerencias').cancelled).toBe(true);
      expect(pagina.querySelector('.comunes')).toBeNull();
    });

    it('al suponer un profesor no se piden de nuevo ni se borran', async () => {
      await entrar(undefined, {
        catalogo: {
          ...ESCENARIO.catalogo,
          entradas: [{ ...CLASE, profesores: [] }, ...ESCENARIO.catalogo.entradas.slice(1)],
        },
      });
      const elegirProfesor = pagina.querySelector<HTMLSelectElement>(
        'app-panel-mover .campo select',
      )!;
      elegirProfesor.value = 'EVA LUNA';
      elegirProfesor.dispatchEvent(new Event('change'));
      harness.detectChanges();
      expect(http.match((r) => r.url === `${API}/alumnos-en-comun`)).toEqual([]);
      // Mientras se piden los destinos otra vez, las clases en rojo siguen a la vista.
      expect(limpio(celda(12))).toContain('DDD4004-01 2 alumnos en común');
      const p = pedido('sugerencias');
      expect(p.request.body).toMatchObject({ profesorSupuesto: 'EVA LUNA' });
      responder(p, SUGERENCIAS);
      responderSalas();
      expect(textos('app-semana td .comunes li')).toEqual([
        'EEE5005-01 1 alumno en común',
        'DDD4004-01 2 alumnos en común',
      ]);
    });

    it('si falla, el modo sigue y se pregunta de nuevo', async () => {
      await abrir();
      pulsar(boton('Mover esta clase'));
      pedido('alumnos-en-comun').flush(
        { codigo: 'x', mensaje: 'Se cayó.' },
        { status: 500, statusText: 'x' },
      );
      harness.detectChanges();
      responder(pedido('sugerencias'), SUGERENCIAS);
      responderSalas();
      expect(texto('app-panel-mover .mal')).toContain('qué clases comparten alumnos');
      expect(textos('.sugerido b').length).toBe(3);
      pulsar(boton('Preguntar de nuevo'));
      responder(pedido('alumnos-en-comun'), EN_COMUN);
      expect(pagina.querySelector('app-panel-mover .mal')).toBeNull();
      expect(limpio(celda(12))).toContain('2 alumnos en común');
    });
  });

  describe('los destinos', () => {
    it('dicen cuántos alumnos con choque quedarían, divididos por las réplicas', async () => {
      await entrar();
      expect(limpio(celda(14).querySelector('.destino'))).toBe(
        'Miércoles 1 - 2: ≈ 7 (-3) con choque · 1 sala libre',
      );
      expect(limpio(celda(2).querySelector('.destino'))).toContain('≈ 12 (+2)');
      expect(celda(2).querySelector('.destino')!.classList).toContain('peor');
      expect(textos('.sugerido small')).toEqual([
        '7 con choque · ≈ estimado · 1 sala libre',
        '10 con choque · ≈ estimado · 1 sala libre',
        '12 con choque · ≈ estimado · 1 sala libre',
      ]);
    });

    it('si ninguna sala libre alcanza, lo avisa sin bloquear', async () => {
      await entrar((b) => (b === 1 ? [libre(9, 25, false), libre(14, 20, false)] : []));
      expect(limpio(celda(1))).toContain('⚠ Ninguna sala libre alcanza');
      expect(celda(1).querySelector('button.destino')!.classList).toContain('aviso');
      expect(textos('.sugerido .alerta')).toEqual([
        'Ninguna sala libre alcanza para su matrícula (Est.)',
      ]);
    });

    it('entre los sugeridos, los que tienen aviso van después de los demás', async () => {
      // La API pone primero Mi 1 - 2, pero ahí no cabe la matrícula.
      await entrar((b) => (b === 14 ? [libre(9, 25, false)] : [libre(4, 40, true)]));
      expect(textos('.sugerido b')).toEqual(['Lunes 3 - 4', 'Lunes 5 - 6', 'Miércoles 1 - 2']);
      expect(textos('.sugerido .alerta')).toEqual([
        'Ninguna sala libre alcanza para su matrícula (Est.)',
      ]);
      expect(pagina.querySelectorAll('.sugerido')[2].textContent).toContain('Ninguna sala libre');
    });
  });

  describe('la sala', () => {
    it('manda la matrícula, propone la primera que cabe y avisa «No cabe» sin bloquear', async () => {
      await abrir();
      pulsar(boton('Mover esta clase'));
      responder(pedido('alumnos-en-comun'), EN_COMUN);
      responder(pedido('sugerencias'), SUGERENCIAS);
      const salas = http.match((r) => r.url === `${API}/salas-libres`);
      expect(salas[0].request.params.toString()).toBe('bloque=14&columna=3&estudiantes=30');
      for (const p of salas) {
        const bloque = Number(p.request.params.get('bloque'));
        p.flush({ version: 2, bloque, salas: [libre(4, 40, true), libre(9, 25, false)] });
      }
      harness.detectChanges();
      elegir(14);
      responder(pedido('simular'), SIMULACION);
      expect(lista().value).toBe('4');
      expect([...lista().options].map(limpio)).toEqual([
        'Elige una sala',
        'IBC 2-C · capacidad 40',
        `${HTML} · capacidad 25 (no cabe)`,
      ]);
      expect(texto('app-panel-mover .campo + p')).toBe('Cabe: Est. 30, capacidad 40.');
      elegirOpcion('9');
      expect(texto('app-panel-mover .no-cabe')).toBe(
        'No cabe: Est. 30, capacidad 25. Se puede aplicar igual; quedará con sobrecupo.',
      );
      expect(bloqueado(boton('Aplicar movimiento'))).toBe(false);
      pulsar(boton('Aplicar movimiento'));
      const p = pedido('cambios');
      expect(p.request.body).toMatchObject({ cambio: { destino: 14, salaDestino: 9 } });
      p.flush({ codigo: 'x', mensaje: 'No.' }, { status: 500, statusText: 'x' });
      harness.detectChanges();
    });

    it('sin matrícula no la manda, no propone una sala y lo dice', async () => {
      await entrar(() => [libre(9, 25, true)], {
        catalogo: {
          ...ESCENARIO.catalogo,
          entradas: [{ ...CLASE, est: null }, ...ESCENARIO.catalogo.entradas.slice(1)],
        },
      });
      elegir(14);
      responder(pedido('simular'), SIMULACION);
      expect(lista().value).toBe('');
      elegirOpcion('9');
      expect(texto('app-panel-mover .campo + p')).toContain('no trae la matrícula (Est.)');
    });

    it('sin la capacidad de la sala, no la propone y lo dice', async () => {
      await entrar(() => [libre(14, null, true)]);
      elegir(14);
      responder(pedido('simular'), SIMULACION);
      expect(lista().value).toBe('');
      elegirOpcion('14');
      expect(texto('app-panel-mover .campo + p')).toBe(
        'La planilla no trae la capacidad de esa sala. Est. 30.',
      );
    });
  });

  describe('antes y después', () => {
    it('la diferencia de choques y cuántos cambian de paralelo, sin dividirlos otra vez', async () => {
      await entrar();
      elegir(14);
      responder(pedido('simular'), SIMULACION);
      expect(fila('Choques')).toEqual(['Choques', '12', '8,5', '-3,5']);
      expect(texto('app-panel-mover fieldset .ayuda')).toBe('Cambiarían de paralelo 4,5 alumnos.');

      pulsar(pagina.querySelectorAll<HTMLInputElement>('input[name=forma]')[1]);
      responder(pedido('simular'), {
        ...SIMULACION,
        forma: 'afectados',
        reubicados: 2,
        cambianDeParalelo: null,
      });
      expect(texto('app-panel-mover fieldset .ayuda')).toContain(
        'Cambiarían de paralelo 2 alumnos. Es solo para comparar',
      );
    });

    it('si no cambia nadie de paralelo, lo dice; si cambia uno, en singular', async () => {
      await entrar();
      elegir(14);
      responder(pedido('simular'), { ...SIMULACION, cambianDeParalelo: 0 });
      expect(texto('app-panel-mover fieldset .ayuda')).toBe('Ningún alumno cambiaría de paralelo.');
      // 0,95 se lee «1»: la palabra va con lo que se lee.
      elegir(1);
      responder(pedido('simular'), { ...SIMULACION, cambianDeParalelo: 0.95 });
      expect(texto('app-panel-mover fieldset .ayuda')).toBe('Cambiarían de paralelo 1 alumno.');
    });

    it('una verificación que llega tarde no pisa la del destino que se ve', async () => {
      await entrar();
      elegir(14);
      const viejo = pedido('simular');
      elegir(1); // la de 14 sigue en curso; la de 1 espera su turno
      responder(viejo, SIMULACION);
      expect(texto('app-panel-mover .caja.gris')).toContain('Lunes 3 - 4');
      expect(pagina.querySelector('app-panel-mover tbody')).toBeNull();
      expect(texto('app-panel-mover')).toContain('Verificando con la simulación completa');
      const nuevo = pedido('simular');
      expect(nuevo.request.body).toMatchObject({ destino: 1 });
      responder(nuevo, { ...SIMULACION, despues: cifras(10, 12), delta: 0, deltaChoques: 0 });
      expect(fila('Choques')).toEqual(['Choques', '12', '12', '0']);
      // La de 14 quedó guardada para su destino.
      expect(limpio(celda(14))).toContain('7 (-3) ✓ verificado');
    });
  });
});
