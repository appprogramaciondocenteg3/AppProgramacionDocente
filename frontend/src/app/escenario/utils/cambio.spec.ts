import { Subject } from 'rxjs';
import { Escenario, Respuesta } from '../interfaces/escenario';
import { ResultadoCambio, enviarCambio, leerCambio, textoPendiente } from './cambio';

// Solo importa la identidad: no se lee nada más del escenario.
const A = { version: 2 } as Escenario;
const B = { version: 3 } as Escenario;
const falla = (codigo: string, mensaje = 'Mensaje de la API.'): Respuesta<Escenario> => ({
  ok: false,
  falla: { codigo, mensaje },
});

describe('leerCambio', () => {
  it('distingue el escenario nuevo, los dos conflictos y la falla con su mensaje', () => {
    expect(leerCambio({ ok: true, valor: B })).toEqual({ tipo: 'bien', escenario: B });
    expect(leerCambio(falla('version_desactualizada'))).toEqual({
      tipo: 'conflicto',
      conflicto: 'version',
    });
    expect(leerCambio(falla('', 'No hay conexión.'))).toEqual({
      tipo: 'conflicto',
      conflicto: 'incierto',
    });
    expect(leerCambio(falla('sala_no_disponible', 'LAB 1 está ocupada.'))).toEqual({
      tipo: 'falla',
      falla: { codigo: 'sala_no_disponible', mensaje: 'LAB 1 está ocupada.' },
    });
  });
});

describe('enviarCambio', () => {
  it('avisa la respuesta si todavía se ve el mismo escenario', () => {
    const pedido = new Subject<Respuesta<Escenario>>();
    const vistos: ResultadoCambio[] = [];
    enviarCambio(
      pedido,
      () => A,
      (r) => vistos.push(r),
    );
    pedido.next({ ok: true, valor: B });
    expect(vistos).toEqual([{ tipo: 'bien', escenario: B }]);
  });

  it('si mientras tanto se pasó a otro escenario, la descarta', () => {
    const pedido = new Subject<Respuesta<Escenario>>();
    let visto: Escenario | null = A;
    const vistos: ResultadoCambio[] = [];
    enviarCambio(
      pedido,
      () => visto,
      (r) => vistos.push(r),
    );
    visto = { version: 2 } as Escenario; // se cargó de nuevo: otro objeto, aunque sea igual
    pedido.next({ ok: true, valor: B });
    expect(vistos).toEqual([]);
  });
});

describe('textoPendiente', () => {
  it('usa la descripción si la trae (cambio `profesores`) y si no, el texto', () => {
    expect(textoPendiente({ texto: 'A3 pedida' })).toBe('A3 pedida');
    expect(textoPendiente({ texto: 'B, A', descripcion: 'X-01: profesores «A, B» → «B, A»' })).toBe(
      'X-01: profesores «A, B» → «B, A»',
    );
  });
});
