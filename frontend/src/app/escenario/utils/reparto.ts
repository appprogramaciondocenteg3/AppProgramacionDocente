import { RepartoAsignatura } from '../interfaces/escenario';

/**
 * Las cifras de alumnos del reparto divididas por las réplicas: es el único lugar
 * donde se dividen. Las ventanas son un promedio por alumno y no se dividen.
 */
export function repartoEnAlumnos(r: RepartoAsignatura): RepartoAsignatura {
  if (!r.reparto) return r;
  const R = r.replicas;
  return {
    ...r,
    reparto: {
      ...r.reparto,
      total: r.reparto.total / R,
      filas: r.reparto.filas.map((f) => ({
        ...f,
        alumnos: f.alumnos / R,
        chocarian: f.chocarian / R,
        leConviene: f.leConviene / R,
        causas: f.causas.map((c) => ({ ...c, alumnos: c.alumnos / R })),
      })),
    },
  };
}
