import { leerHoras } from './horas';

describe('leerHoras', () => {
  it('acepta coma o punto decimal', () => {
    expect(leerHoras('1,5')).toBe(1.5);
    expect(leerHoras(' 1.5 ')).toBe(1.5);
    expect(leerHoras('2')).toBe(2);
  });

  it('un número que no vale va como número: lo rechaza la API, con su mensaje', () => {
    expect(leerHoras('0')).toBe(0);
    expect(leerHoras('0,0')).toBe(0);
    // Con signo menos también: si fuera como texto, la API diría «tiene que ser un número» y no
    // «mayor que 0» (revisión de la 16j).
    expect(leerHoras('-1')).toBe(-1);
    expect(leerHoras('-1,5')).toBe(-1.5);
  });

  it('lo que no se lee como número va tal como se escribió', () => {
    for (const t of ['', 'abc', '1,5x', '--1', '1,2,3', '1e3', '9'.repeat(400)]) {
      expect(leerHoras(t), t).toBe(t);
    }
  });
});
