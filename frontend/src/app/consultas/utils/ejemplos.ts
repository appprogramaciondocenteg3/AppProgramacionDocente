/** Un ejemplo de consulta: specs/historico-base, sección 2, con el filtro del periodo. */
export interface Ejemplo {
  id: string;
  nombre: string;
  /** Sale sin filas si el periodo se archivó sin predicción. */
  conPrediccion?: boolean;
  nota?: string;
  sql: string;
}

/** Lo que acepta la API al archivar. Con otra forma no se escribe en el SQL. */
export const esPeriodo = (texto: string): boolean => /^\d{4}-[12]$/.test(texto);

/** El ejemplo listo para correr. Va con `IN` para poder agregar otro periodo sin reescribir nada. */
export const sqlDe = (ejemplo: Ejemplo, periodo: string): string =>
  ejemplo.sql.replace('$PERIODO', `'${periodo}'`);

export const EJEMPLOS: readonly Ejemplo[] = [
  {
    id: '3a',
    nombre: 'Alumnos predichos por asignatura',
    conPrediccion: true,
    sql: `SELECT a.periodo, a.asignatura, a.nombre, p.sin_homologar + p.homologando AS alumnos_predichos
FROM prediccion_asignaturas p JOIN asignaturas a USING (periodo, asignatura)
WHERE a.periodo IN ($PERIODO)
ORDER BY a.periodo, a.asignatura;`,
  },
  {
    id: '3b',
    nombre: 'Alumnos predichos por paralelo',
    conPrediccion: true,
    sql: `SELECT q.periodo, q.asignatura, q.paralelo, p.alumnos AS alumnos_predichos
FROM prediccion_paralelos p JOIN paralelos q USING (periodo, paralelo)
WHERE q.periodo IN ($PERIODO)
ORDER BY q.periodo, q.paralelo;`,
  },
  {
    id: '4',
    nombre: 'Asignaturas y horas de cada profesor',
    nota: 'Son horas semanales. Salen «sin dato» si el escenario se archivó sin fijar las horas por bloque.',
    sql: `SELECT r.periodo, r.nombre AS profesor, a.asignatura, a.nombre AS asignatura_nombre,
       COUNT(DISTINCT c.paralelo || '|' || c.actividad || '|' || c.bloque) AS bloques_semanales,
       COUNT(DISTINCT c.paralelo || '|' || c.actividad || '|' || c.bloque) * g.horas_por_bloque AS horas_semanales
FROM clase_profesores cp
JOIN clases c USING (periodo, bloque, columna)
JOIN paralelos q USING (periodo, paralelo)
JOIN asignaturas a USING (periodo, asignatura)
JOIN profesores r USING (periodo, profesor)
JOIN cargas g USING (periodo)
WHERE cp.periodo IN ($PERIODO)
GROUP BY r.periodo, r.profesor, a.asignatura
ORDER BY r.periodo, r.profesor, a.asignatura;`,
  },
  {
    id: '5a',
    nombre: 'Salas más usadas',
    sql: `SELECT s.periodo, s.columna, s.nombre_visible AS sala,
       COUNT(x.bloque) AS bloques_ocupados,
       COUNT(c.bloque) FILTER (WHERE c.pide_a3 = 0) AS bloques_con_clase,
       (SELECT COUNT(*) FROM bloques b WHERE b.periodo = s.periodo) AS bloques_de_la_semana
FROM salas s
LEFT JOIN celdas x USING (periodo, columna)
LEFT JOIN clases c USING (periodo, bloque, columna)
WHERE s.periodo IN ($PERIODO) AND s.replica_de IS NULL
GROUP BY s.periodo, s.columna
ORDER BY s.periodo, bloques_ocupados DESC, s.columna;`,
  },
  {
    id: '5b',
    nombre: 'Bloques más usados',
    sql: `SELECT b.periodo, b.bloque, b.etiqueta, COUNT(x.columna) AS salas_ocupadas
FROM bloques b
LEFT JOIN (SELECT x.* FROM celdas x JOIN salas s USING (periodo, columna) WHERE s.replica_de IS NULL) x
  USING (periodo, bloque)
WHERE b.periodo IN ($PERIODO)
GROUP BY b.periodo, b.bloque
ORDER BY b.periodo, salas_ocupadas DESC, b.bloque;`,
  },
  {
    id: '5c',
    nombre: 'Salas y bloques libres',
    nota: 'No cuenta la clave protegida.',
    sql: `SELECT b.periodo, b.etiqueta, s.nombre_visible AS sala, s.capacidad
FROM bloques b JOIN salas s USING (periodo)
WHERE b.periodo IN ($PERIODO) AND s.replica_de IS NULL AND b.protegido = 0
  AND NOT EXISTS (SELECT 1 FROM celdas x
                  WHERE x.periodo = b.periodo AND x.bloque = b.bloque AND x.columna = s.columna)
ORDER BY b.periodo, b.bloque, s.columna;`,
  },
];
