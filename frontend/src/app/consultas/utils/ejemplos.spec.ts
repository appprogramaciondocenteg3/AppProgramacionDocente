import { EJEMPLOS, esPeriodo, sqlDe } from './ejemplos';
import spec from '../../../../../specs/historico-base/SPEC.md' with { loader: 'text' };

/** Las consultas de la sección 2 de specs/historico-base, por su número. Las mismas que prueba la API. */
const DEL_SPEC = new Map(
  [...spec.matchAll(/^\*\*(\d[abc]?)\. [^]*?```sql\n([^]*?)```/gm)].map((m) => [m[1], m[2]]),
);
const enUnaLinea = (sql: string) => sql.replace(/\s+/g, ' ').trim();

describe('ejemplos', () => {
  it.each(EJEMPLOS.map((e) => [e.id, e] as const))('%s lleva el periodo una vez', (_, e) => {
    const sql = sqlDe(e, '2027-1');
    expect(sql.match(/\.periodo IN \('2027-1'\)/g)).toHaveLength(1);
    expect(sql).not.toContain('$');
  });

  it.each(EJEMPLOS.map((e) => [e.id, e] as const))(
    '%s es la consulta del SPEC, y el filtro solo agrega el periodo',
    (id, e) => {
      const sinFiltro = enUnaLinea(e.sql)
        .replace(/\w+\.periodo IN \(\$PERIODO\) AND /, '')
        .replace(/WHERE \w+\.periodo IN \(\$PERIODO\) /, '');
      expect(sinFiltro).toBe(enUnaLinea(DEL_SPEC.get(id)!));
    },
  );

  it('están todas las del SPEC', () => {
    expect(EJEMPLOS.map((e) => e.id)).toEqual([...DEL_SPEC.keys()]);
  });

  it('solo un periodo con la forma de la API llega al SQL', () => {
    expect(['2027-1', '2026-2'].every(esPeriodo)).toBe(true);
    expect(["2027-1') --", '2027-3', '27-1', '', '2027-1\n'].some(esPeriodo)).toBe(false);
  });
});
