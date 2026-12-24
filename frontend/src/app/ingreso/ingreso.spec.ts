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
import { App } from '../app';
import { routes } from '../app.routes';
import { EscenarioService } from '../escenario/services/escenario.service';
import { API_URL } from '../shared/api-url';
import { Sesion } from '../shared/interfaces/sesion';
import { sesionInterceptor } from '../shared/interceptors/sesion.interceptor';
import { sesionDe } from '../shared/pruebas/cuenta';
import { SesionService } from '../shared/services/sesion.service';

registerLocaleData(localeEsCl);

const API = 'https://api.ejemplo.test';
const SESION = `${API}/sesion`;

/** Las otras pestañas. El de Node llega también a las pruebas que corren en otros hilos. */
class CanalFalso {
  static ultimo: CanalFalso;
  onmessage?: () => void;
  readonly avisos: unknown[] = [];
  constructor() {
    CanalFalso.ultimo = this;
  }
  postMessage(aviso: unknown): void {
    this.avisos.push(aviso);
  }
  close(): void {
    this.onmessage = undefined;
  }
}

/** La aplicación completa: la cabecera, las rutas con sus guards y el interceptor. */
describe('El ingreso', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<App>;
  let pagina: HTMLElement;

  // La primera carga diferida tarda más que unas vueltas.
  beforeAll(() =>
    Promise.all([
      import('./ingreso.routes'),
      import('./pages/ingreso-page/ingreso-page'),
      import('./pages/contrasena-page/contrasena-page'),
      import('../importar/pages/importar-page/importar-page'),
      import('../inicio/pages/inicio-page/inicio-page'),
      import('../prediccion/pages/prediccion-page/prediccion-page'),
      import('../profesores/pages/profesores-page/profesores-page'),
    ]),
  );

  beforeEach(() => {
    sessionStorage.clear();
    vi.stubGlobal('BroadcastChannel', CanalFalso);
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
    vi.unstubAllGlobals();
    pagina.remove();
    http.verify();
  });

  const limpio = (e: Element | null | undefined) =>
    (e?.textContent ?? '').replace(/\s+/g, ' ').trim();
  const texto = (selector = 'main') => limpio(pagina.querySelector(selector));
  const url = () => TestBed.inject(Router).url;
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => limpio(b) === nombre)!;
  /** Los guards y la carga diferida: `whenStable` esperaría los pedidos sin responder. */
  const vueltas = async () => {
    for (let i = 0; i < 10; i++) {
      await new Promise((r) => setTimeout(r));
      fixture.detectChanges();
    }
  };
  const pulsar = async (e: Element) => {
    (e as HTMLElement).click();
    await vueltas();
  };
  const escribir = (id: string, valor: string) => {
    const campo = pagina.querySelector<HTMLInputElement>(`#${id}`)!;
    campo.value = valor;
    campo.dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  const responder = async (pedido: TestRequest, cuerpo: object | null) => {
    pedido.flush(cuerpo);
    await vueltas();
  };
  const fallar = async (pedido: TestRequest, status: number, codigo: string, mensaje = 'Dice.') => {
    pedido.flush({ codigo, mensaje }, { status, statusText: 'x' });
    await vueltas();
  };
  const preguntan = () => http.expectOne({ method: 'GET', url: SESION });
  async function abrir(direccion: string, sesion: Sesion | null = null) {
    void TestBed.inject(Router).navigateByUrl(direccion);
    await vueltas();
    if (sesion) await responder(preguntan(), sesion);
    else await fallar(preguntan(), 401, 'sin_sesion');
  }
  async function entrar() {
    escribir('correo', ' ana@ejemplo.invalid ');
    escribir('contrasena', ' una frase larga ');
    await pulsar(boton('Ingresar'));
    return http.expectOne({ method: 'POST', url: SESION });
  }

  it.each([
    '/inicio',
    '/importar',
    '/horario?escenario=abc',
    '/prediccion',
    '/diagnosticos',
    '/profesores',
    '/consultas',
    '/cuentas',
    '/ingreso/contrasena',
  ])('sin sesión, %s lleva al ingreso', async (direccion) => {
    await abrir(direccion);
    expect(url()).toBe(`/ingreso?volver=${encodeURIComponent(direccion)}`);
    expect(texto('h1')).toBe('Ingresa a Programación docente');
    expect(pagina.querySelector('nav')).toBeNull();
    expect(pagina.querySelector('.cuenta')).toBeNull();
  });

  it('al entrar vuelve a la dirección pedida y la cabecera dice quién es', async () => {
    await abrir('/profesores?x=1');
    expect(document.activeElement).toBe(pagina.querySelector('#correo'));
    const p = await entrar();
    // La contraseña va tal como se escribió.
    expect(p.request.body).toEqual({
      correo: 'ana@ejemplo.invalid',
      contrasena: ' una frase larga ',
    });
    await responder(p, sesionDe('administrador'));
    expect(url()).toBe('/profesores?x=1');
    expect(texto('.cuenta')).toContain('administrador@ejemplo.invalid Administrador');
    expect(texto('nav')).toContain('Importar');
    // Nada de la sesión queda en el navegador.
    expect(JSON.stringify([{ ...localStorage }, { ...sessionStorage }])).toBe('[{},{}]');
  });

  it('con la sesión abierta, /ingreso sigue a donde iba y nunca fuera de la app', async () => {
    await abrir('/ingreso?volver=%2F%2Fotro.sitio', sesionDe('lector'));
    expect(url()).toBe('/inicio');
  });

  it('una dirección que no existe lleva a Inicio', async () => {
    await abrir('/no-existe', sesionDe('lector'));
    expect(url()).toBe('/inicio');
  });

  it('una contraseña equivocada dice el mensaje de la API y no borra el correo', async () => {
    await abrir('/ingreso');
    await fallar(
      await entrar(),
      401,
      'credenciales_invalidas',
      'El correo o la contraseña no son.',
    );
    expect(texto('form [role=alert]')).toBe('El correo o la contraseña no son.');
    expect(pagina.querySelector<HTMLInputElement>('#correo')!.value).toContain('ana@');
    expect(document.activeElement).toBe(pagina.querySelector('#contrasena'));
    expect(url()).toBe('/ingreso');
  });

  it('con demasiados intentos dice que una contraseña nueva no quita la espera', async () => {
    await abrir('/ingreso');
    await fallar(await entrar(), 429, 'demasiados_intentos', 'Espera 15 minutos.');
    expect(texto('form [role=alert]')).toBe(
      'Espera 15 minutos. Una contraseña nueva no quita esa espera.',
    );
  });

  it('si no se sabe quién entró, no deja pasar y se puede reintentar', async () => {
    void TestBed.inject(Router).navigateByUrl('/profesores');
    await vueltas();
    await fallar(preguntan(), 503, 'sin_base', 'Falta la base.');
    await fallar(preguntan(), 503, 'sin_base', 'Falta la base.'); // la del propio ingreso
    expect(texto('main [role=alert]')).toContain('Falta la base.');
    expect(pagina.querySelector('form')).toBeNull();
    await pulsar(boton('Reintentar'));
    await responder(preguntan(), sesionDe('lector'));
    expect(url()).toBe('/profesores');
  });

  it('si al reintentar no había nadie, el foco va al correo', async () => {
    void TestBed.inject(Router).navigateByUrl('/ingreso');
    await vueltas();
    await fallar(preguntan(), 503, 'sin_base');
    boton('Reintentar').focus();
    await pulsar(boton('Reintentar'));
    await fallar(preguntan(), 401, 'sin_sesion');
    expect(document.activeElement).toBe(pagina.querySelector('#correo'));
  });

  it('con un `volver` que el router no puede abrir, al entrar va a Inicio', async () => {
    await abrir('/ingreso?volver=' + encodeURIComponent('/horario(aux:x)'));
    await responder(await entrar(), sesionDe('lector'));
    expect(url()).toBe('/inicio');
  });

  it('«Mostrar» deja ver la contraseña', async () => {
    await abrir('/ingreso');
    const campo = pagina.querySelector<HTMLInputElement>('#contrasena')!;
    expect(campo.type).toBe('password');
    await pulsar(boton('Mostrar'));
    expect(campo.type).toBe('text');
    // El nombre accesible empieza con lo que se lee en el botón.
    expect(boton('Ocultar').getAttribute('aria-label')).toBe('Ocultar: Contraseña');
    await pulsar(boton('Ocultar'));
    expect(campo.type).toBe('password');
  });

  describe('cambiar la contraseña', () => {
    const PENDIENTE = sesionDe('lector', { debeCambiarContrasena: true });
    const llenar = async (repetida = 'otra frase larga') => {
      escribir('actual', 'la provisoria');
      escribir('nueva', 'otra frase larga');
      escribir('repetida', repetida);
      await pulsar(boton('Guardar la contraseña'));
    };
    const pedidoCambio = () => http.expectOne({ method: 'PUT', url: `${SESION}/contrasena` });

    it('la primera vez es obligatoria: ninguna pantalla se abre antes', async () => {
      await abrir('/profesores', PENDIENTE);
      expect(url()).toBe('/ingreso/contrasena?volver=%2Fprofesores');
      expect(texto('h1')).toBe('Elige tu contraseña');
      expect(pagina.querySelector('nav')).toBeNull();
      expect(limpio(pagina)).not.toContain('Cancelar');
      expect(boton('Salir')).toBeDefined();
      await TestBed.inject(Router).navigateByUrl('/inicio');
      expect(url()).toBe('/ingreso/contrasena?volver=%2Finicio');

      await llenar('otra cosa');
      expect(texto('form [role=alert]')).toBe('Las dos contraseñas nuevas no son iguales.');
      await llenar();
      const p = pedidoCambio();
      expect(p.request.body).toEqual({
        contrasenaActual: 'la provisoria',
        contrasenaNueva: 'otra frase larga',
      });
      await responder(p, sesionDe('lector'));
      expect(texto('h1')).toBe('Contraseña cambiada');
      expect(document.activeElement).toBe(pagina.querySelector('h1'));
      await pulsar(pagina.querySelector('main a.principal')!);
      expect(url()).toBe('/inicio');
    });

    it('desde la cabecera se puede cancelar, y un error es el de la API', async () => {
      await abrir('/profesores', sesionDe('lector'));
      await pulsar(boton('Cambiar contraseña'));
      expect(texto('h1')).toBe('Cambiar la contraseña');
      await llenar();
      await fallar(pedidoCambio(), 422, 'contrasena_actual_incorrecta', 'La actual no es esa.');
      expect(texto('form [role=alert]')).toBe('La actual no es esa.');
      expect(document.activeElement).toBe(pagina.querySelector('#actual'));
      await pulsar([...pagina.querySelectorAll('main a')].find((a) => limpio(a) === 'Cancelar')!);
      expect(url()).toBe('/profesores');
    });
  });

  describe('con la pantalla abierta', () => {
    const lectura = () => http.expectOne(`${API}/escenarios/abc/prediccion`);

    it('si la sesión terminó, cualquier pedido lleva al ingreso y se vuelve', async () => {
      await abrir('/prediccion?escenario=abc', sesionDe('lector'));
      await fallar(lectura(), 401, 'sin_sesion');
      expect(url()).toBe('/ingreso?volver=%2Fprediccion%3Fescenario%3Dabc');
      expect(texto('main [role=status]')).toContain('Tu sesión terminó');
      await responder(await entrar(), sesionDe('lector'));
      expect(url()).toBe('/prediccion?escenario=abc');
      await fallar(lectura(), 404, 'escenario_desconocido');
    });

    it('un 401 que llega como archivo también cierra', async () => {
      await abrir('/prediccion?escenario=abc', sesionDe('lector'));
      lectura().flush({}, { status: 401, statusText: 'x' });
      await vueltas();
      expect(url()).toContain('/ingreso?volver=');
    });

    it('si hay que cambiar la contraseña, lleva a cambiarla', async () => {
      await abrir('/prediccion?escenario=abc', sesionDe('lector'));
      await fallar(lectura(), 403, 'debe_cambiar_contrasena');
      expect(url()).toBe('/ingreso/contrasena?volver=%2Fprediccion%3Fescenario%3Dabc');
      expect(texto('h1')).toBe('Elige tu contraseña');
    });

    it('si la cuenta pasó a lector, deja de ofrecerle importar', async () => {
      await abrir('/prediccion?escenario=abc', sesionDe('administrador'));
      expect(texto('nav')).toContain('Importar');
      await fallar(lectura(), 403, 'sin_permiso');
      await responder(preguntan(), sesionDe('lector', { correo: 'administrador@ejemplo.invalid' }));
      expect(texto('nav')).not.toContain('Importar');
      expect(texto('.tipo')).toBe('Lector');
    });

    it('si pasa a lector en Importar, sale de esa pantalla', async () => {
      await abrir('/importar', sesionDe('administrador'));
      TestBed.inject(SesionService).revisar();
      await responder(preguntan(), sesionDe('lector', { correo: 'administrador@ejemplo.invalid' }));
      expect(url()).toBe('/inicio');
    });

    it('una respuesta atrasada de quien salió no cierra la sesión de quien entró', async () => {
      await abrir('/prediccion?escenario=abc', sesionDe('lector'));
      TestBed.inject(SesionService).actual.set(sesionDe('administrador'));
      await fallar(lectura(), 401, 'sin_sesion');
      expect(url()).toBe('/prediccion?escenario=abc');
    });
  });

  describe('con otra pestaña', () => {
    /** En la otra pestaña se entró o se salió. */
    const avisan = async () => {
      CanalFalso.ultimo.onmessage!();
      await vueltas();
    };

    it('avisa al entrar y al salir, sin datos', async () => {
      await abrir('/ingreso');
      expect(CanalFalso.ultimo.avisos).toEqual([]);
      await responder(await entrar(), sesionDe('lector'));
      expect(CanalFalso.ultimo.avisos).toEqual(['cambio']);
      await pulsar(boton('Salir'));
      http
        .expectOne({ method: 'DELETE', url: SESION })
        .flush(null, { status: 204, statusText: 'No Content' });
      expect(CanalFalso.ultimo.avisos).toEqual(['cambio', 'cambio']);
    });

    it('si allá se salió, aquí también', async () => {
      await abrir('/profesores', sesionDe('administrador'));
      await avisan();
      await fallar(preguntan(), 401, 'sin_sesion');
      expect(url()).toBe('/ingreso?volver=%2Fprofesores');
      expect(texto('main [role=status]')).toContain('Tu sesión terminó');
    });

    it('si allá entró otra persona, aquí se ve quién es y qué puede', async () => {
      await abrir('/importar', sesionDe('administrador'));
      expect(url()).toBe('/importar');
      await avisan();
      await responder(preguntan(), sesionDe('lector'));
      expect(texto('.cuenta')).toContain('lector@ejemplo.invalid Lector');
      expect(url()).toBe('/inicio');
    });

    it('si allá entró alguien que debe cambiar su contraseña, aquí tampoco se salta', async () => {
      await abrir('/profesores', sesionDe('administrador'));
      await avisan();
      await responder(preguntan(), sesionDe('lector', { debeCambiarContrasena: true }));
      expect(url()).toBe('/ingreso/contrasena?volver=%2Fprofesores');
    });

    describe('al cambiar la contraseña', () => {
      const ids = ['actual', 'nueva', 'repetida'];
      const campo = (id: string) => pagina.querySelector<HTMLInputElement>(`#${id}`)!;
      const entraOtra = async () => {
        await avisan();
        await responder(preguntan(), sesionDe('lector'));
      };

      it('los campos son nuevos: «Rehacer» no devuelve lo que escribió la primera', async () => {
        await abrir('/ingreso/contrasena', sesionDe('administrador'));
        ids.forEach((id) => escribir(id, `secreta ${id}`));
        await pulsar(boton('Mostrar'));
        await pulsar(boton('Guardar la contraseña'));
        expect(texto('form [role=alert]')).toContain('no son iguales');
        const antes = ids.map(campo);
        await entraOtra();
        expect(url()).toBe('/ingreso/contrasena');
        expect(antes.map((c) => c.isConnected)).toEqual([false, false, false]);
        expect(ids.map((id) => campo(id).value)).toEqual(['', '', '']);
        expect(ids.map((id) => campo(id).type)).toEqual(['password', 'password', 'password']);
        expect(texto('form [role=alert]')).toBe('');
        expect(document.activeElement).toBe(campo('actual'));
        // Tampoco se manda lo de la primera.
        pagina.querySelector('form')!.dispatchEvent(new Event('submit'));
        expect(http.expectOne({ method: 'PUT' }).request.body).toEqual({
          contrasenaActual: '',
          contrasenaNueva: '',
        });
      });

      it('un pedido en curso de la primera no cambia lo que ve la segunda', async () => {
        await abrir('/ingreso/contrasena', sesionDe('administrador'));
        ids.forEach((id) => escribir(id, 'una frase larga'));
        await pulsar(boton('Guardar la contraseña'));
        const pedido = http.expectOne({ method: 'PUT' });
        await entraOtra();
        expect(pedido.cancelled).toBe(true);
        expect(boton('Guardar la contraseña')).toBeDefined();
        expect(texto('.cuenta')).toContain('lector@ejemplo.invalid');
      });

      it('la segunda no lee que su contraseña ya se cambió', async () => {
        await abrir('/ingreso/contrasena', sesionDe('administrador'));
        ids.forEach((id) => escribir(id, 'una frase larga'));
        await pulsar(boton('Guardar la contraseña'));
        await responder(http.expectOne({ method: 'PUT' }), sesionDe('administrador'));
        expect(texto('h1')).toBe('Contraseña cambiada');
        await entraOtra();
        expect(texto('h1')).toBe('Cambiar la contraseña');
      });

      it('si sigue la misma cuenta, no se pierde lo escrito', async () => {
        await abrir('/ingreso/contrasena', sesionDe('administrador'));
        escribir('actual', 'a medio escribir');
        await avisan();
        await responder(
          preguntan(),
          sesionDe('lector', { correo: 'administrador@ejemplo.invalid' }),
        );
        expect(campo('actual').value).toBe('a medio escribir');
      });
    });

    it('si allá se entró, el ingreso de aquí sigue a donde iba', async () => {
      await abrir('/profesores');
      await avisan();
      await responder(preguntan(), sesionDe('lector'));
      expect(url()).toBe('/profesores');
    });

    it('con dos avisos seguidos (salir y entrar) vale la última respuesta', async () => {
      await abrir('/profesores', sesionDe('administrador'));
      await avisan();
      const primera = preguntan();
      await avisan();
      expect(primera.cancelled).toBe(true);
      await responder(preguntan(), sesionDe('lector'));
      expect(texto('.tipo')).toBe('Lector');
    });

    it('sin conexión no se pierde la sesión que se conocía', async () => {
      await abrir('/profesores', sesionDe('administrador'));
      await avisan();
      preguntan().error(new ProgressEvent('error'));
      await vueltas();
      expect(texto('.cuenta')).toContain('administrador@ejemplo.invalid');
      expect(url()).toBe('/profesores');
    });

    it('una respuesta de antes de salir no vuelve a abrir la sesión', async () => {
      await abrir('/profesores', sesionDe('administrador'));
      await avisan();
      const atrasada = preguntan();
      await pulsar(boton('Salir'));
      http
        .expectOne({ method: 'DELETE', url: SESION })
        .flush(null, { status: 204, statusText: 'No Content' });
      await responder(atrasada, sesionDe('administrador'));
      expect(TestBed.inject(SesionService).actual()).toBeNull();
      expect(url()).toBe('/ingreso');
    });
  });

  it('un lector que abre /importar llega a Inicio', async () => {
    await abrir('/importar', sesionDe('lector'));
    expect(url()).toBe('/inicio');
  });

  it('«Salir» cierra en el servidor y olvida el último horario', async () => {
    await abrir('/profesores', sesionDe('lector'));
    TestBed.inject(EscenarioService).ultimo.set('abc');
    await vueltas();
    expect(sessionStorage.getItem('docencia.ultimo')).toBe('abc');
    await pulsar(boton('Salir'));
    const p = http.expectOne({ method: 'DELETE', url: SESION });
    p.flush(null, { status: 204, statusText: 'No Content' });
    await vueltas();
    expect(url()).toBe('/ingreso');
    expect(sessionStorage.getItem('docencia.ultimo')).toBeNull();
    expect(TestBed.inject(EscenarioService).ultimo()).toBeUndefined();
    expect(texto()).not.toContain('Tu sesión terminó');
  });

  it('si no se pudo salir, dice que la sesión sigue abierta', async () => {
    await abrir('/profesores', sesionDe('lector'));
    await pulsar(boton('Salir'));
    http.expectOne({ method: 'DELETE', url: SESION }).error(new ProgressEvent('error'));
    await vueltas();
    expect(limpio(pagina.querySelector('.falla'))).toContain('Tu sesión sigue abierta');
    expect(url()).toBe('/profesores');
    // Si después la sesión termina sola, ese aviso ya no es cierto.
    TestBed.inject(SesionService).terminar();
    await vueltas();
    expect(pagina.querySelector('.falla')).toBeNull();
  });
});
