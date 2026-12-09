// Resultados esperados del código antiguo, en el formato que leen las pruebas de backend/tests/.
// Cada caso guarda su entrada y la salida del código antiguo, para que la prueba en Python
// ejecute la misma entrada y exija igualdad exacta.
import { aLegacy, deLegacy } from "./legacy.mjs";
import { calcular, construirGrilla, listasLegacy, moverEnGrilla } from "./escenario.mjs";

const TOTAL_BLOQUES = 35;

/** Casos sueltos, que no dependen de un escenario: generador, normalización, formato, ventanas. */
export function esperadosUnidades(legacy) {
  const L = (v) => aLegacy(legacy, v);

  const semillas = [0, 1, 7, 12345, 2147483647, 2147483648, 4294967295];
  const mulberry32 = semillas.map((semilla) => {
    const r = legacy.pfRandom_(semilla);
    return { semilla, valores: Array.from({ length: 12 }, () => r()) };
  });
  const barajar = [1, 2, 3, 5, 8, 13].map((n) => {
    const entrada = Array.from({ length: n }, (_, i) => i);
    return { semilla: 12345, entrada, salida: deLegacy(legacy.pfBarajar_(L(entrada), legacy.pfRandom_(12345))) };
  });

  const paralelos = ["ICI1241-1", "ICI124101", "FIN100-14-6", "MAT1002-X", "IER010-100", "ABC12", "CLAVE PROTEGIDA",
    "", "  ICI1241-1  ", "MAT1000-XX", "ICI1241-01", "ICI1241", "ICI1241-", "-ICI1241", "OII1234-1", "RESERVA S1",
    "ici1241-1", "FIN100-14-06", "A-B-C-D-1", 12345678];
  const normalizarParalelo = paralelos.map((entrada) => {
    const salida = legacy.pfNormalizarParalelo_(L(entrada));
    return { entrada, salida, asignatura: salida === null ? null : legacy.pfCursoDesdeParalelo_(salida),
             externo: legacy.pfEsExterno_(L(entrada)) };
  });
  const catalogoAsig = { "FIN100-14": true, ICI1241: true };
  const tokens = ["FIN100-14", " ICI1241", "ICI124101", "MAT1002", "ICI12410", "ABC", "", "ICI1241-01", "INF12345", "X-"];
  const normalizarCurso = tokens.flatMap((entrada) => [false, true].map((corregir) => ({
    entrada, corregir, salida: legacy.pfNormalizarCurso_(entrada, L(catalogoAsig), corregir) })));
  const normalizarDia = ["Lu", "lu", "Lunes", "Ma ", "Mi 1 - 2", "Sa", "", "J"].map((entrada) => ({
    entrada, salida: legacy.pfNormalizarDia_(entrada) }));

  const numeros = [2.35, -2.35, 0.04, -0.04, 0.05, 25700.5, 1234567.25, 0, 1.25, -1.25, 2.45, 0.15, 100, 1e-9,
    999.95, -999.95, 1000, 0.5, 11.11111111111111, 1.2222222222222223];
  const formato = numeros.map((entrada) => ({ entrada, salida: legacy.pfFmt_(entrada) }));

  // Ventanas y choques (R-MET-01 a 03): G-02 más listas generadas con semilla fija.
  const listas = [[0, 2, 4], [0, 6], [0, 0], [0, 1], [0, 2], [2, 2], [0, 4], [0, 7], [], [34], [32, 33, 34], [28, 34, 34]];
  const r = legacy.pfRandom_(777);
  for (let k = 0; k < 200; k++) {
    const n = Math.floor(r() * 9);
    listas.push(Array.from({ length: n }, () => Math.floor(r() * TOTAL_BLOQUES)));
  }
  const umbrales = [4, 6, 0, -1, "x", null];
  const ventanas = listas.map((bloques) => ({
    bloques,
    cruda: legacy.pfVentanaCruda_(L(bloques)),
    choques: legacy.pfChoques_(L(bloques)),
    penalizada: umbrales.map((v) => ({ ventanaIdeal: v, valor: legacy.pfVentana_(L(bloques), L(v)) })),
  }));

  return { _origen: "PF_Todo.gs, ejecutado en Node por tools/paridad/generar_esperados.mjs",
           mulberry32, barajar, normalizarParalelo, normalizarCurso, normalizarDia, formato, ventanas };
}

function catalogoSimple(cat) {
  const c = deLegacy(cat);
  return { asignaturas: c.asignaturas, paralelos: c.paralelos, bloquesPorParalelo: c.bloquesPorParalelo,
           cursoParalelos: c.cursoParalelos, excluidas: c.excluidas,
           entradas: c.entradas.map((e) => ({ paralelo: e.paralelo, bloque: e.bloque, actividad: e.actividad,
                                              profesor: e.profesor, sala: e.sala, replica: e.replica })) };
}

function recursosSimples(rec) {
  const r = deLegacy(rec);
  return { disponibilidad: r.disponibilidad, siglaPorNombre: r.siglaPorNombre, nombrePorSigla: r.nombrePorSigla,
           profesorEnBloque: r.profesorEnBloque, conTaller: r.conTaller, tieneDisponibilidad: r.tieneDisponibilidad };
}

/**
 * Variantes del escenario B para lo que el escenario B no cubre: sala réplica con nombre en otro
 * formato (R-CAT-04), marca A3, textos que no son paralelos, y los filtros del semestre (R-CAT-02).
 * Cada variante guarda el escenario completo, para que la prueba en Python lea la misma entrada.
 */
export function esperadosVariantes(legacy, escB) {
  const base = () => JSON.parse(JSON.stringify(escB));
  const sin = (e) => { delete e.esperados_handoff; delete e._supuestos_reconstruccion; delete e._descripcion; return e; };

  const replica = sin(base());
  replica.salas.push({ sala: "S3-B", columna_planilla: 19, capacidad: 20, genesis: false, replica_de: " s3 " });
  replica.clases.push(
    { paralelo: "CCC3003-1", bloque: "Lu 3 - 4", sala: "S3-B", actividad: "catedra", profesores: "CARLA", est: 20, pide_a3: false },
    { paralelo: "DDD4004-1", bloque: "Ma 9 - 10", sala: "S3-B", actividad: "AYUDANTIA", profesores: "", est: 5, pide_a3: false },
    { paralelo: "RESERVA", bloque: "Vi 13 - 14", sala: "S1", actividad: "", profesores: "", est: "", pide_a3: false },
    { paralelo: "CLAVE PROTEGIDA", bloque: "Ju 7 - 8", sala: "S2", actividad: "", profesores: "", est: "", pide_a3: false },
    { paralelo: " EEE5005-2 ", bloque: "Mi 11 - 12", sala: "S2", actividad: " taller ", profesores: " ANA, BETO ", est: 12, pide_a3: true },
  );
  replica.prediccion.push("EEE5005, AAA1001-01, eee5005, AAA1001", "", "FFF9999");
  // Profesor con tildes, Ñ y espacios dobles (R-NOR-04), con disponibilidad escrita en minúscula.
  replica.profesores.push({ sigla: "F", nombre: "Mónica  Ñúñez" });
  replica.clases.push({ paralelo: "EEE5005-2", bloque: "Ju 1 - 2", sala: "S3", actividad: "CATEDRA", profesores: "monica ñuñez", est: 12, pide_a3: false });
  replica.disponibilidad["Lu 1 - 2"].push("F");
  replica.disponibilidad["Ma 1 - 2"].push(" f ");

  const filtros = sin(base());
  filtros.config.asignaturasSemestre = ["AAA1001", "BBB2002", "CCC3003", "MAT1000"];
  filtros.config.paralelosCursos = ["AAA1001-01", "AAA1001-02", "BBB2002-01", "CCC3003-01", "MAT1000-XX"];

  const filtrosVacios = sin(base());
  filtrosVacios.config.asignaturasSemestre = [];
  filtrosVacios.config.paralelosCursos = [];

  return [["replica", replica], ["filtros", filtros], ["filtrosVacios", filtrosVacios]].map(([nombre, esc]) => {
    const calc = calcular(legacy, esc, construirGrilla(esc), true);
    const salida = { nombre, escenario: esc, catalogo: catalogoSimple(calc.catalogo), cursosPorAlumno: deLegacy(calc.cursos) };
    // Recursos, conflictos y salas libres solo donde cambian: con réplica, taller, A3 y nombres con tildes.
    if (nombre !== "replica") return salida;
    return { ...salida, recursos: recursosSimples(calc.recursos), conflictos: conflictosDe(legacy, calc),
             salasLibres: salasLibresDe(legacy, calc, [null, 12, 20, 30]) };
  });
}

/** Conflictos (R-MOV-06) de mover cada bloque de cada paralelo a cada uno de los 35 bloques. */
function conflictosDe(legacy, calc) {
  const bpp = deLegacy(calc.catalogo.bloquesPorParalelo), salida = [];
  for (const paralelo of deLegacy(calc.catalogo.paralelos)) {
    for (const desde of bpp[paralelo]) {
      for (let hasta = 0; hasta < TOTAL_BLOQUES; hasta++) {
        salida.push({ paralelo, desde, hasta, lista: deLegacy(legacy.pfConflictos_(calc.recursos, paralelo, desde, hasta)) });
      }
    }
  }
  return salida;
}

/** Salas libres (R-MOV-07) en cada bloque, desde cada sala de origen (o ninguna, −1), para varios tamaños. */
function salasLibresDe(legacy, calc, tamanos) {
  const columnas = deLegacy(legacy.pfColumnasDeSala_(calc.grilla)), salida = [];
  for (let id = 0; id < TOTAL_BLOQUES; id++) {
    const fila = legacy.pfFilaDeBloque_(calc.grilla, id);
    for (const columnaOrigen of [-1, ...columnas]) {
      for (const estudiantes of tamanos) {
        salida.push({ idBloque: id, columnaOrigen, estudiantes,
          lista: deLegacy(legacy.pfSalasLibres_(calc.grilla, fila, columnaOrigen, estudiantes, calc.cfg)) });
      }
    }
  }
  return salida;
}

/** Fotografía, métricas y resumen de una grilla, con o sin mejora local. */
function fotografiaYResumen(calc) {
  return { cursosPorAlumno: deLegacy(calc.cursos), fotografia: deLegacy(calc.foto.fotografia),
           ocupacion: deLegacy(calc.ocupacion), pf1: calc.pf1, estado: deLegacy(calc.estado),
           resumen: deLegacy(calc.resumen), razones: deLegacy(calc.razones) };
}

/**
 * Todo lo que el motor nuevo debe reproducir para un escenario: catálogo, fotografía, métricas,
 * conflictos, movimientos con sus deltas, sugerencias, salas libres y el reparto completo tras mover.
 */
export function esperadosEscenario(legacy, esc, movimientoDeReparto) {
  const grilla = construirGrilla(esc);
  const con = calcular(legacy, esc, grilla, true);
  const sin = calcular(legacy, esc, grilla, false);
  const bpp = deLegacy(con.catalogo.bloquesPorParalelo);

  // Movimientos de un bloque de cada paralelo a cada destino (sobre la fotografía con mejora local).
  const movimientos = [], sugerencias = [];
  for (const paralelo of deLegacy(con.catalogo.paralelos)) {
    for (const desde of bpp[paralelo]) {
      for (const reubicar of [false, true]) {
        sugerencias.push({ paralelo, desde, reubicar, lista: deLegacy(legacy.pfSugerencias_(
          con.estado, con.contexto, paralelo, desde, TOTAL_BLOQUES, aLegacy(legacy, { reubicar }))) });
      }
      for (let hasta = 0; hasta < TOTAL_BLOQUES; hasta++) {
        if (hasta === desde || bpp[paralelo].includes(hasta)) continue;
        const r = legacy.pfAplicarMovimiento_(con.estado, con.contexto, paralelo, desde, hasta, aLegacy(legacy, { reubicar: true }));
        movimientos.push({ paralelo, desde, hasta, reubicar: true, estado: deLegacy(r.estado),
                           reubicaciones: deLegacy(r.reubicaciones), resumen: deLegacy(r.resumen) });
      }
    }
  }

  const conflictos = conflictosDe(legacy, con);
  const salasLibres = salasLibresDe(legacy, con, [null, 20, 25, 35, 50]);

  // Reparto completo tras mover (R-MOV-09, PF_App.html › repartirDeNuevo; supuesto de V-08).
  const m = movimientoDeReparto;
  const grillaMovida = moverEnGrilla(esc, grilla, m.paralelo, m.desde, m.hasta, m.sala);
  const tras = calcular(legacy, esc, grillaMovida, true);
  const fotoAntes = deLegacy(con.foto.fotografia), fotoDespues = deLegacy(tras.foto.fotografia);
  const cambian = fotoDespues.filter((f, i) => f.join(",") !== (fotoAntes[i] || []).join(",")).length;

  return {
    _origen: "PF_Todo.gs, ejecutado en Node por tools/paridad/generar_esperados.mjs sobre el escenario indicado",
    replicas: esc.config.replicas,
    catalogo: catalogoSimple(con.catalogo),
    recursos: recursosSimples(con.recursos),
    conMejoraLocal: fotografiaYResumen(con),
    sinMejoraLocal: fotografiaYResumen(sin),
    conflictos, movimientos, sugerencias, salasLibres,
    repartoTrasMover: { movimiento: m, catalogo: catalogoSimple(tras.catalogo), alumnosQueCambian: cambian,
                        ...fotografiaYResumen(tras) },
  };
}

/**
 * Escenario demo (fixtures/escenario-demo/): más alumnos y combinaciones repetidas que el B. Se
 * guardan las listas del semestre, el catálogo, la fotografía con mejora local, la estimación por
 * paralelo (R-GUA-04), una muestra de movimientos con reubicación y las sugerencias de algunos
 * paralelos. Todos los movimientos serían ~3.000 y harían el archivo demasiado grande.
 */
export function esperadosDemo(legacy, esc) {
  const con = calcular(legacy, esc, construirGrilla(esc), true);
  const bpp = deLegacy(con.catalogo.bloquesPorParalelo);
  const paralelos = deLegacy(con.catalogo.paralelos);
  const movimientos = [], sugerencias = [];
  for (const paralelo of paralelos) {
    const desde = bpp[paralelo][0];
    for (const salto of [5, 17]) {
      const hasta = (desde + salto) % TOTAL_BLOQUES;
      if (bpp[paralelo].includes(hasta)) continue;
      const r = legacy.pfAplicarMovimiento_(con.estado, con.contexto, paralelo, desde, hasta, aLegacy(legacy, { reubicar: true }));
      movimientos.push({ paralelo, desde, hasta, reubicar: true, estado: deLegacy(r.estado),
                         reubicaciones: deLegacy(r.reubicaciones), resumen: deLegacy(r.resumen) });
    }
  }
  for (const paralelo of paralelos.filter((_, i) => i % 7 === 0)) {
    sugerencias.push({ paralelo, desde: bpp[paralelo][0], reubicar: true, lista: deLegacy(legacy.pfSugerencias_(
      con.estado, con.contexto, paralelo, bpp[paralelo][0], TOTAL_BLOQUES, aLegacy(legacy, { reubicar: true }))) });
  }
  const filasCursos = esc.paralelos.map((p) => p.paralelo);
  return {
    _origen: "PF_Todo.gs, ejecutado en Node por tools/paridad/generar_esperados.mjs sobre fixtures/escenario-demo/escenario.json",
    replicas: esc.config.replicas,
    listas: listasLegacy(legacy, esc),
    catalogo: catalogoSimple(con.catalogo),
    conMejoraLocal: { pf1: con.pf1, estado: deLegacy(con.estado), resumen: deLegacy(con.resumen),
                      razones: deLegacy(con.razones), ocupacion: deLegacy(con.ocupacion) },
    estimaciones: { paralelos: filasCursos,
                    ...deLegacy(legacy.pfEstimacionesPorFila_(aLegacy(legacy, filasCursos), con.ocupacion, esc.config.replicas)) },
    movimientos, sugerencias,
  };
}
