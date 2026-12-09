import unidades from '../../../../../fixtures/esperados/unidades.json';
import { fmt, signo, tono, TONOS } from './formato';

describe('formato (paridad con PF_Todo.gs › pfFmt_)', () => {
  it('da lo mismo que el código antiguo en todos los casos de fixtures/esperados/unidades.json', () => {
    const casos = (unidades as { formato: { entrada: number; salida: string }[] }).formato;
    expect(casos.length).toBeGreaterThan(10);
    for (const c of casos) expect(fmt(c.entrada)).toBe(c.salida);
  });

  it('pone signo solo a lo que sube', () => {
    expect([signo(1.25), signo(-0.3), signo(0), signo(0.01)]).toEqual(['+1,3', '-0,3', '0', '≈0']);
  });

  it('da a cada asignatura un color fijo de la paleta (R-UI-04)', () => {
    expect(tono('ICI1241')).toBe(tono('ICI1241'));
    expect(TONOS).toContain(tono('DMO1101'));
    // h = (h·31 + código) mod 9973 sobre «A» (65) da 65; 65 mod 12 = 5.
    expect(tono('A')).toBe(TONOS[5]);
  });
});
