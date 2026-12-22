import { registerLocaleData } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { API_URL } from '../../../shared/api-url';
import { Aviso, Informe } from '../../../escenario/interfaces/informe';
import { Resumen } from '../../../escenario/interfaces/importacion';
import { ImportarPage } from './importar-page';
import { conCuenta } from '../../../shared/pruebas/cuenta';

registerLocaleData(localeEsCl);

// Datos inventados, con la forma de la respuesta a fixtures/importacion-a/planilla.xlsx.
const aviso = (datos: Partial<Aviso>): Aviso => ({
  nivel: 'advertencia',
  codigo: 'x',
  hoja: 'HorariosYSalas',
  celda: 'A1',
  mensaje: 'Mensaje.',
  texto: '',
  ...datos,
});

const INFORME: Informe = {
  cargada: true,
  errores: [],
  avisos: [
    aviso({
      nivel: 'salto_fila',
      codigo: 'tipo_invalido',
      hoja: 'MALLAS',
      celda: 'C9',
      mensaje: 'Otro tipo.',
      texto: 'cuatro',
    }),
    aviso({
      nivel: 'salto_clase',
      codigo: 'paralelo_invalido',
      celda: 'D4',
      mensaje: 'Paralelo mal escrito.',
      texto: 'FIN100-1401',
    }),
    aviso({
      codigo: 'bloque_faltante',
      celda: '',
      mensaje: 'Faltan las filas de estos bloques: Lu 5 - 6.',
    }),
  ],
  hojas: [
    { hoja: 'MALLAS', filasCargadas: 6, filasSaltadas: 2 },
    {
      hoja: 'HorariosYSalas',
      filasCargadas: 33,
      filasSaltadas: 3,
      clasesCargadas: 18,
      clasesSaltadas: 5,
    },
  ],
  hojasNoLeidas: ['PREDICCION', 'Tabla horarios'],
  aprobacion: {
    probAprob: {
      cambios: [
        {
          clave: 'AAA1001',
          carrera: 'ICI',
          antes: 0.804,
          nuevo: 0.6,
          cursos: ['AAA1001', 'XAA1001'],
        },
        { clave: 'BBB2002', carrera: 'ICI', antes: '', nuevo: 0.9, cursos: ['BBB2002'] },
      ],
      sinDato: ['CCC3003'],
    },
    paralelos: null,
  },
};

const RESUMEN: Resumen = {
  bloques: 32,
  salas: 4,
  clases: 18,
  paralelos: 11,
  asignaturas: 9,
  servicio: 1,
  reservas: 1,
  filasMallas: 6,
  filasAlumnos: 1234,
};

const detenida = (...errores: Partial<Aviso>[]) => ({
  cargada: false,
  informe: {
    cargada: false,
    errores: errores.map((e) => aviso({ nivel: 'error', hoja: '', celda: '', ...e })),
    avisos: [],
    hojas: [],
    hojasNoLeidas: [],
    aprobacion: null,
  },
});

describe('Importar', () => {
  let fixture: ComponentFixture<ImportarPage>;
  let http: HttpTestingController;
  let pagina: HTMLElement;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [ImportarPage],
      providers: [
        conCuenta('administrador'),
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: API_URL, useValue: 'https://api.ejemplo.test' },
        { provide: LOCALE_ID, useValue: 'es-CL' },
      ],
    });
    fixture = TestBed.createComponent(ImportarPage);
    http = TestBed.inject(HttpTestingController);
    pagina = fixture.nativeElement;
    fixture.detectChanges();
  });

  afterEach(() => http.verify());

  const texto = () => pagina.textContent!.replace(/\s+/g, ' ');
  /** Lo que lee en voz alta un lector de pantalla cuando cambia el resultado. */
  const anuncio = () =>
    pagina.querySelector('[role=status]')!.textContent!.replace(/\s+/g, ' ').trim();
  const boton = (nombre: string) =>
    [...pagina.querySelectorAll('button')].find((b) => b.textContent!.includes(nombre));

  function elegir(nombre = 'planilla.xlsx'): File {
    const archivo = new File(['contenido inventado'], nombre);
    const entrada = pagina.querySelector<HTMLInputElement>('input[type=file]')!;
    Object.defineProperty(entrada, 'files', { value: [archivo], configurable: true });
    entrada.dispatchEvent(new Event('change'));
    fixture.detectChanges();
    return archivo;
  }

  function subir() {
    elegir();
    boton('Importar planilla')!.click();
    fixture.detectChanges();
    return http.expectOne('https://api.ejemplo.test/escenarios/importar');
  }

  function responder(cuerpo: object | string, status = 200) {
    subir().flush(cuerpo, { status, statusText: 'x' });
    fixture.detectChanges();
  }

  it('no deja importar sin un archivo', () => {
    expect(boton('Importar planilla')).toBeUndefined();
  });

  it('envía el archivo en el campo «archivo» a la dirección configurada', () => {
    const peticion = subir();
    expect(peticion.request.method).toBe('POST');
    const formulario = peticion.request.body as FormData;
    expect([...formulario.keys()]).toEqual(['archivo']);
    expect((formulario.get('archivo') as File).name).toBe('planilla.xlsx');
    peticion.flush({ cargada: true, informe: INFORME, resumen: RESUMEN, escenarioId: 'abc123' });
  });

  it('mientras sube no se envía dos veces y el botón conserva el foco', () => {
    elegir();
    const importar = boton('Importar planilla')!;
    importar.focus();
    importar.click();
    importar.click(); // antes de redibujar
    fixture.detectChanges();
    importar.click();
    const peticion = http.expectOne('https://api.ejemplo.test/escenarios/importar');
    // Con `disabled`, el navegador le quita el foco al botón y quien usa teclado lo pierde.
    expect(importar.disabled).toBe(false);
    expect(importar.getAttribute('aria-disabled')).toBe('true');
    expect(document.activeElement).toBe(importar);
    peticion.flush({ cargada: true, informe: INFORME, resumen: RESUMEN, escenarioId: 'abc123' });
    fixture.detectChanges();
    expect(importar.getAttribute('aria-disabled')).toBeNull();
    expect(anuncio()).toBe('Planilla cargada');
  });

  describe('200', () => {
    beforeEach(() =>
      responder({ cargada: true, informe: INFORME, resumen: RESUMEN, escenarioId: 'abc123' }),
    );

    it('muestra el resumen con formato chileno', () => {
      expect(pagina.querySelector('h2')!.textContent).toBe('Planilla cargada');
      const cifras = [...pagina.querySelectorAll('.cifras div')].map((d) => [
        d.querySelector('dt')!.textContent,
        d.querySelector('dd')!.textContent,
      ]);
      expect(cifras).toContainEqual(['Clases', '18']);
      expect(cifras).toContainEqual(['Filas de ALUMNOS', '1.234']);
    });

    it('ofrece ver la semana del escenario que se creó', () => {
      const enlace = [...pagina.querySelectorAll('a')].find((a) =>
        a.textContent!.includes('Ver la semana'),
      )!;
      expect(enlace.getAttribute('href')).toBe('/horario?escenario=abc123');
    });

    it('agrupa los avisos por hoja, con celda, mensaje y valor leído', () => {
      const hojas = [...pagina.querySelectorAll('.hoja')];
      expect(hojas.map((h) => h.querySelector('h3')!.textContent)).toEqual([
        'MALLAS',
        'HorariosYSalas',
      ]);
      const primero = hojas[1].querySelector('.aviso')!;
      expect(primero.querySelector('.celda')!.textContent).toBe('D4');
      expect(primero.textContent).toContain('Paralelo mal escrito.');
      expect(primero.textContent).toContain('«FIN100-1401»');
      expect(primero.querySelector('.nivel')!.textContent).toBe('Clase no cargada');
      expect(hojas[1].querySelectorAll('.celda')[1].textContent).toBe('Hoja');
    });

    it('muestra el código de cada aviso', () => {
      const codigos = [...pagina.querySelectorAll('.aviso .codigo')].map((c) => c.textContent);
      expect(codigos).toEqual(['tipo_invalido', 'paralelo_invalido', 'bloque_faltante']);
    });

    it('conserva los espacios del valor leído, que pueden ser el error', () => {
      const valor = pagina.querySelector('.texto')!;
      expect(getComputedStyle(valor).whiteSpace).toBe('pre-wrap');
    });

    it('filtra por nivel y vuelve a mostrar todos', () => {
      boton('Clase no cargada')!.click();
      fixture.detectChanges();
      expect(pagina.querySelectorAll('.aviso').length).toBe(1);
      expect(pagina.querySelectorAll('.hoja').length).toBe(1);
      boton('Todos')!.click();
      fixture.detectChanges();
      expect(pagina.querySelectorAll('.aviso').length).toBe(3);
    });

    it('muestra los conteos, las hojas no leídas y la aprobación', () => {
      const filas = [...pagina.querySelectorAll('tbody tr')].map((f) =>
        [...f.children].map((c) => c.textContent!.replace(/\s+/g, ' ').trim()),
      );
      expect(filas).toEqual([
        ['MALLAS', '6', '2'],
        ['HorariosYSalas', '33', '3'],
        ['Clases de HorariosYSalas', '18', '5'],
        ['AAA1001 ICI Promedio de AAA1001, XAA1001', '0,804', '0,6'],
        ['BBB2002 ICI', 'sin dato', '0,9'],
      ]);
      expect(texto()).toContain('PREDICCION, Tabla horarios');
      expect(texto()).toContain('Sin dato de aprobación: CCC3003.');
    });

    it('elegir otro archivo borra el informe anterior', () => {
      elegir('corregida.xlsx');
      expect(texto()).not.toContain('Planilla cargada');
      expect(pagina.querySelector('app-informe-vista')).toBeNull();
      expect(texto()).toContain('corregida.xlsx');
    });
  });

  it('200 sin avisos: dice que no hay nada que corregir', () => {
    responder({
      cargada: true,
      informe: { ...INFORME, avisos: [] },
      resumen: RESUMEN,
      escenarioId: 'abc123',
    });
    expect(texto()).toContain('La planilla no tiene nada que corregir.');
  });

  it('muestra como texto el HTML que venga en el archivo', () => {
    const malicioso = '<img src=x onerror="alert(1)">';
    const avisos = [aviso({ hoja: malicioso, mensaje: malicioso, texto: malicioso })];
    responder({
      cargada: true,
      informe: { ...INFORME, avisos, hojasNoLeidas: [malicioso] },
      resumen: RESUMEN,
      escenarioId: 'abc123',
    });
    expect(pagina.querySelector('img')).toBeNull();
    expect(texto()).toContain(`Valor leído: «${malicioso}»`);
  });

  it('422: muestra todos los errores que bloquean y ningún resumen', () => {
    responder(
      detenida(
        { hoja: 'MALLAS', mensaje: 'Falta la hoja MALLAS.' },
        { hoja: 'ALUMNOS', mensaje: 'Falta la hoja ALUMNOS.' },
      ),
      422,
    );
    expect(pagina.querySelector('h2')!.textContent).toBe('No se cargó nada');
    expect(texto()).toContain('Falta la hoja MALLAS.');
    expect(texto()).toContain('Falta la hoja ALUMNOS.');
    expect(pagina.querySelector('.cifras')).toBeNull();
  });

  it('413: muestra el mensaje de la API', () => {
    responder(
      detenida({ codigo: 'archivo_demasiado_grande', mensaje: 'El archivo pasa de 15 MB.' }),
      413,
    );
    expect(pagina.querySelector('h2')!.textContent).toBe('El archivo es demasiado grande');
    expect(anuncio()).toContain('El archivo pasa de 15 MB.');
    expect(anuncio()).toContain('las hojas que la app no usa');
  });

  it('413 por una hoja con demasiadas celdas: dice cuál es y no culpa a las que no se leen', () => {
    responder(
      detenida({
        codigo: 'archivo_demasiado_grande',
        hoja: 'ALUMNOS',
        mensaje: 'La planilla tiene demasiadas celdas para importarla.',
      }),
      413,
    );
    expect(anuncio()).toContain('Hoja ALUMNOS: La planilla tiene demasiadas celdas');
    expect(anuncio()).not.toContain('PREDICCION');
  });

  it('413 de un proxy, sin informe: también dice que es demasiado grande', () => {
    responder('<html>413 Request Entity Too Large</html>', 413);
    expect(pagina.querySelector('h2')!.textContent).toBe('El archivo es demasiado grande');
    expect(texto()).toContain('no acepta un archivo de este tamaño');
  });

  it.each([
    ['422 propio de FastAPI', { detail: [{ type: 'missing' }] }, 422, 'no reconoce'],
    ['200 sin informe', { otra: 'cosa' }, 200, 'no reconoce'],
    [
      '200 sin escenarioId',
      { cargada: true, informe: INFORME, resumen: RESUMEN },
      200,
      'no reconoce',
    ],
    [
      '503 de la API',
      { codigo: 'sin_carpeta', mensaje: 'Falta configurar ESCENARIOS_DIR.' },
      503,
      'ESCENARIOS_DIR',
    ],
    ['500', 'Internal Server Error', 500, 'error 500'],
  ])('%s: muestra una falla', (_, cuerpo, estado, esperado) => {
    responder(cuerpo, estado);
    expect(pagina.querySelector('h2')!.textContent).toBe('No se pudo importar');
    expect(anuncio()).toContain(esperado); // no solo «No se pudo importar»: también qué hacer
  });

  it('sin conexión: muestra la falla y deja reintentar', () => {
    subir().error(new ProgressEvent('error'));
    fixture.detectChanges();
    expect(texto()).toContain('Revisa la conexión');
    boton('Importar planilla')!.click();
    http
      .expectOne('https://api.ejemplo.test/escenarios/importar')
      .flush({ cargada: true, informe: INFORME, resumen: RESUMEN, escenarioId: 'abc123' });
    fixture.detectChanges();
    expect(texto()).toContain('Planilla cargada');
  });
});
