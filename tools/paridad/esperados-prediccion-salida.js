"use strict";
/**
 * Casos G-18 en adelante: la salida de la predicción antigua (Sesión 14b,
 * specs/prediccion-salida). ejecutarPrediccion_ corre completo, sin modificarlo,
 * sobre una planilla falsa con fixtures/prediccion-a/ (mallas, alumnos y
 * grilla.json como HorariosYSalas) y una hoja PREDICCION que registra cada
 * setValues. De punta a punta: A:B se lee como pfLeerPrediccion_ y pasa por
 * pfCursosPorAlumno_ y pfConstruirFotografia_ de PF_Todo.gs.
 * Lo llama generar-esperados.js.
 */
const fs = require("fs");
const path = require("path");
const p = require("./cargar-prediccion");
const { cargarMotor, plano } = require("./cargar-legacy");

const DIR = path.join(p.ARCHIVO, "..", "..", "..", "fixtures", "prediccion-a");
const leer = (n) => JSON.parse(fs.readFileSync(path.join(DIR, n), "utf8"));
const MALLAS = leer("mallas.json");
const ALUMNOS = leer("alumnos.json");
const GRILLA = leer("grilla.json");
const ENTRADAS = { fixture: "fixtures/prediccion-a", grilla: "grilla.json" };

/** La escritura de la hoja que empieza en (fila, columna): falla si no hay exactamente una. */
function escritura(hoja, fila, columna) {
  const e = hoja.__escrituras.filter((x) => x.fila === fila && x.columna === columna);
  if (e.length !== 1) throw new Error(`Se esperaba una escritura en (${fila}, ${columna}) y hay ${e.length}`);
  return e[0].valores;
}

/** ejecutarPrediccion_ completo y la fotografía antigua sobre lo que escribió. */
function corrida(guardados) {
  const salida = p.hojaEscribible("PREDICCION");
  const hojas = {
    MALLAS: p.hojaFalsa("MALLAS", MALLAS),
    ALUMNOS: p.hojaFalsa("ALUMNOS", ALUMNOS),
    HorariosYSalas: p.hojaFalsa("HorariosYSalas", GRILLA),
    PREDICCION: salida
  };
  const c = p.cargarPrediccion({ guardados, hojas });
  const texto = p.evaluar(c, "ejecutarPrediccion_()");
  if (salida.__escrituras.length !== 6) throw new Error("ejecutarPrediccion_ escribió " + salida.__escrituras.length + " rangos");

  const asignaciones = escritura(salida, 2, 1);
  // pfLeerPrediccion_ (PF_Todo.gs): A:B desde la fila 1 hasta getLastRow().
  const datos = salida.getRange(1, 1, Math.max(salida.getLastRow(), 1), 2).getValues();
  if (datos.length !== asignaciones.length + 1) {
    // La hoja agregaría filas vacías por la matriz (SPEC, «Filas fantasma»): el caso no sirve.
    throw new Error("PREDICCION tiene filas de más bajo A:B: el caso debe tener más alumnos simulados que etiquetas");
  }
  const m = cargarMotor();
  const cfg = m.pfConfigPorDefecto();
  const cat = m.pfConstruirCatalogo_(GRILLA, cfg);
  const cursos = m.pfCursosPorAlumno_(datos, cat, cfg);
  const foto = m.pfConstruirFotografia_(cursos, cat, cfg);
  return {
    texto,
    logger: c.__registroLogger.slice(),
    asignaciones,
    etiquetasFila: escritura(salida, 3, 5),
    etiquetasColumna: escritura(salida, 1, 12),
    encabezado: escritura(salida, 1, 7),
    totales: escritura(salida, 3, 7),
    matriz: escritura(salida, 3, 12),
    // max_real con los ingresos: Prediccion.gs l. 117-130, copiadas sin cambios
    // (ejecutarPrediccion_ no lo devuelve; en la hoja solo queda la columna J).
    maxReal: p.serializar(p.evaluar(c, `(function () {
      const C = PRED_CONFIG;
      const ss = SpreadsheetApp.getActiveSpreadsheet();
      const { mallas, homolMap } = leerMallas_(hoja_(ss, C.HOJA_MALLAS));
      const { alumnos } = leerAlumnos_(hoja_(ss, C.HOJA_ALUMNOS), mallas);
      const maxReal = contarMaxReal_(mallas, homolMap, alumnos);
      for (const carrera of Object.keys(C.INGRESOS)) {
        const n = Math.max(0, Math.round(Number(C.INGRESOS[carrera]) || 0));
        if (!n || !mallas[carrera]) continue;
        for (const [clave, ramo] of mallas[carrera]) {
          if (ramo.semestre !== 1 || clave.startsWith('OPT_') || ramo.alternativas.length) continue;
          maxReal.set(clave, (maxReal.get(clave) || 0) + n);
        }
      }
      return maxReal;
    })()`)),
    puntaAPunta: { datos, cursos: plano(cursos), fotografia: plano(foto.fotografia), ocupacion: plano(foto.ocupacion) }
  };
}

/** Estados de PRED_INCOMPAT* para textoIncompatibles_ (G-20). */
const PAR = "{ a: 'FIS1110', b: 'QUI1000', bloques: ['Lu 1 - 2', 'Mi 1 - 2'] }";
const SALTADOS = "new Map([['QUI1000|FIS1110', 5], ['MAT2002|FIS1110', 1], ['FIS1110|QUI1000', 9], ['QUI1000|MAT2002', 4], ['ABC', 6], ['A|B|C', 9]])";
const ESTADOS_INCOMPAT = [
  { caso: "inactivo", codigo: `PRED_INCOMPAT.ACTIVO = false; PRED_INCOMPAT_PARES = [${PAR}]; PRED_INCOMPAT_SALTADOS = ${SALTADOS};` },
  { caso: "sin pares", codigo: "PRED_INCOMPAT_PARES = []; PRED_INCOMPAT_SALTADOS = new Map();" },
  { caso: "pares sin alumnos afectados", codigo: `PRED_INCOMPAT_PARES = [${PAR}, { a: 'ICI1110', b: 'MAT1001', bloques: ['(a mano)'] }]; PRED_INCOMPAT_SALTADOS = new Map();` },
  { caso: "pares sin alumnos, todos los ramos", codigo: `PRED_INCOMPAT.SOLO_SERVICIO = false; PRED_INCOMPAT_PARES = [${PAR}]; PRED_INCOMPAT_SALTADOS = new Map();` },
  { caso: "con alumnos, 20 réplicas (redondeos .5)", codigo: `PRED_INCOMPAT_PARES = [${PAR}]; PRED_INCOMPAT_SALTADOS = ${SALTADOS};` },
  { caso: "con alumnos, N_SIMULACIONES 0", codigo: `PRED_CONFIG.N_SIMULACIONES = 0; PRED_INCOMPAT_PARES = [${PAR}]; PRED_INCOMPAT_SALTADOS = ${SALTADOS};` },
  { caso: "con alumnos, N_SIMULACIONES '4' (texto)", codigo: `PRED_CONFIG.N_SIMULACIONES = '4'; PRED_INCOMPAT_PARES = [${PAR}]; PRED_INCOMPAT_SALTADOS = ${SALTADOS};` },
  { caso: "con alumnos, 40 réplicas", codigo: `PRED_CONFIG.N_SIMULACIONES = 40; PRED_INCOMPAT.SOLO_SERVICIO = false; PRED_INCOMPAT_PARES = [${PAR}]; PRED_INCOMPAT_SALTADOS = new Map([['QUI1000|FIS1110', 1], ['FIS1110|QUI1000', 3]]);` }
];

/** Entradas de guardarParametrosPrediccion (G-21): se completan sobre los valores por defecto. */
const BASE = {
  N_SIMULACIONES: 20, SEMILLA: 12345, MAX_CREDITOS: 23, RUIDO_PROB: 0.1, RUIDO_PRIORIDAD: 0.1,
  PESO_PRERREQ: 0.1, PROB_DEL_CURSO_REAL: true, PERIODO_IMPAR: true, RESTRINGIR_HOM_ADELANTO: true,
  N_OPTATIVOS: 4, INGRESOS: { ICI: 0, ICD: 0, INF: 0 }
};
const CAMBIOS = [
  {},
  { N_SIMULACIONES: "5", SEMILLA: -0.4, MAX_CREDITOS: "20,5", RUIDO_PROB: 0, RUIDO_PRIORIDAD: "1", PESO_PRERREQ: " 3 ",
    PERIODO_IMPAR: "true", N_OPTATIVOS: 2.5, INGRESOS: { ICI: "2", XYZ: 3 } },
  { INGRESOS: { ICI: -1 } },
  { INGRESOS: { ICD: "abc" } },
  { INGRESOS: "x" },
  { INGRESOS: null },
  { INGRESOS: { INF: 1000.4, ICI: true, ICD: "" } },
  { INGRESOS: { INF: 1000.5 } },
  { N_SIMULACIONES: 0.5 },
  { N_SIMULACIONES: 0.49 },
  { N_SIMULACIONES: 200.5 },
  { N_SIMULACIONES: "0x10", SEMILLA: "1e3" },
  { SEMILLA: 2147483647 },
  { SEMILLA: 2147483648 },
  { SEMILLA: "", N_OPTATIVOS: null },
  { SEMILLA: true, N_OPTATIVOS: -0.4 },
  { N_OPTATIVOS: 11 },
  { MAX_CREDITOS: null },
  { MAX_CREDITOS: "1,5,2" },
  { MAX_CREDITOS: " 2,5 ", RUIDO_PRIORIDAD: "0,1", RUIDO_PROB: "-0" },
  { MAX_CREDITOS: 60.0001 },
  { RUIDO_PROB: "Infinity" },
  { PESO_PRERREQ: 10.0001 },
  { PESO_PRERREQ: "" , RUIDO_PROB: true },
  { PERIODO_IMPAR: true, PROB_DEL_CURSO_REAL: "false", RESTRINGIR_HOM_ADELANTO: 0 },
  { PERIODO_IMPAR: "TRUE", PROB_DEL_CURSO_REAL: "", RESTRINGIR_HOM_ADELANTO: [] },
  { PERIODO_IMPAR: 1, PROB_DEL_CURSO_REAL: 0, RESTRINGIR_HOM_ADELANTO: "0" },
  { PERIODO_IMPAR: null }
];
/** Entradas completas: {} va sola (todo falta); las demás, sobre BASE. */
const ENTRADAS_PARAMETROS = CAMBIOS.map((x, i) => (i === 0 ? {} : Object.assign({}, BASE, x)));
// Sin PERIODO_IMPAR ni INGRESOS: falta la clave (undefined).
const sinClaves = Object.assign({}, BASE);
delete sinClaves.PERIODO_IMPAR;
delete sinClaves.INGRESOS;
ENTRADAS_PARAMETROS.push(sinClaves);

function casosPrediccionSalida() {
  const casos = [];
  const caso = (id, descripcion, entradas, resultado) =>
    casos.push({ id, caso: descripcion, entradas: Object.assign({}, ENTRADAS, entradas), resultado });

  // ---------- G-18: corrida completa por defecto ----------
  caso("G-18", "ejecutarPrediccion_ completo con los parámetros por defecto (20 réplicas, semilla 12345) y la fotografía sobre su A:B",
    { guardados: null }, corrida(null));

  // ---------- G-19: corrida completa con otros parámetros ----------
  const g19 = '{"N_SIMULACIONES":"3","SEMILLA":99,"INGRESOS":{"ICI":2.5,"INF":1,"XYZ":2,"10":1,"ICD":0.3},' +
    '"N_OPTATIVOS":2,"MAX_CREDITOS":20,"PERIODO_IMPAR":false}';
  caso("G-19", "ejecutarPrediccion_ completo con N_SIMULACIONES '3', semilla 99, ingresos (2,5; XYZ; '10'; 0,3), 2 optativos, tope 20 y período par",
    { guardados: g19 }, corrida(g19));

  // ---------- G-20: textoIncompatibles_ ----------
  const textos = ESTADOS_INCOMPAT.map((e) => {
    const c = p.cargarPrediccion();
    return { caso: e.caso, texto: p.evaluar(c, e.codigo + " textoIncompatibles_()") };
  });
  caso("G-20", "textoIncompatibles_ en sus variantes (los estados están en tools/paridad/esperados-prediccion-salida.js)",
    {}, { textos });

  // ---------- G-21: guardarParametrosPrediccion ----------
  const cv = p.cargarPrediccion({ conVentana: true });
  cv.__ENTRADAS = JSON.parse(JSON.stringify(ENTRADAS_PARAMETROS));
  const resultados = p.evaluar(cv, `__ENTRADAS.map((x) => {
    try { return { valor: JSON.parse(JSON.stringify(guardarParametrosPrediccion(x))) }; }
    catch (e) { return { error: String(e.message) }; }
  })`);
  caso("G-21", "guardarParametrosPrediccion (validación, sin guardar) con entradas válidas, en el borde y erróneas",
    { parametros: ENTRADAS_PARAMETROS }, { resultados: JSON.parse(JSON.stringify(resultados)) });

  return casos;
}

module.exports = { casosPrediccionSalida, corrida };
