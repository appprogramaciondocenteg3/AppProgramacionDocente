import { EJEMPLOS, esPeriodo, sqlDe } from './ejemplos';

describe('ejemplos', () => {
  it.each(EJEMPLOS.map((e) => [e.id, e] as const))('%s lleva el periodo una vez', (_, e) => {
    const sql = sqlDe(e, '2027-1');
    expect(sql.match(/\.periodo IN \('2027-1'\)/g)).toHaveLength(1);
    expect(sql).not.toContain('$');
  });

  it('solo un periodo con la forma de la API llega al SQL', () => {
    expect(['2027-1', '2026-2'].every(esPeriodo)).toBe(true);
    expect(["2027-1') --", '2027-3', '27-1', '', '2027-1\n'].some(esPeriodo)).toBe(false);
  });
});
