// Convierte un escenario en formato neutro (fixtures/*.json) a las entradas del código antiguo
// (la grilla de HorariosYSalas y la matriz de PREDICCION) y ejecuta el motor antiguo sobre ellas.
//
// La grilla se arma con la forma de pfFixture_ (PF_Todo.gs): fila 1 con el nombre y la capacidad
// de cada sala, fila 2 con los encabezados, una fila por bloque y 5 columnas por sala
// (Curso, Actividad, Profesores, Sala, Est), y al final las columnas de disponibilidad y la tabla
// sigla ↔ profesor. Las filas y las columnas de sala siguen fila_planilla y columna_planilla.
import { aLegacy, deLegacy } from "./legacy.mjs";

const POR_SALA = 5;
const PRIMERA_SALA = 3;

/** Grilla del código antiguo (matriz de textos) a partir del escenario neutro. */
export function construirGrilla(esc) {
  const salas = [...esc.salas].sort((a, b) => a.columna_planilla - b.columna_planilla);
  const bloques = [...esc.bloques].sort((a, b) => a.fila_planilla - b.fila_planilla);
  const colSala = new Map(salas.map((s, k) => [s.sala, PRIMERA_SALA + POR_SALA * k]));
  const filaBloque = new Map(bloques.map((b, i) => [b.bloque, 2 + i]));
  const colDisp = PRIMERA_SALA + POR_SALA * salas.length;
  const ancho = colDisp + 5; // Disponibilidad, Disponibilidad Agregados, (vacía), sigla, profesor

  const vacia = () => new Array(ancho).fill("");
  const fila1 = vacia(), fila2 = vacia();
  fila2[2] = "Bloque";
  for (const s of salas) {
    const c = colSala.get(s.sala);
    fila1[c] = s.sala;
    if (s.capacidad !== null && s.capacidad !== undefined) fila1[c + 1] = `capac: ${s.capacidad}`;
    if (s.genesis) fila1[c + 2] = "GENESIS";
    ["Curso", "Actividad", "Profesores", "Sala", "Est"].forEach((t, d) => { fila2[c + d] = t; });
  }
  ["Disponibilidad", "Disponibilidad Agregados", "", "sigla", "profesor"].forEach((t, d) => { fila2[colDisp + d] = t; });

  const grilla = [fila1, fila2];
  for (const b of bloques) {
    const f = vacia();
    f[0] = b.bloque;
    f[2] = b.bloque.slice(3);
    // La celda Sala de cada columna muestra el nombre de su sala (en la planilla, la fórmula =D$1).
    for (const s of salas) f[colSala.get(s.sala) + 3] = s.sala;
    f[colDisp] = (esc.disponibilidad[b.bloque] || []).join(", ");
    grilla.push(f);
  }
  for (const c of esc.clases) {
    const i = filaBloque.get(c.bloque), k = colSala.get(c.sala);
    if (i === undefined || k === undefined) throw new Error(`Clase con bloque o sala desconocidos: ${JSON.stringify(c)}`);
    if (grilla[i][k]) throw new Error(`Dos clases en ${c.sala}, ${c.bloque}`);
    grilla[i][k] = c.paralelo;
    grilla[i][k + 1] = c.actividad;
    grilla[i][k + 2] = c.profesores ?? "";
    if (c.pide_a3) grilla[i][k + 3] = "A3*";
    grilla[i][k + 4] = c.est ?? "";
  }
  esc.profesores.forEach((p, j) => {
    const i = 2 + j;
    if (!grilla[i]) grilla.push(vacia());
    grilla[i][colDisp + 3] = p.sigla;
    grilla[i][colDisp + 4] = p.nombre;
  });
  return grilla;
}

/** Matriz de PREDICCION (columnas A:B) con una fila de encabezado. */
export function construirMatricula(esc) {
  return [["alumno", "asignaturas"], ...esc.prediccion.map((t, i) => [i + 1, t])];
}

/** Hoja de cálculo simulada con lo mínimo que usan las funciones antiguas que leen listas. */
function hojaFalsa(filas) {
  const ancho = Math.max(...filas.map((f) => f.length));
  return {
    getLastRow: () => filas.length,
    getLastColumn: () => ancho,
    getRange: (r, c, nr, nc) => ({
      getValues: () => Array.from({ length: nr }, (_, i) =>
        Array.from({ length: nc }, (_, j) => (filas[r - 1 + i] || [])[c - 1 + j] ?? "")),
    }),
  };
}

/**
 * Listas del semestre (filtros de R-CAT-02) leídas por el código antiguo desde hojas simuladas:
 * la de asignaturas (clave en A) y CursosYProfes (paralelo en D). Ejecuta pfLeerAsignaturasSemestre_,
 * pfSumarCursosFueraDeLista_ y pfLeerParalelosCursos_ tal cual; solo la hoja es falsa.
 */
export function listasLegacy(legacy, esc) {
  const cfg = legacy.pfConfigPorDefecto();
  cfg.hojaAsignaturas = "Asignaturas2026-1";
  legacy.PF_MEMO.hojas = {
    "Asignaturas2026-1": esc.asignaturas ? hojaFalsa([["Clave"], ...esc.asignaturas.map((a) => [a.clave])]) : null,
    CursosYProfes: esc.paralelos ? hojaFalsa([["", "Clave", "Número", "Paralelo"], ...esc.paralelos.map((p) => ["", "", "", p.paralelo])]) : null,
  };
  try {
    const semestre = legacy.pfLeerAsignaturasSemestre_(cfg);
    if (semestre) legacy.pfSumarCursosFueraDeLista_(cfg, semestre);
    const asignaturas = semestre ? deLegacy(semestre.claves) : [];
    const paralelos = deLegacy(legacy.pfLeerParalelosCursos_(cfg) || []);
    return { asignaturasSemestre: asignaturas.length ? asignaturas : null, paralelosCursos: paralelos.length ? paralelos : null };
  } finally {
    legacy.PF_MEMO.hojas = {};
  }
}

/** Configuración del código antiguo: la de pfConfigPorDefecto con los valores del escenario. */
export function configLegacy(legacy, esc, mejoraLocal) {
  const cfg = legacy.pfConfigPorDefecto();
  cfg.semilla = esc.config.semilla;
  cfg.ventanaIdeal = esc.config.ventanaIdeal;
  cfg.usarBusquedaLocal = mejoraLocal;
  cfg.bloquesProtegidos = aLegacy(legacy, esc.bloques.filter((b) => b.protegido).map((b) => b.bloque));
  const replicas = {};
  for (const s of esc.salas) if (s.replica_de) replicas[s.sala] = s.replica_de;
  cfg.salasReplica = aLegacy(legacy, replicas);
  if (esc.asignaturas || esc.paralelos) {
    const listas = listasLegacy(legacy, esc);
    if (listas.asignaturasSemestre) cfg.asignaturasSemestre = aLegacy(legacy, listas.asignaturasSemestre);
    if (listas.paralelosCursos) cfg.paralelosCursos = aLegacy(legacy, listas.paralelosCursos);
  }
  if (esc.config.asignaturasSemestre) cfg.asignaturasSemestre = aLegacy(legacy, esc.config.asignaturasSemestre);
  if (esc.config.paralelosCursos) cfg.paralelosCursos = aLegacy(legacy, esc.config.paralelosCursos);
  return cfg;
}

/**
 * Ejecuta el motor antiguo sobre una grilla: catálogo, fotografía, estado, resumen, FO y recursos.
 * Es lo mismo que hace la app al cargar (PF_App.html › simularCompleto) más el contexto de movimientos.
 */
export function calcular(legacy, esc, grilla, mejoraLocal) {
  const R = esc.config.replicas;
  const cfg = configLegacy(legacy, esc, mejoraLocal);
  const g = aLegacy(legacy, grilla);
  const catalogo = legacy.pfConstruirCatalogo_(g, cfg);
  const cursos = legacy.pfCursosPorAlumno_(aLegacy(legacy, construirMatricula(esc)), catalogo, cfg);
  const foto = legacy.pfConstruirFotografia_(cursos, catalogo, cfg);
  const estado = legacy.pfEstadoDesdeFotografia_(foto.fotografia, catalogo.bloquesPorParalelo, cfg.ventanaIdeal);
  const ocupacion = legacy.pfOcupacionCompleta_(catalogo, foto.fotografia);
  const resumen = legacy.pfArmarResumen_(catalogo, ocupacion, estado, R, mejoraLocal, 8, foto.fotografia);
  const razones = legacy.pfRazones_(catalogo, ocupacion, estado, cfg);
  const recursos = legacy.pfRecursos_(g, catalogo, aLegacy(legacy, esc.horas_taller || {}));
  const contexto = legacy.pfContexto_(catalogo, foto.fotografia, cfg, recursos);
  return { cfg, grilla: g, catalogo, cursos, foto, estado, ocupacion, resumen, razones, recursos, contexto,
           pf1: legacy.pfCodificarFotografia_(foto.fotografia) };
}

/** Sugerencias de destino (pfSugerencias_) para un bloque de un paralelo. */
export function sugerencias(legacy, calc, paralelo, bloqueDesde, reubicar, limite = 35) {
  return deLegacy(legacy.pfSugerencias_(calc.estado, calc.contexto, paralelo, bloqueDesde, limite, aLegacy(legacy, { reubicar })));
}

/**
 * Mueve una clase en la grilla como PF_App.html › moverEnGrilla: Curso, Actividad, Profesores y
 * Est. (desplazamientos 0, 1, 2 y 4) pasan a la celda de destino; la celda Sala se queda.
 * Solo para escenarios sin réplicas ni marcas A3 (los de las pruebas doradas).
 */
export function moverEnGrilla(esc, grilla, paralelo, desde, hasta, salaDestino) {
  const g = grilla.map((f) => [...f]);
  const salas = [...esc.salas].sort((a, b) => a.columna_planilla - b.columna_planilla);
  const fila = (bloque) => g.findIndex((f, i) => i >= 2 && f[0] === bloque);
  const fo = fila(desde), fd = fila(hasta);
  let co = -1;
  for (let k = 0; k < salas.length; k++) {
    const c = PRIMERA_SALA + POR_SALA * k;
    if (String(g[fo][c]) === paralelo) co = c;
  }
  const cd = PRIMERA_SALA + POR_SALA * salas.findIndex((s) => s.sala === salaDestino);
  if (fo < 0 || fd < 0 || co < 0 || cd < PRIMERA_SALA) throw new Error(`No pude ubicar ${paralelo} en ${desde}`);
  if (g[fd][cd]) throw new Error(`La sala ${salaDestino} está ocupada en ${hasta}`);
  for (const d of [0, 1, 2, 4]) { g[fd][cd + d] = g[fo][co + d]; g[fo][co + d] = ""; }
  return g;
}
