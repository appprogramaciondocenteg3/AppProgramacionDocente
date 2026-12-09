import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom } from 'rxjs';

import { ErrorApi } from '../../core/modelo/escenario';
import { EscenariosHttp } from './escenarios-http';

describe('EscenariosHttp', () => {
  let api: EscenariosHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), EscenariosHttp],
    });
    api = TestBed.inject(EscenariosHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('importa con los archivos y R en un formulario', async () => {
    const resultado = firstValueFrom(api.importar([new File(['x'], 'clases.csv')], 20));
    const pedido = http.expectOne('/escenarios/importar');
    const cuerpo = pedido.request.body as FormData;
    expect(cuerpo.get('replicas')).toBe('20');
    expect((cuerpo.get('archivos') as File).name).toBe('clases.csv');
    pedido.flush({ escenarioId: 'e1', version: 1, informe: [] }, { status: 201, statusText: 'Created' });
    expect((await resultado).escenarioId).toBe('e1');
  });

  it('una importación rechazada (422) trae su informe, no es un error', async () => {
    const resultado = firstValueFrom(api.importar([], 20));
    const informe = [{ archivo: 'clases', fila: null, columna: null, motivo: 'Falta la tabla clases', gravedad: 'bloquea' }];
    http.expectOne('/escenarios/importar').flush({ escenarioId: null, version: null, informe },
      { status: 422, statusText: 'Unprocessable' });
    expect((await resultado).informe).toEqual(informe);
  });

  it('un 409 llega como ErrorApi con el mensaje del servidor', async () => {
    const pedido = { paralelo: 'P-01', bloqueDesde: 0, bloqueHasta: 1, sala: 'S1', version: 1 };
    const resultado = firstValueFrom(api.aplicar('e 1', pedido));
    const req = http.expectOne('/escenarios/e%201/movimientos');
    expect(req.request.body).toEqual(pedido);
    req.flush({ detalle: 'El horario cambió' }, { status: 409, statusText: 'Conflict' });
    await expect(resultado).rejects.toEqual(new ErrorApi(409, 'El horario cambió'));
  });

  it('pide las sugerencias de los 35 destinos', async () => {
    const resultado = firstValueFrom(api.sugerencias('e1', 'P-01', 3));
    const req = http.expectOne('/escenarios/e1/sugerencias');
    expect(req.request.body).toEqual({ paralelo: 'P-01', bloqueDesde: 3, limite: 35 });
    req.flush({ sugerencias: [] });
    expect(await resultado).toEqual([]);
    expect(api.urlExportar('e1', 'csv')).toBe('/escenarios/e1/exportar?formato=csv');
  });
});
