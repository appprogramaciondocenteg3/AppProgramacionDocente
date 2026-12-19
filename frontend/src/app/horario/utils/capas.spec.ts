import { AlumnosConClase, ChoqueMallaTodos } from '../../escenario/interfaces/escenario';
import { conClaseEnAlumnos, leerCombinacion, mallaDelParalelo } from './capas';

describe('capas de la semana', () => {
  it('leerCombinacion quita vacíos, espacios y repetidos', () => {
    expect(leerCombinacion(' A-01, ,B-02,A-01,')).toEqual(['A-01', 'B-02']);
    expect(leerCombinacion(undefined)).toEqual([]);
  });

  it('conClaseEnAlumnos divide por las réplicas y la parte no depende de ellas', () => {
    const r: AlumnosConClase = {
      version: 1,
      replicas: 7,
      total: 70,
      porBloque: [{ bloque: 3, alumnos: 21 }],
      sinParalelos: [],
    };
    const c = conClaseEnAlumnos(r);
    expect(c.total).toBe(10);
    expect(c.porBloque.get(3)).toEqual({ alumnos: 3, parte: 0.3 });
    expect(
      conClaseEnAlumnos({ ...r, total: 0, porBloque: [{ bloque: 3, alumnos: 0 }] }).porBloque.get(
        3,
      ),
    ).toEqual({ alumnos: 0, parte: 0 });
  });

  it('mallaDelParalelo deja primero los choques sin alternativa', () => {
    const choque = (a: string, b: string, sinAlternativa: boolean): ChoqueMallaTodos => ({
      a,
      b,
      semestre: '1',
      carreras: [],
      sinAlternativa,
      bloques: [0],
      combinaciones: null,
    });
    const malla = [
      choque('X-01', 'Y-01', false),
      choque('Z-01', 'X-01', true),
      choque('Y-01', 'Z-01', true),
    ];
    expect(mallaDelParalelo(malla, 'X-01').map((x) => x.a + x.b)).toEqual(['Z-01X-01', 'X-01Y-01']);
  });
});
