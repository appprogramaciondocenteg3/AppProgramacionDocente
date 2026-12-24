"""El esquema de ``datos.db`` (specs/historico-base/SPEC.md, «Esquema»).

Cada tabla ``t_x`` tiene todas las cargas; su vista ``x``, solo la vigente de cada periodo, con ``periodo``
en lugar de ``carga``. Las de los alumnos no dependen de una carga. Qué es cada columna y su unidad: ``descripcion.py``.
"""

from __future__ import annotations

# Cada elemento lleva el esquema de la versión anterior a la suya. Los que ya están no se cambian: una
# tabla nueva (BD2) va en otro elemento. Sin «;» fuera del fin de cada orden: ``base`` separa por ahí.
VERSIONES = (
    """
CREATE TABLE t_cargas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  periodo TEXT NOT NULL CHECK (periodo GLOB '[0-9][0-9][0-9][0-9]-[0-9]'),
  vigente INTEGER NOT NULL CHECK (vigente IN (0, 1)),
  archivada TEXT NOT NULL,
  escenario TEXT NOT NULL,
  version_escenario INTEGER NOT NULL,
  importado TEXT NOT NULL,
  huella_archivo TEXT,
  hoja_asignaturas TEXT,
  replicas REAL,
  horas_por_bloque REAL
) STRICT;
CREATE UNIQUE INDEX una_vigente_por_periodo ON t_cargas (periodo) WHERE vigente = 1;
CREATE TABLE t_parametros (
  carga INTEGER NOT NULL REFERENCES t_cargas (id),
  grupo TEXT NOT NULL CHECK (grupo IN ('configuracion', 'prediccion')),
  clave TEXT NOT NULL,
  valor TEXT NOT NULL,
  PRIMARY KEY (carga, grupo, clave)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_bloques (
  carga INTEGER NOT NULL REFERENCES t_cargas (id),
  bloque INTEGER NOT NULL CHECK (bloque BETWEEN 0 AND 34),
  etiqueta TEXT NOT NULL,
  dia TEXT NOT NULL,
  protegido INTEGER NOT NULL CHECK (protegido IN (0, 1)),
  PRIMARY KEY (carga, bloque)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_salas (
  carga INTEGER NOT NULL REFERENCES t_cargas (id),
  columna INTEGER NOT NULL CHECK (columna >= 4),
  nombre TEXT NOT NULL,
  nombre_visible TEXT NOT NULL,
  nombre_busqueda TEXT NOT NULL,
  capacidad REAL,
  genesis INTEGER NOT NULL CHECK (genesis IN (0, 1)),
  tipo_de_sala INTEGER NOT NULL CHECK (tipo_de_sala IN (0, 1)),
  replica_de INTEGER,
  PRIMARY KEY (carga, columna),
  FOREIGN KEY (carga, replica_de) REFERENCES t_salas (carga, columna) DEFERRABLE INITIALLY DEFERRED
) STRICT, WITHOUT ROWID;
CREATE TABLE t_mallas (
  carga INTEGER NOT NULL REFERENCES t_cargas (id),
  malla TEXT NOT NULL,
  carrera TEXT NOT NULL,
  PRIMARY KEY (carga, malla)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_asignaturas (
  carga INTEGER NOT NULL REFERENCES t_cargas (id),
  asignatura TEXT NOT NULL,
  nombre TEXT,
  semestre_malla TEXT,
  tipo TEXT,
  en_lista INTEGER NOT NULL CHECK (en_lista IN (0, 1)),
  PRIMARY KEY (carga, asignatura)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_asignatura_mallas (
  carga INTEGER NOT NULL,
  asignatura TEXT NOT NULL,
  malla TEXT NOT NULL,
  PRIMARY KEY (carga, asignatura, malla),
  FOREIGN KEY (carga, asignatura) REFERENCES t_asignaturas (carga, asignatura),
  FOREIGN KEY (carga, malla) REFERENCES t_mallas (carga, malla)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_paralelos (
  carga INTEGER NOT NULL,
  paralelo TEXT NOT NULL,
  asignatura TEXT NOT NULL,
  numero TEXT NOT NULL,
  de_servicio INTEGER NOT NULL CHECK (de_servicio IN (0, 1)),
  en_horario INTEGER NOT NULL CHECK (en_horario IN (0, 1)),
  PRIMARY KEY (carga, paralelo),
  FOREIGN KEY (carga, asignatura) REFERENCES t_asignaturas (carga, asignatura)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_profesores (
  carga INTEGER NOT NULL REFERENCES t_cargas (id),
  profesor TEXT NOT NULL,
  nombre TEXT NOT NULL,
  tipo TEXT CHECK (tipo IN ('PLANTA', 'AGREGADO')),
  PRIMARY KEY (carga, profesor)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_profesor_siglas (
  carga INTEGER NOT NULL,
  sigla TEXT NOT NULL,
  profesor TEXT NOT NULL,
  PRIMARY KEY (carga, sigla),
  FOREIGN KEY (carga, profesor) REFERENCES t_profesores (carga, profesor)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_celdas (
  carga INTEGER NOT NULL,
  bloque INTEGER NOT NULL,
  columna INTEGER NOT NULL,
  tipo TEXT NOT NULL CHECK (tipo IN ('clase', 'reserva', 'fuera_de_listas', 'invalida', 'otra')),
  PRIMARY KEY (carga, bloque, columna),
  FOREIGN KEY (carga, bloque) REFERENCES t_bloques (carga, bloque),
  FOREIGN KEY (carga, columna) REFERENCES t_salas (carga, columna)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_clases (
  carga INTEGER NOT NULL,
  bloque INTEGER NOT NULL,
  columna INTEGER NOT NULL,
  paralelo TEXT NOT NULL,
  actividad TEXT NOT NULL,
  replica INTEGER NOT NULL CHECK (replica IN (0, 1)),
  pide_a3 INTEGER NOT NULL CHECK (pide_a3 IN (0, 1)),
  PRIMARY KEY (carga, bloque, columna),
  FOREIGN KEY (carga, bloque, columna) REFERENCES t_celdas (carga, bloque, columna),
  FOREIGN KEY (carga, paralelo) REFERENCES t_paralelos (carga, paralelo)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_clase_profesores (
  carga INTEGER NOT NULL,
  bloque INTEGER NOT NULL,
  columna INTEGER NOT NULL,
  profesor TEXT NOT NULL,
  PRIMARY KEY (carga, bloque, columna, profesor),
  FOREIGN KEY (carga, bloque, columna) REFERENCES t_clases (carga, bloque, columna),
  FOREIGN KEY (carga, profesor) REFERENCES t_profesores (carga, profesor)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_actividad_profesores (
  carga INTEGER NOT NULL,
  paralelo TEXT NOT NULL,
  actividad TEXT NOT NULL,
  profesor TEXT NOT NULL,
  origen TEXT NOT NULL CHECK (origen IN ('deducida', 'hoja', 'editada')),
  PRIMARY KEY (carga, paralelo, actividad, profesor),
  FOREIGN KEY (carga, paralelo) REFERENCES t_paralelos (carga, paralelo),
  FOREIGN KEY (carga, profesor) REFERENCES t_profesores (carga, profesor)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_prediccion_asignaturas (
  carga INTEGER NOT NULL,
  asignatura TEXT NOT NULL,
  sin_homologar REAL NOT NULL,
  homologando REAL NOT NULL,
  reprueban REAL NOT NULL,
  maximo_real REAL NOT NULL,
  PRIMARY KEY (carga, asignatura),
  FOREIGN KEY (carga, asignatura) REFERENCES t_asignaturas (carga, asignatura)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_prediccion_mallas (
  carga INTEGER NOT NULL,
  asignatura TEXT NOT NULL,
  malla TEXT NOT NULL,
  semestre_malla REAL NOT NULL,
  alumnos REAL NOT NULL,
  PRIMARY KEY (carga, asignatura, malla),
  FOREIGN KEY (carga, asignatura) REFERENCES t_prediccion_asignaturas (carga, asignatura),
  FOREIGN KEY (carga, malla) REFERENCES t_mallas (carga, malla)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_prediccion_paralelos (
  carga INTEGER NOT NULL,
  paralelo TEXT NOT NULL,
  alumnos REAL NOT NULL,
  PRIMARY KEY (carga, paralelo),
  FOREIGN KEY (carga, paralelo) REFERENCES t_paralelos (carga, paralelo)
) STRICT, WITHOUT ROWID;

CREATE VIEW cargas AS
  SELECT id, periodo, archivada, escenario, version_escenario, importado, huella_archivo, hoja_asignaturas, replicas, horas_por_bloque
  FROM t_cargas WHERE vigente = 1;
CREATE VIEW parametros AS
  SELECT c.periodo, x.grupo, x.clave, x.valor
  FROM t_parametros x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW bloques AS
  SELECT c.periodo, x.bloque, x.etiqueta, x.dia, x.protegido
  FROM t_bloques x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW salas AS
  SELECT c.periodo, x.columna, x.nombre, x.nombre_visible, x.nombre_busqueda, x.capacidad, x.genesis, x.tipo_de_sala, x.replica_de
  FROM t_salas x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW mallas AS
  SELECT c.periodo, x.malla, x.carrera
  FROM t_mallas x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW asignaturas AS
  SELECT c.periodo, x.asignatura, x.nombre, x.semestre_malla, x.tipo, x.en_lista
  FROM t_asignaturas x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW asignatura_mallas AS
  SELECT c.periodo, x.asignatura, x.malla
  FROM t_asignatura_mallas x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW paralelos AS
  SELECT c.periodo, x.paralelo, x.asignatura, x.numero, x.de_servicio, x.en_horario
  FROM t_paralelos x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW profesores AS
  SELECT c.periodo, x.profesor, x.nombre, x.tipo
  FROM t_profesores x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW profesor_siglas AS
  SELECT c.periodo, x.sigla, x.profesor
  FROM t_profesor_siglas x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW celdas AS
  SELECT c.periodo, x.bloque, x.columna, x.tipo
  FROM t_celdas x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW clases AS
  SELECT c.periodo, x.bloque, x.columna, x.paralelo, x.actividad, x.replica, x.pide_a3
  FROM t_clases x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW clase_profesores AS
  SELECT c.periodo, x.bloque, x.columna, x.profesor
  FROM t_clase_profesores x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW actividad_profesores AS
  SELECT c.periodo, x.paralelo, x.actividad, x.profesor, x.origen
  FROM t_actividad_profesores x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW prediccion_asignaturas AS
  SELECT c.periodo, x.asignatura, x.sin_homologar, x.homologando, x.reprueban, x.maximo_real
  FROM t_prediccion_asignaturas x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW prediccion_mallas AS
  SELECT c.periodo, x.asignatura, x.malla, x.semestre_malla, x.alumnos
  FROM t_prediccion_mallas x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
CREATE VIEW prediccion_paralelos AS
  SELECT c.periodo, x.paralelo, x.alumnos
  FROM t_prediccion_paralelos x JOIN t_cargas c ON c.id = x.carga WHERE c.vigente = 1;
    """,
    # Los alumnos (Sesión BD2, specs/alumnos-periodo): por el periodo que cursan y sin ``carga``, para que
    # archivar de nuevo o quitar un horario no los toque. El RUT y el promedio, solo en ``t_alumnos`` (V-26).
    """
CREATE TABLE t_alumnos_cargas (
  periodo TEXT NOT NULL PRIMARY KEY CHECK (periodo GLOB '[0-9][0-9][0-9][0-9]-[0-9]'),
  cargada TEXT NOT NULL,
  huella_archivo TEXT NOT NULL
) STRICT, WITHOUT ROWID;
CREATE TABLE t_alumnos (
  periodo TEXT NOT NULL REFERENCES t_alumnos_cargas (periodo),
  alumno INTEGER NOT NULL,
  rut TEXT CHECK (rut GLOB '[1-9]*-[0-9K]'),
  malla TEXT,
  carrera TEXT,
  anio_ingreso INTEGER,
  promedio_ponderado REAL,
  opt_faltantes REAL NOT NULL,
  PRIMARY KEY (periodo, alumno),
  UNIQUE (periodo, rut)
) STRICT, WITHOUT ROWID;
CREATE INDEX alumnos_por_rut ON t_alumnos (rut);
CREATE TABLE t_alumno_cursa (
  periodo TEXT NOT NULL,
  alumno INTEGER NOT NULL,
  orden INTEGER NOT NULL,
  asignatura TEXT NOT NULL,
  paralelo TEXT,
  PRIMARY KEY (periodo, alumno, orden),
  FOREIGN KEY (periodo, alumno) REFERENCES t_alumnos (periodo, alumno)
) STRICT, WITHOUT ROWID;
CREATE TABLE t_alumno_no_aprobadas (
  periodo TEXT NOT NULL,
  alumno INTEGER NOT NULL,
  asignatura TEXT NOT NULL,
  PRIMARY KEY (periodo, alumno, asignatura),
  FOREIGN KEY (periodo, alumno) REFERENCES t_alumnos (periodo, alumno)
) STRICT, WITHOUT ROWID;

CREATE VIEW alumnos_cargas AS
  SELECT periodo, cargada, huella_archivo FROM t_alumnos_cargas;
CREATE VIEW alumnos AS
  SELECT periodo, alumno, rut, malla, carrera, anio_ingreso, promedio_ponderado, opt_faltantes FROM t_alumnos;
CREATE VIEW alumno_cursa AS
  SELECT periodo, alumno, orden, asignatura, paralelo FROM t_alumno_cursa;
CREATE VIEW alumno_no_aprobadas AS
  SELECT periodo, alumno, asignatura FROM t_alumno_no_aprobadas;
    """,
)
