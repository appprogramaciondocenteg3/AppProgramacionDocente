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
import { Cuenta } from '../../interfaces/cuenta';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test';
const CUENTAS = `${API}/cuentas`;
const SECRETA = 'una frase secreta';

const cuenta = (id: number, correo: string, cambios: Partial<Cuenta> = {}): Cuenta => ({
  id,
  correo,
  tipo: 'lector',
  activa: true,
  debeCambiarContrasena: false,
  creada: '2026-12-22T12:00:00+00:00',
  ...cambios,
});
/** La de quien está mirando: el mismo correo que `sesionDe('administrador')`. */
const PROPIA = cuenta(1, 'administrador@ejemplo.invalid', { tipo: 'administrador' });
const LECTORA = cuenta(2, 'lectora@ejemplo.invalid', { debeCambiarContrasena: true });
const INACTIVA = cuenta(3, 'antigua@ejemplo.invalid', { activa: false });

/** Con la aplicación completa: el menú, los guards y la pantalla. */
describe('Cuentas', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<App>;
  let pagina: HTMLElement;

  beforeAll(() =>
    Promise.all([
      import('./cuentas-page'),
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
  const fila = (id: number) => pagina.querySelector(`#cuenta-${id}`)!.closest('li')!;
  const formulario = () => pagina.querySelector('app-cuenta-nueva')!;
  const boton = (dentro: Element, nombre: string) =>
    [...dentro.querySelectorAll('button')].find((b) => limpio(b) === nombre)!;
  const pulsar = async (dentro: Element, nombre: string) => {
    boton(dentro, nombre).click();
    await vueltas();
  };
  const campo = (id: string) => pagina.querySelector<HTMLInputElement>(`#${id}`)!;
  const escribir = (id: string, valor: string) => {
    campo(id).value = valor;
    campo(id).dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  const responder = async (pedido: TestRequest, cuerpo: object) => {
    pedido.flush(cuerpo);
    await vueltas();
  };
  const fallar = async (pedido: TestRequest, status: number, codigo: string, mensaje: string) => {
    pedido.flush({ codigo, mensaje }, { status, statusText: 'x' });
    await vueltas();
  };
  const pide = (method: string, direccion = CUENTAS) => http.expectOne({ method, url: direccion });
  const correos = () => [...pagina.querySelectorAll('li h3')].map(limpio);

  async function ir(direccion: string, sesion: Sesion) {
    TestBed.inject(SesionService).actual.set(sesion);
    void TestBed.inject(Router).navigateByUrl(direccion);
    await vueltas();
  }
  async function abrir(cuentas = [PROPIA, INACTIVA, LECTORA]) {
    await ir('/cuentas', sesionDe('administrador'));
    await responder(pide('GET'), { cuentas });
  }
  async function llenar(correo = 'nueva@ejemplo.invalid') {
    escribir('correo-nuevo', correo);
    escribir('contrasena-inicial', SECRETA);
    await pulsar(formulario(), 'Crear la cuenta');
  }

  describe('quién entra', () => {
    it('un administrador ve la pestaña y la lista', async () => {
      await abrir();
      expect(limpio(pagina.querySelector('nav [aria-current]'))).toBe('Cuentas');
      expect(correos()).toEqual([PROPIA.correo, INACTIVA.correo, LECTORA.correo]);
      expect(limpio(pagina.querySelector('.cifras'))).toBe(
        '1 administrador 1 lector 1 desactivada',
      );
      expect(limpio(fila(1))).toContain(
        'Administrador Tu cuenta Creada el 22 de diciembre de 2026',
      );
      expect(limpio(fila(2))).toContain('Lector Debe cambiar su contraseña');
      expect(limpio(fila(3))).toContain('Desactivada');
    });

    it('un lector no ve la pestaña, y su dirección lo lleva a Inicio sin pedir nada', async () => {
      await ir('/cuentas', sesionDe('lector'));
      expect(url()).toBe('/inicio');
      expect(limpio(pagina.querySelector('nav'))).not.toContain('Cuentas');
    });

    it('decide el permiso de la API, no el tipo de cuenta', async () => {
      const permisos = { editar: true, administrarCuentas: false, usarConsultas: true };
      await ir('/cuentas', sesionDe('administrador', { permisos }));
      expect(url()).toBe('/inicio');
      expect(limpio(pagina.querySelector('nav'))).not.toContain('Cuentas');
    });

    it('si la lista no se puede leer lo dice, y «Actualizar» vuelve a pedirla', async () => {
      await ir('/cuentas', sesionDe('administrador'));
      await fallar(pide('GET'), 500, 'cuentas_ilegibles', 'No se pudo leer.');
      expect(limpio(pagina.querySelector('main'))).toContain(
        'No se pudieron leer las cuentas. No se pudo leer.',
      );
      await pulsar(pagina, 'Actualizar');
      await responder(pide('GET'), { cuentas: [PROPIA] });
      expect(correos()).toEqual([PROPIA.correo]);
      expect(limpio(pagina.querySelector('main'))).not.toContain('No se pudieron');
    });
  });

  describe('crear', () => {
    it('si la lista no se pudo leer, crear una cuenta no inventa una lista', async () => {
      await ir('/cuentas', sesionDe('administrador'));
      await fallar(pide('GET'), 500, 'cuentas_ilegibles', 'No se pudo leer.');
      await llenar();
      await responder(pide('POST'), cuenta(4, 'nueva@ejemplo.invalid'));
      expect(limpio(formulario())).toContain('Cuenta creada: nueva@ejemplo.invalid.');
      expect(correos()).toEqual([]);
      expect(pagina.querySelector('.cifras')).toBeNull();
      expect(limpio(pagina.querySelector('main'))).toContain('No se pudieron leer las cuentas.');
    });

    it('crea un lector, lo pone en su lugar y no deja la contraseña en ninguna parte', async () => {
      await abrir();
      await pulsar(formulario(), 'Mostrar');
      expect(campo('contrasena-inicial').type).toBe('text');
      await llenar('beto@ejemplo.invalid');
      const p = pide('POST');
      expect(p.request.body).toEqual({
        correo: 'beto@ejemplo.invalid',
        tipo: 'lector',
        contrasena: SECRETA,
      });
      expect(limpio(formulario())).toContain('Creando…');
      await responder(p, cuenta(4, 'beto@ejemplo.invalid', { debeCambiarContrasena: true }));

      expect(correos()).toEqual([
        PROPIA.correo,
        INACTIVA.correo,
        'beto@ejemplo.invalid',
        LECTORA.correo,
      ]);
      expect(limpio(formulario())).toContain('Cuenta creada: beto@ejemplo.invalid.');
      expect(campo('correo-nuevo').value).toBe('');
      expect(campo('contrasena-inicial').value).toBe('');
      expect(campo('contrasena-inicial').type).toBe('password');
      expect(document.activeElement).toBe(campo('correo-nuevo'));
      expect(pagina.innerHTML).not.toContain(SECRETA);
      const guardado = JSON.stringify([{ ...localStorage }, { ...sessionStorage }]);
      expect(guardado).not.toContain(SECRETA);
    });

    it('después de crearla los campos son nuevos: «Rehacer» no devuelve la contraseña', async () => {
      const ids = ['correo-nuevo', 'contrasena-inicial'];
      await abrir();
      const antes = ids.map(campo);
      await llenar();
      await responder(pide('POST'), cuenta(4, 'nueva@ejemplo.invalid'));
      expect(antes.map((c) => c.isConnected)).toEqual([false, false]);
      expect(ids.map((id) => campo(id).value)).toEqual(['', '']);
    });

    it('crea un administrador, y la siguiente vuelve a partir como lector', async () => {
      await abrir();
      const radio = (valor: string) =>
        pagina.querySelector<HTMLInputElement>(`input[type=radio][value=${valor}]`)!;
      radio('administrador').click();
      await llenar();
      const p = pide('POST');
      expect(p.request.body.tipo).toBe('administrador');
      await responder(p, cuenta(4, 'nueva@ejemplo.invalid', { tipo: 'administrador' }));
      expect(radio('lector').checked).toBe(true);
    });

    it('un correo repetido muestra el mensaje de la API y conserva lo escrito', async () => {
      await abrir();
      await llenar(LECTORA.correo);
      await fallar(pide('POST'), 409, 'correo_repetido', 'Ya hay una cuenta con ese correo.');
      expect(limpio(formulario().querySelector('[role=alert]'))).toBe(
        'Ya hay una cuenta con ese correo.',
      );
      expect(campo('correo-nuevo').value).toBe(LECTORA.correo);
      expect(campo('contrasena-inicial').value).toBe(SECRETA);
      expect(document.activeElement).toBe(campo('correo-nuevo'));
      expect(correos()).toHaveLength(3);
    });

    it('con una contraseña que no sirve, el foco va a ella', async () => {
      await abrir();
      await llenar();
      await fallar(pide('POST'), 422, 'contrasena_invalida', 'Entre 10 y 200.');
      expect(document.activeElement).toBe(campo('contrasena-inicial'));
    });

    it('sin respuesta, avisa que la cuenta pudo crearse', async () => {
      await abrir();
      await llenar();
      pide('POST').error(new ProgressEvent('error'));
      await vueltas();
      expect(limpio(formulario().querySelector('[role=alert]'))).toContain(
        'Se cortó la conexión o el servidor no respondió bien. Puede que la cuenta se haya creado: pulsa «Actualizar»',
      );
    });

    it('dos clics mandan un solo pedido, y mientras tanto no se cambia otra cuenta', async () => {
      await abrir();
      await llenar();
      boton(formulario(), 'Creando…').click();
      await pulsar(fila(2), 'Desactivar');
      expect(pagina.querySelector('.panel')).toBeNull();
      await responder(pide('POST'), cuenta(4, 'nueva@ejemplo.invalid'));
    });
  });

  describe('cambiar una cuenta', () => {
    it('desactivar pide confirmación, y cancelar no manda nada', async () => {
      await abrir();
      await pulsar(fila(2), 'Desactivar');
      expect(limpio(fila(2))).toContain('¿Desactivar lectora@ejemplo.invalid?');
      expect(document.activeElement).toBe(fila(2).querySelector('.panel'));
      http.expectNone(`${CUENTAS}/2`);
      await pulsar(fila(2), 'Cancelar');
      expect(document.activeElement).toBe(boton(fila(2), 'Desactivar'));

      await pulsar(fila(2), 'Desactivar');
      await pulsar(fila(2), 'Sí, desactivar');
      const p = pide('PATCH', `${CUENTAS}/2`);
      expect(p.request.body).toEqual({ activa: false });
      // Ya se mandó: «Cancelar» no puede aparentar que lo detuvo.
      await pulsar(fila(2), 'Cancelar');
      expect(limpio(fila(2))).toContain('Desactivando…');
      await responder(p, { ...LECTORA, activa: false });
      expect(limpio(fila(2))).toContain('Cuenta desactivada: se cerraron sus sesiones.');
      expect(fila(2).querySelector('.panel')).toBeNull();
      expect(document.activeElement).toBe(pagina.querySelector('#cuenta-2'));
    });

    it('reactivar', async () => {
      await abrir();
      await pulsar(fila(3), 'Reactivar');
      const p = pide('PATCH', `${CUENTAS}/3`);
      expect(p.request.body).toEqual({ activa: true });
      await responder(p, { ...INACTIVA, activa: true });
      expect(limpio(fila(3))).toContain('Cuenta reactivada');
      expect(boton(fila(3), 'Desactivar')).toBeDefined();
    });

    it('reactivar con una contraseña a medio escribir no dice que la guarda', async () => {
      await abrir();
      await pulsar(fila(3), 'Contraseña nueva');
      escribir('contrasena-nueva', SECRETA);
      await pulsar(fila(3), 'Reactivar');
      expect(boton(fila(3), 'Reactivando…')).toBeDefined();
      expect(limpio(fila(3))).not.toContain('Guardando…');
      expect(campo('contrasena-nueva')).toBeNull();
      await responder(pide('PATCH', `${CUENTAS}/3`), { ...INACTIVA, activa: true });
      expect(limpio(fila(3))).toContain('Cuenta reactivada');
    });

    it('cambiar el tipo', async () => {
      await abrir();
      await pulsar(fila(2), 'Pasar a administrador');
      await pulsar(fila(2), 'Sí, pasar a administrador');
      const p = pide('PATCH', `${CUENTAS}/2`);
      expect(p.request.body).toEqual({ tipo: 'administrador' });
      await responder(p, { ...LECTORA, tipo: 'administrador' });
      expect(limpio(fila(2))).toContain('Ahora es administrador.');
      expect(limpio(fila(3))).not.toContain('Ahora es administrador.');
      expect(limpio(pagina.querySelector('.cifras'))).toContain('2 administradores');
    });

    it('una contraseña nueva dice que no quita la espera, y no queda en la página', async () => {
      await abrir();
      await pulsar(fila(2), 'Contraseña nueva');
      expect(limpio(fila(2))).toContain('una contraseña nueva no quita esa espera');
      expect(campo('contrasena-nueva').type).toBe('password');
      expect(document.activeElement).toBe(campo('contrasena-nueva'));
      escribir('contrasena-nueva', 'corta');
      boton(fila(2), 'Poner la contraseña').focus();
      await pulsar(fila(2), 'Poner la contraseña');
      await fallar(
        pide('PUT', `${CUENTAS}/2/contrasena`),
        422,
        'contrasena_invalida',
        'Entre 10 y 200.',
      );
      expect(limpio(fila(2).querySelector('[role=alert]'))).toBe('Entre 10 y 200.');
      expect(document.activeElement).toBe(campo('contrasena-nueva'));

      escribir('contrasena-nueva', SECRETA);
      await pulsar(fila(2), 'Poner la contraseña');
      const p = pide('PUT', `${CUENTAS}/2/contrasena`);
      expect(p.request.body).toEqual({ contrasena: SECRETA });
      await responder(p, LECTORA);
      expect(campo('contrasena-nueva')).toBeNull();
      expect(limpio(fila(2))).toContain('Contraseña guardada.');
      await pulsar(fila(2), 'Contraseña nueva');
      expect(campo('contrasena-nueva').value).toBe('');
    });

    it('lo escrito para una cuenta no pasa al panel de otra', async () => {
      await abrir();
      await pulsar(fila(2), 'Contraseña nueva');
      escribir('contrasena-nueva', SECRETA);
      await pulsar(fila(3), 'Contraseña nueva');
      expect(pagina.querySelectorAll('.panel')).toHaveLength(1);
      expect(campo('contrasena-nueva').value).toBe('');
      escribir('contrasena-nueva', 'otra frase larga');
      await pulsar(fila(3), 'Poner la contraseña');
      const p = pide('PUT', `${CUENTAS}/3/contrasena`);
      expect(p.request.body).toEqual({ contrasena: 'otra frase larga' });
      await responder(p, INACTIVA);
    });

    it('el error de un panel no queda al cancelar ni bajo el siguiente', async () => {
      await abrir();
      await pulsar(fila(2), 'Contraseña nueva');
      escribir('contrasena-nueva', 'corta');
      await pulsar(fila(2), 'Poner la contraseña');
      await fallar(
        pide('PUT', `${CUENTAS}/2/contrasena`),
        422,
        'contrasena_invalida',
        'Entre 10 y 200.',
      );
      await pulsar(fila(2), 'Desactivar');
      expect(limpio(fila(2).querySelector('[role=alert]'))).toBe('');
    });

    it('sin respuesta, avisa que el cambio pudo hacerse, y nada cambia en la lista', async () => {
      await abrir();
      await pulsar(fila(2), 'Desactivar');
      await pulsar(fila(2), 'Sí, desactivar');
      pide('PATCH', `${CUENTAS}/2`).error(new ProgressEvent('error'));
      await vueltas();
      expect(limpio(fila(2).querySelector('[role=alert]'))).toContain(
        'Se cortó la conexión o el servidor no respondió bien. Puede que el cambio se haya hecho: pulsa «Actualizar» antes de repetirlo.',
      );
      expect(limpio(fila(2))).not.toContain('Desactivada');
    });

    it('una respuesta que no es una cuenta es una falla, no una fila vacía', async () => {
      await abrir();
      await pulsar(fila(3), 'Reactivar');
      await responder(pide('PATCH', `${CUENTAS}/3`), { listo: true });
      expect(limpio(fila(3).querySelector('[role=alert]'))).toContain('no reconoce');
      expect(correos()).toHaveLength(3);
    });

    it('«Actualizar» cierra el panel y olvida la contraseña escrita', async () => {
      await abrir();
      await pulsar(fila(2), 'Contraseña nueva');
      escribir('contrasena-nueva', SECRETA);
      await pulsar(pagina, 'Actualizar');
      expect(pagina.querySelector('.panel')).toBeNull();
      await responder(pide('GET'), { cuentas: [PROPIA, INACTIVA, LECTORA] });
      await pulsar(fila(2), 'Contraseña nueva');
      expect(campo('contrasena-nueva').value).toBe('');
    });

    it('el último administrador ve el mensaje de la API y nada cambia', async () => {
      await abrir();
      await pulsar(fila(1), 'Desactivar');
      await pulsar(fila(1), 'Sí, desactivar');
      await fallar(
        pide('PATCH', `${CUENTAS}/1`),
        409,
        'ultimo_administrador',
        'Es el último administrador activo.',
      );
      expect(limpio(fila(1).querySelector('[role=alert]'))).toBe(
        'Es el último administrador activo.',
      );
      expect(limpio(fila(1))).not.toContain('Desactivada');
      expect(url()).toBe('/cuentas');
    });
  });

  describe('otra persona entra en otra pestaña', () => {
    const OTRA = 'otra@ejemplo.invalid';
    const entra = async () => {
      TestBed.inject(SesionService).revisar();
      await responder(pide('GET', `${API}/sesion`), sesionDe('administrador', { correo: OTRA }));
    };

    it('no recibe lo que la primera estaba escribiendo, y la lista se lee de nuevo', async () => {
      await abrir();
      escribir('correo-nuevo', 'nueva@ejemplo.invalid');
      escribir('contrasena-inicial', SECRETA);
      await pulsar(fila(2), 'Contraseña nueva');
      escribir('contrasena-nueva', SECRETA);
      await entra();
      expect(url()).toBe('/cuentas');
      expect(pagina.querySelector('.panel')).toBeNull();
      expect(campo('correo-nuevo').value).toBe('');
      expect(campo('contrasena-inicial').value).toBe('');
      await responder(pide('GET'), {
        cuentas: [PROPIA, cuenta(5, OTRA, { tipo: 'administrador' })],
      });
      expect(limpio(fila(5))).toContain('Tu cuenta');
      expect(limpio(fila(1))).not.toContain('Tu cuenta');
    });

    it('sus campos son nuevos: «Rehacer» no devuelve lo que escribió la primera', async () => {
      const ids = ['correo-nuevo', 'contrasena-inicial', 'contrasena-nueva'];
      await abrir();
      await pulsar(fila(2), 'Contraseña nueva');
      ids.forEach((id) => escribir(id, SECRETA));
      const antes = ids.map(campo);
      await entra();
      await responder(pide('GET'), { cuentas: [PROPIA, LECTORA] });
      expect(antes.map((c) => c.isConnected)).toEqual([false, false, false]);
      await pulsar(fila(2), 'Contraseña nueva');
      expect(ids.map((id) => campo(id).value)).toEqual(['', '', '']);
    });

    it('un pedido en curso de la primera no deja la pantalla ocupada', async () => {
      await abrir();
      await llenar();
      const p = pide('POST');
      await entra();
      expect(p.cancelled).toBe(true);
      await responder(pide('GET'), { cuentas: [PROPIA] });
      await llenar();
      await responder(pide('POST'), cuenta(4, 'nueva@ejemplo.invalid'));
    });
  });

  describe('la propia cuenta', () => {
    it('no ofrece ponerse una contraseña: cerraría la sesión', async () => {
      await abrir();
      expect(boton(fila(1), 'Contraseña nueva')).toBeUndefined();
      expect(boton(fila(2), 'Contraseña nueva')).toBeDefined();
    });

    it('al pasarse a lector sale de la pantalla y la pestaña desaparece', async () => {
      await abrir();
      await pulsar(fila(1), 'Pasar a lector');
      expect(limpio(fila(1))).toContain('Solo podrás mirar y saldrás de esta pantalla.');
      await pulsar(fila(1), 'Sí, pasar a lector');
      await responder(pide('PATCH', `${CUENTAS}/1`), { ...PROPIA, tipo: 'lector' });
      await responder(pide('GET', `${API}/sesion`), sesionDe('lector', { correo: PROPIA.correo }));
      expect(url()).toBe('/inicio');
      expect(limpio(pagina.querySelector('nav'))).not.toContain('Cuentas');
    });

    it('al desactivarse llega al ingreso', async () => {
      await abrir();
      await pulsar(fila(1), 'Desactivar');
      expect(limpio(fila(1))).toContain('Tu sesión se cerrará y no podrás volver a entrar');
      await pulsar(fila(1), 'Sí, desactivar');
      await responder(pide('PATCH', `${CUENTAS}/1`), { ...PROPIA, activa: false });
      await fallar(pide('GET', `${API}/sesion`), 401, 'sin_sesion', 'Sin sesión.');
      expect(url()).toBe('/ingreso?volver=%2Fcuentas');
    });
  });
});
