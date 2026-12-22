import { describe, expect, it } from 'vitest';
import { nombreDeArchivo, seleccionDe, textoSeleccion, versionDeArchivo } from './exportar';
import { SIN_FILTROS } from './filtros';

describe('exportar', () => {
  const filtros = {
    ...SIN_FILTROS,
    asignaturas: new Set(['AAA1001', 'BBB2002']),
    profesores: new Set(['EVA LUNA']),
    salas: new Set<number | 'A3'>([3, 'A3']),
  };

  it('las salas van con su columna desde 1, y la A3 como está', () => {
    expect(seleccionDe(filtros, { LAB: true }, [])).toEqual({
      asignaturas: ['AAA1001', 'BBB2002'],
      profesores: ['EVA LUNA'],
      salas: [4, 'A3'],
      campos: { LAB: true },
    });
    expect(seleccionDe(SIN_FILTROS, {}, ['AAA1001-01']).combinacion).toEqual(['AAA1001-01']);
  });

  it('dice lo marcado en palabras', () => {
    expect(textoSeleccion(filtros)).toBe('2 asignaturas, 1 profesor, 2 salas');
    expect(textoSeleccion(SIN_FILTROS)).toBe('');
  });

  it('lee el nombre del archivo y su versión', () => {
    const nombre = nombreDeArchivo('attachment; filename="escenario-v12-celdas.csv"');
    expect(nombre).toBe('escenario-v12-celdas.csv');
    expect(versionDeArchivo(nombre)).toBe(12);
    expect(nombreDeArchivo(null)).toBeNull();
    expect(nombreDeArchivo('attachment; filename="../x"')).toBeNull();
    expect(versionDeArchivo('horario.xlsx')).toBeNull();
  });
});
