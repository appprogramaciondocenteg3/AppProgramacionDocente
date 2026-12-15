"use strict";
/**
 * Casos G-13 en adelante: la predicción antigua (Prediccion.gs) sobre
 * fixtures/prediccion-a/ (datos inventados). Sesión 14a. Lo llama
 * generar-esperados.js; cada caso usa un contexto nuevo, porque
 * cargarParametrosGuardados_ y prepararIncompatibles_ cambian estado global.
 */
const fs = require("fs");
const path = require("path");
const p = require("./cargar-prediccion");

const DIR = path.join(p.ARCHIVO, "..", "..", "..", "fixtures", "prediccion-a");
const leer = (n) => JSON.parse(fs.readFileSync(path.join(DIR, n), "utf8"));
const MALLAS = leer("mallas.json");
const ALUMNOS = leer("alumnos.json");
const HORARIO = leer("horario.json");
const ENTRADAS = { fixture: "fixtures/prediccion-a" };

/**
 * Contexto con los datos como globales y la lectura hecha como ejecutarPrediccion_
 * (por defecto, los del fixture).
 */
function preparado(guardados, datos) {
  const d = datos || { mallas: MALLAS, alumnos: ALUMNOS, horario: HORARIO };
  const c = p.cargarPrediccion({ guardados });
  c.__MALLAS = p.hojaFalsa("MALLAS", d.mallas);
  c.__ALUMNOS = p.hojaFalsa("ALUMNOS", d.alumnos);
  c.__SS = p.planillaFalsa({ HorariosYSalas: d.horario });
  p.evaluar(c, `
    cargarParametrosGuardados_();
    var __L = leerMallas_(__MALLAS);
    var __A = leerAlumnos_(__ALUMNOS, __L.mallas);
    prepararIncompatibles_(__SS);
    var __rng = mulberry32_(PRED_CONFIG.SEMILLA);
    var __ausentes = new Map();
  `);
  return c;
}

/**
 * Una vuelta del bucle «for (let s = 0; s < C.N_SIMULACIONES; s++)» de
 * ejecutarPrediccion_ (Prediccion.gs l. 136-154), copiada sin cambios salvo los
 * nombres de las variables que ya preparó «preparado».
 */
const REPLICA = `(function () {
  const C = PRED_CONFIG;
  const { mallas, homolMap, todasClaves, cursos } = __L;
  const alumnos = __A.alumnos;
  const rng = __rng, ausentes = __ausentes;
  const filas = [], carrerasFila = [];
  const ruido = new Map();
  for (const clave of todasClaves) ruido.set(clave, (rng() * 2 - 1) * C.RUIDO_PROB);
  for (const al of alumnos) {
    filas.push(al.carrera ? simularAlumno_(al, mallas[al.carrera], cursos, homolMap, ruido, rng, ausentes) : []);
    carrerasFila.push(al.carrera);
  }
  for (const carrera of Object.keys(C.INGRESOS)) {
    const n = Math.max(0, Math.round(Number(C.INGRESOS[carrera]) || 0));
    if (!n || !mallas[carrera]) continue;
    for (let i = 0; i < n; i++) {
      filas.push(simularIngreso_(mallas[carrera], cursos, rng));
      carrerasFila.push(carrera);
    }
  }
  return { filas, carrerasFila };
})()`;

function replica(c) {
  const r = p.evaluar(c, REPLICA);
  return {
    filas: r.filas.map(p.serializarFila),
    carrerasFila: r.carrerasFila.slice(),
    ausentes: p.serializar(p.evaluar(c, "__ausentes")),
    saltados: p.serializar(p.evaluar(c, "PRED_INCOMPAT_SALTADOS")),
    niveles: p.evaluar(c, "__A.alumnos.map(a => a.nivel === undefined ? null : a.nivel)")
  };
}

function casosPrediccion() {
  const casos = [];
  const caso = (id, descripcion, entradas, resultado) =>
    casos.push({ id, caso: descripcion, entradas: Object.assign({}, ENTRADAS, entradas), resultado });

  // ---------- G-13: parámetros guardados y generador ----------
  const textos = [
    null,
    "",
    "{no es JSON",
    '{"N_SIMULACIONES":5,"SEMILLA":7,"INGRESOS":{"ICI":3},"N_OPTATIVOS":null,"MAX_CREDITOS":"20","OTRA":1}',
    '{"INGRESOS":null,"PERIODO_IMPAR":false,"RESTRINGIR_HOM_ADELANTO":0,"RUIDO_PROB":0}',
    '{"INGRESOS":{"XYZ":2,"ICD":4,"10":1},"PROB_DEL_CURSO_REAL":false}'
  ];
  const parametros = textos.map((t) => {
    const c = p.cargarPrediccion({ guardados: t });
    return p.serializar(p.evaluar(c, "cargarParametrosGuardados_(); const __p = {}; for (const k of PRED_EDITABLES) __p[k] = PRED_CONFIG[k]; __p"));
  });
  const cg = p.cargarPrediccion();
  const g = p.evaluar(cg, "mulberry32_(12345)");
  caso("G-13", "cargarParametrosGuardados_ (valores editables tras cada texto guardado) y mulberry32_(12345)",
    { guardados: textos }, { parametros, mulberry32: [g(), g(), g()] });

  // ---------- G-14: lectura de MALLAS y ALUMNOS, carreraDe_ ----------
  const c14 = preparado(null);
  const nombres = [
    ["INGENIERÍA CIVIL INFORMÁTICA", "101-1"], ["Ingeniería Civil en Informática", "101-2"],
    ["INGENIERÍA DE EJECUCIÓN EN INFORMÁTICA", ""], ["ingenieria civil en ciencia de datos", ""],
    ["INFORMÁTICA", "101-1"], ["CIVIL\nINFORMATICA", ""], ["CIVIL INFORMATICA", ""], ["CIVIL\u0085INFORMATICA", ""],
    ["ARQUITECTURA", ""], ["", ""], ["ﬁnformática", ""]
  ];
  c14.__NOMBRES = nombres;
  caso("G-14", "leerMallas_, leerAlumnos_ y carreraDe_ con los parámetros por defecto", { carreraDe: nombres }, {
    mallas: p.serializar(p.evaluar(c14, "__L")),
    alumnos: p.serializar(p.evaluar(c14, "__A")),
    carreraDe: p.evaluar(c14, "__NOMBRES.map(([n, pl]) => carreraDe_(n, pl))")
  });

  // ---------- G-15: incompatibles, max_real y cursandoEnMalla_ ----------
  const c15 = preparado(null);
  caso("G-15", "paresIncompatibles_ (solo servicio y todos), prepararIncompatibles_ con EXTRA, contarMaxReal_ y cursandoEnMalla_",
    { extra: [["ICI1110", "MAT1001"], ["QUI1000", "FIS1110"]] }, {
      soloServicio: p.serializar(p.evaluar(c15, "paresIncompatibles_(__SS.getSheetByName('HorariosYSalas').getDataRange().getValues(), true)")),
      todos: p.serializar(p.evaluar(c15, "paresIncompatibles_(__SS.getSheetByName('HorariosYSalas').getDataRange().getValues(), false)")),
      conExtra: p.serializar(p.evaluar(c15, `
        PRED_INCOMPAT.EXTRA.push(['ICI1110', 'MAT1001'], ['QUI1000', 'FIS1110']);
        prepararIncompatibles_(__SS);
        ({ mapa: PRED_INCOMPATIBLES, pares: PRED_INCOMPAT_PARES })`)),
      maxReal: p.serializar(p.evaluar(c15, "contarMaxReal_(__L.mallas, __L.homolMap, __A.alumnos)")),
      cursandoEnMalla: p.serializar(p.evaluar(c15, "__A.alumnos.map(a => cursandoEnMalla_(a, __L.homolMap))"))
    });

  // ---------- G-16: una réplica con los parámetros por defecto ----------
  const c16 = preparado(null);
  caso("G-16", "Una réplica (cuerpo del bucle de ejecutarPrediccion_) con los parámetros por defecto, semilla 12345",
    {}, replica(c16));

  // ---------- G-17: dos réplicas seguidas con otros parámetros ----------
  const g17 = '{"INGRESOS":{"ICI":2,"INF":1},"PERIODO_IMPAR":false,"PROB_DEL_CURSO_REAL":false,"N_OPTATIVOS":2,"SEMILLA":99,"MAX_CREDITOS":20}';
  const c17 = preparado(g17);
  const primera = replica(c17);
  const segunda = replica(c17);
  caso("G-17", "Dos réplicas seguidas (mismo generador) con ingresos, período par, sin prob. del curso real, 2 optativos, semilla 99 y tope 20",
    { guardados: g17 }, { primera, segunda });

  return casos;
}

/**
 * Para las comparaciones en vivo (backend/tests/test_prediccion_vivo.py): lectura,
 * max_real y «replicas» réplicas seguidas sobre datos cualesquiera. Si el original
 * lanza, devuelve { error: mensaje }.
 */
function simular(datos, guardados, replicas) {
  try {
    const c = preparado(guardados, datos);
    const salida = [];
    for (let i = 0; i < replicas; i++) salida.push(replica(c));
    return {
      lectura: p.serializar(p.evaluar(c, "__L")),
      alumnos: p.serializar(p.evaluar(c, "__A")),
      maxReal: p.serializar(p.evaluar(c, "contarMaxReal_(__L.mallas, __L.homolMap, __A.alumnos)")),
      pares: p.serializar(p.evaluar(c, "PRED_INCOMPAT_PARES")),
      replicas: salida
    };
  } catch (e) {
    return { error: String(e && e.message) };
  }
}

module.exports = { casosPrediccion, simular, REPLICA };
