import { celda } from './valor';

describe('celda', () => {
  it.each([
    [null, 'sin dato', 'aparte'],
    ['', '(vacío)', 'aparte'],
    [0, '0', 'numero'],
    [-0, '0', 'numero'],
    [2027, '2027', 'numero'],
    [9007199254740991, '9007199254740991', 'numero'],
    [0.25, '0,25', 'numero'],
    [57.349999999999994, '57,35', 'numero'],
    [0.1 + 0.2, '0,3', 'numero'],
    [-1.5, '-1,5', 'numero'],
    [1e-7, '1e-7', 'numero'],
    // Un texto no se toca: ni el entero enorme que la API manda como texto, ni un punto decimal.
    ['9007199254740993', '9007199254740993', 'texto'],
    ['1.5', '1.5', 'texto'],
    [' ', ' ', 'texto'],
    ['sin dato', 'sin dato', 'texto'],
  ] as const)('%j se escribe «%s»', (valor, texto, tipo) => {
    expect(celda(valor)).toEqual({ texto, tipo });
  });
});
