import { Carga } from '../../escenario/interfaces/carga';
import { EscenarioResumen, ListaDeEscenarios } from '../interfaces/escenarios';
import { conservado, esPeriodo, estadoEscenario, porPeriodo } from './casos';

const escenario = (archivado: EscenarioResumen['archivado'], version = 3): EscenarioResumen => ({
  escenarioId: 'a',
  version,
  creado: '',
  actualizado: '',
  conPrediccion: true,
  archivado,
});
const lista = (ilegibles = 0): ListaDeEscenarios => ({ escenarios: [escenario([])], ilegibles });
const carga = (n: number, periodo: string, vigente: boolean) =>
  ({ carga: n, periodo, vigente, version: 1 }) as Carga;

describe('casos de las confirmaciones', () => {
  it('qué pasó con el escenario de una carga', () => {
    expect(estadoEscenario({ escenarioId: 'a', version: 3 }, lista())).toBe('igual');
    expect(estadoEscenario({ escenarioId: 'a', version: 2 }, lista())).toBe('cambio');
    expect(estadoEscenario({ escenarioId: 'b', version: 1 }, lista())).toBe('falta');
  });

  it('no afirma que un escenario falta si la lista no se leyó o tiene ilegibles', () => {
    expect(estadoEscenario({ escenarioId: 'b', version: 1 }, null)).toBe('no-se-sabe');
    expect(estadoEscenario({ escenarioId: 'b', version: 1 }, lista(1))).toBe('no-se-sabe');
  });

  it('lo que se conserva al borrar, por periodo y sin repetir', () => {
    const cargas = [carga(3, '2027-1', true), carga(2, '2027-1', false), carga(1, '2026-2', false)];
    expect(conservado(escenario(cargas))).toEqual({
      vigentes: ['2027-1'],
      reemplazadas: ['2026-2'],
    });
    expect(conservado(escenario([]))).toEqual({ vigentes: [], reemplazadas: [] });
    expect(conservado(escenario(null))).toBeNull();
  });

  it('agrupa por periodo; uno puede no tener vigente', () => {
    const grupos = porPeriodo([
      carga(3, '2027-1', false),
      carga(1, '2027-1', false),
      carga(2, '2026-2', true),
    ]);
    expect(grupos.map((g) => [g.periodo, g.vigente?.carga, g.cargas.length])).toEqual([
      ['2027-1', undefined, 2],
      ['2026-2', 2, 1],
    ]);
  });

  it('la forma de un periodo', () => {
    expect(['2027-1', '2027-2'].every(esPeriodo)).toBe(true);
    expect(['2027-3', '27-1', '2027', ' 2027-1', '2027-1\n', ''].some(esPeriodo)).toBe(false);
  });
});
