// Genera el escenario demo: datos inventados, reproducibles con una semilla.
// Uso: node tools/fixtures/generar_escenario_demo.mjs
//
// Escribe en fixtures/escenario-demo/:
//   - escenario.json: el escenario en formato neutro (el que leen tools/paridad y las pruebas);
//   - <tabla>.csv: las tablas del formato de importación provisional [PROP] (specs/importacion/SPEC.md);
//   - escenario-demo.xlsx: las mismas tablas, una hoja por tabla.
// Todo es inventado: claves «DMO», salas «D-…», profesores con nombres genéricos.
import fs from "node:fs";
import path from "node:path";
import { RAIZ } from "../paridad/legacy.mjs";
import { escribirXlsx } from "./xlsx.mjs";

const SEMILLA = 20261209;
const R = 20;
const ALUMNOS = 60;

// mulberry32, como el de las pruebas: el demo sale igual en cualquier máquina.
function mulberry32(a) {
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rnd = mulberry32(SEMILLA);
const azar = (n) => Math.floor(rnd() * n);
const elegir = (lista) => lista[azar(lista.length)];

// --- Bloques: 5 días × 7, en el orden de las filas de la planilla ---------------------------------
const DIAS = ["Lu", "Ma", "Mi", "Ju", "Vi"];
const TRAMOS = ["1 - 2", "3 - 4", "5 - 6", "7 - 8", "9 - 10", "11 - 12", "13 - 14"];
const bloques = DIAS.flatMap((d, i) => TRAMOS.map((t, j) => ({
  bloque: `${d} ${t}`, fila_planilla: 3 + 7 * i + j, protegido: d === "Ju" && t === "7 - 8" })));
const libres = bloques.filter((b) => !b.protegido).map((b) => b.bloque);

// --- Salas: 6 reales y una réplica (R-CAT-04); una sin capacidad (B-09) ----------------------------
const salas = [
  { sala: "D-101", columna_planilla: 4, capacidad: 45, genesis: false, tipo: "PROPIA", replica_de: null },
  { sala: "D-102", columna_planilla: 9, capacidad: 35, genesis: false, tipo: "PROPIA", replica_de: null },
  { sala: "D-201", columna_planilla: 14, capacidad: 30, genesis: false, tipo: "PROPIA", replica_de: null },
  { sala: "D-202", columna_planilla: 19, capacidad: 60, genesis: false, tipo: "PROPIA", replica_de: null },
  { sala: "D-202 B", columna_planilla: 24, capacidad: null, genesis: false, tipo: "PROPIA", replica_de: "D-202" },
  { sala: "Lab D-1", columna_planilla: 29, capacidad: null, genesis: false, tipo: "POOL", replica_de: null },
  { sala: "Aula Magna D", columna_planilla: 34, capacidad: 120, genesis: true, tipo: "POOL", replica_de: null },
];
const reales = salas.filter((s) => !s.replica_de).map((s) => s.sala);

// --- Profesores ---------------------------------------------------------------------------------
const profesores = [
  ["A", "ANA ROJAS", "PLANTA"], ["B", "BRUNO SOTO", "PLANTA"], ["C", "CARLA MUÑOZ", "PLANTA"],
  ["D", "DIEGO PEÑA", "AGREGADO"], ["E", "ELENA VIDAL", "PLANTA"], ["F", "FELIPE LARA", "AGREGADO"],
  ["G", "GLORIA PAZ", "AGREGADO"], ["H", "HUGO REYES", "PLANTA"], ["I", "INÉS CORTÉS", "AGREGADO"],
  ["J", "JAVIER TAPIA", "PLANTA"],
].map(([sigla, nombre, tipo]) => ({ sigla, nombre, tipo }));

// --- Asignaturas (5 semestres × 5) y paralelos ---------------------------------------------------
const asignaturas = [];
const horas_taller = {};
for (let s = 1; s <= 5; s++) {
  for (let k = 1; k <= 5; k++) {
    const clave = `DMO${s}10${k}`;
    asignaturas.push({ clave, nombre: `Demo ${s}.${k}`, semestre: s, tipo: "PROPIA", carreras: k === 3 ? "DEM, DMX" : "DEM" });
    if (k === 5) horas_taller[clave] = 2;
  }
}
const paralelos = [];
for (const a of asignaturas) {
  const k = Number(a.clave.slice(-1));
  for (const n of k <= 3 ? ["01", "02"] : ["01"]) {
    const uno = elegir(profesores).nombre;
    let otro = rnd() < 0.2 ? elegir(profesores).nombre : "";
    if (otro === uno) otro = "";
    paralelos.push({ paralelo: `${a.clave}-${n}`, profesores: otro ? `${uno}, ${otro}` : uno });
  }
}
paralelos[paralelos.length - 1].profesores = ""; // un paralelo sin profesor asignado
paralelos.push({ paralelo: "FIS1001-XX", profesores: "" }); // curso de servicio, fuera de la lista de asignaturas

// --- Clases: dos cátedras por paralelo, más taller (con A3) o ayudantía -----------------------------
const ocupadas = new Set(); // "bloque|sala"
const clases = [];
function ubicar(par, actividad, opciones = {}) {
  const propios = new Set(clases.filter((c) => c.par === par.paralelo).map((c) => c.bloque));
  for (let intento = 0; intento < 500; intento++) {
    const bloque = elegir(libres);
    const sala = opciones.sala || (actividad === "TALLER" ? "Lab D-1" : elegir(reales));
    if (propios.has(bloque) || ocupadas.has(`${bloque}|${sala}`)) continue;
    ocupadas.add(`${bloque}|${sala}`);
    // Un tercio de las celdas escribe el paralelo como «DMO1101-1» (R-NOR-01 lo normaliza).
    const texto = rnd() < 0.33 ? par.paralelo.replace(/-0(\d)$/, "-$1") : par.paralelo;
    clases.push({ par: par.paralelo, paralelo: texto, bloque, sala, actividad, profesores: par.profesores,
                  pide_a3: !!opciones.a3 });
    return;
  }
  throw new Error(`No hay lugar para ${par.paralelo}`);
}
for (const par of paralelos) {
  const externo = par.paralelo.endsWith("-XX");
  ubicar(par, "CATEDRA", externo ? { sala: "Aula Magna D" } : {});
  ubicar(par, "CATEDRA", externo ? { sala: "Aula Magna D" } : {});
  if (externo) continue;
  if (par.paralelo.slice(-4, -3) === "5") ubicar(par, "TALLER", { a3: true });
  else if (rnd() < 0.4) ubicar(par, "AYUDANTIA");
}
// La réplica: las dos primeras clases de D-202 se anotan también en D-202 B.
for (const c of clases.filter((x) => x.sala === "D-202").slice(0, 2)) {
  clases.push({ ...c, sala: "D-202 B" });
  ocupadas.add(`${c.bloque}|D-202 B`);
}
const fila = new Map(bloques.map((b) => [b.bloque, b.fila_planilla]));
const columna = new Map(salas.map((s) => [s.sala, s.columna_planilla]));
clases.sort((a, b) => fila.get(a.bloque) - fila.get(b.bloque) || columna.get(a.sala) - columna.get(b.sala));

// --- Disponibilidad: cada profesor puede venir en ~80 % de los bloques ------------------------------
const disponibilidad = {};
for (const b of bloques) {
  const siglas = profesores.filter(() => rnd() < 0.8).map((p) => p.sigla);
  if (siglas.length) disponibilidad[b.bloque] = siglas;
}

// --- PREDICCION: 60 alumnos × R réplicas ----------------------------------------------------------
const prediccion = [];
for (let a = 0; a < ALUMNOS; a++) {
  const s = 1 + (a % 5);
  let base = asignaturas.filter((x) => x.semestre === s).map((x) => x.clave);
  if (rnd() < 0.3) base.splice(azar(base.length), 1);
  if (s > 1 && rnd() < 0.3) base.push(elegir(asignaturas.filter((x) => x.semestre === s - 1)).clave);
  if (s === 1) base.push("FIS1001");
  for (let r = 0; r < R; r++) {
    const cursos = [...base];
    if (rnd() < 0.25) cursos.splice(azar(cursos.length), 1);
    prediccion.push(cursos.join(", "));
  }
}

// --- Salidas -------------------------------------------------------------------------------------
const escenario = {
  _descripcion: "Escenario demo inventado, generado por tools/fixtures/generar_escenario_demo.mjs " +
    `(semilla ${SEMILLA}): ${asignaturas.length} asignaturas, ${paralelos.length} paralelos, ${reales.length} salas ` +
    `y una réplica, ${profesores.length} profesores, ${ALUMNOS} alumnos × R = ${R}.`,
  config: { semilla: 12345, replicas: R, ventanaIdeal: 4, asignaturasSemestre: null, paralelosCursos: null },
  bloques, salas, horas_taller,
  clases: clases.map(({ par, ...c }) => c),
  profesores, disponibilidad, prediccion, asignaturas, paralelos,
};

const tablas = {
  bloques: [["bloque", "fila_planilla", "protegido"], ...bloques.map((b) => [b.bloque, b.fila_planilla, b.protegido])],
  salas: [["sala", "columna_planilla", "capacidad", "genesis", "tipo", "replica_de"],
          ...salas.map((s) => [s.sala, s.columna_planilla, s.capacidad ?? "", s.genesis, s.tipo, s.replica_de ?? ""])],
  asignaturas: [["clave", "nombre", "semestre", "tipo", "carreras", "horas_taller"],
                ...asignaturas.map((a) => [a.clave, a.nombre, a.semestre, a.tipo, a.carreras, horas_taller[a.clave] ?? ""])],
  paralelos: [["paralelo", "profesores"], ...paralelos.map((p) => [p.paralelo, p.profesores])],
  clases: [["paralelo", "bloque", "sala", "actividad", "pide_a3"],
           ...escenario.clases.map((c) => [c.paralelo, c.bloque, c.sala, c.actividad, c.pide_a3])],
  profesores: [["sigla", "nombre", "tipo"], ...profesores.map((p) => [p.sigla, p.nombre, p.tipo])],
  disponibilidad: [["sigla", "bloque"], ...Object.entries(disponibilidad).flatMap(([b, ss]) => ss.map((s) => [s, b]))],
  prediccion: [["alumno", "asignaturas"], ...prediccion.map((t, i) => [i + 1, t])],
};

// CSV en UTF-8 con BOM (Excel lo abre con tildes), separado por comas y con comillas donde hace falta.
const campo = (v) => {
  const s = String(v);
  return /[",\r\n]|^\s|\s$/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};
const csv = (filas) => "﻿" + filas.map((f) => f.map(campo).join(",")).join("\r\n") + "\r\n";

const carpeta = path.join(RAIZ, "fixtures", "escenario-demo");
fs.mkdirSync(carpeta, { recursive: true });
fs.writeFileSync(path.join(carpeta, "escenario.json"), JSON.stringify(escenario, null, 1) + "\n", "utf8");
for (const [nombre, filas] of Object.entries(tablas)) fs.writeFileSync(path.join(carpeta, `${nombre}.csv`), csv(filas), "utf8");
fs.writeFileSync(path.join(carpeta, "escenario-demo.xlsx"), escribirXlsx(Object.entries(tablas)));
console.log(escenario._descripcion);
console.log(`${clases.length} clases, ${prediccion.length} filas de PREDICCION. Escrito en ${path.relative(RAIZ, carpeta)}/`);
