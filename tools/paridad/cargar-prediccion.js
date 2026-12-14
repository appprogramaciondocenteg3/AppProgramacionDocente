"use strict";
/**
 * Carga la predicción antigua (legacy/apps-script-2026-12-07/Prediccion.gs) en un
 * contexto vm de Node, SIN modificarla (Sesión 14a). Como cargar-legacy.js, las
 * APIs de Google son stubs; PropertiesService devuelve el texto que se le pase
 * como «parámetros guardados», para probar cargarParametrosGuardados_.
 *
 * Prediccion.gs declara su estado con const/let (PRED_CONFIG, PRED_INCOMPAT,
 * PRED_INCOMPATIBLES…): no quedan como propiedades del contexto, así que se leen
 * y se cambian con evaluar(contexto, "código").
 *
 * Uso: const p = require("./cargar-prediccion");
 *      const c = p.cargarPrediccion({ guardados: '{"SEMILLA": 7}' });
 *      p.evaluar(c, "cargarParametrosGuardados_(); PRED_CONFIG.SEMILLA");
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const RAIZ = path.resolve(__dirname, "..", "..");
const ARCHIVO = path.join(RAIZ, "legacy", "apps-script-2026-12-07", "Prediccion.gs");

function cargarPrediccion(opciones) {
  const op = opciones || {};
  const codigo = fs.readFileSync(ARCHIVO, "utf8");
  const registro = [];
  const vacio = () => Object.freeze({});
  const sandbox = {
    SpreadsheetApp: vacio(),
    CacheService: vacio(),
    Utilities: vacio(),
    HtmlService: vacio(),
    LockService: vacio(),
    PropertiesService: {
      getDocumentProperties: () => ({ getProperty: () => (op.guardados === undefined ? null : op.guardados) })
    },
    Logger: { log: (x) => registro.push(String(x)) },
    console
  };
  const contexto = vm.createContext(sandbox);
  vm.runInContext(codigo, contexto, { filename: ARCHIVO });
  contexto.__registroLogger = registro;
  return contexto;
}

/** Ejecuta código en el contexto (ve las const/let de Prediccion.gs) y devuelve su valor. */
function evaluar(contexto, codigo) {
  return vm.runInContext(codigo, contexto);
}

/** Hoja falsa con lo que usan leerMallas_ y leerAlumnos_. */
function hojaFalsa(nombre, datos) {
  return { getName: () => nombre, getDataRange: () => ({ getValues: () => datos }) };
}

/** Planilla falsa para prepararIncompatibles_ (solo getSheetByName). */
function planillaFalsa(hojas) {
  return { getSheetByName: (n) => (hojas[n] ? hojaFalsa(n, hojas[n]) : null) };
}

/**
 * Copia una estructura del contexto a JSON con orden explícito:
 * Map y objeto → {"$obj": [[clave, valor]…]} (Object.keys para objetos), Set → lista.
 */
function serializar(x) {
  if (x === undefined) return null;
  if (x === null || typeof x !== "object") return x;
  const tipo = Object.prototype.toString.call(x);
  if (tipo === "[object Map]") return { $obj: [...x].map(([k, v]) => [k, serializar(v)]) };
  if (tipo === "[object Set]") return [...x].map(serializar);
  if (Array.isArray(x)) return x.map(serializar);
  return { $obj: Object.keys(x).map((k) => [k, serializar(x[k])]) };
}

/** Una fila simulada: el arreglo de siglas con sus propiedades viaHom y reprobados. */
function serializarFila(f) {
  return {
    siglas: [...f],
    viaHom: f.viaHom ? [...f.viaHom] : null,
    reprobados: f.reprobados ? [...f.reprobados] : null
  };
}

module.exports = { cargarPrediccion, evaluar, hojaFalsa, planillaFalsa, serializar, serializarFila, ARCHIVO };
