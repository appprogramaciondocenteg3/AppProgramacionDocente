import { leerHoras } from './horas';

describe('leerHoras', () => {
  it('acepta coma o punto decimal', () => {
    expect(leerHoras('1,5')).toBe(1.5);
    expect(leerHoras(' 1.5 ')).toBe(1.5);
    expect(leerHoras('2')).toBe(2);
  });

  it('rechaza lo que no es un número mayor que 0', () => {
    for (const t of ['', 'abc', '1,5x', '0', '0,0', '-1', '1,2,3', '1e3', '9'.repeat(400)]) {
      expect(leerHoras(t), t).toBeNull();
    }
  });
});
