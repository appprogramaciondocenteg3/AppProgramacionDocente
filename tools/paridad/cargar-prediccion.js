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

const VENTANA = path.join(RAIZ, "legacy", "apps-script-2026-12-07", "ParametrosPrediccion.gs");

/**
 * Opciones: guardados (texto de los parámetros guardados), conVentana (carga también
 * ParametrosPrediccion.gs, para guardarParametrosPrediccion; Sesión 14b) y hojas
 * ({nombre: hoja}, la planilla activa de ejecutarPrediccion_: toast, lock, flush y
 * BorderStyle son stubs, y Date.now vale 0 para que el texto diga «0 s»).
 */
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
      getDocumentProperties: () => ({
        getProperty: () => (op.guardados === undefined ? null : op.guardados),
        setProperty: () => {}
      })
    },
    Logger: { log: (x) => registro.push(String(x)) },
    console
  };
  if (op.hojas) {
    const ss = { toast: () => {}, getSheetByName: (n) => op.hojas[n] || null };
    sandbox.SpreadsheetApp = {
      getActiveSpreadsheet: () => ss,
      flush: () => {},
      BorderStyle: { SOLID: "SOLID", SOLID_THICK: "SOLID_THICK" }
    };
    sandbox.LockService = { getDocumentLock: () => ({ tryLock: () => true, releaseLock: () => {} }) };
  }
  const contexto = vm.createContext(sandbox);
  vm.runInContext(codigo, contexto, { filename: ARCHIVO });
  if (op.conVentana) vm.runInContext(fs.readFileSync(VENTANA, "utf8"), contexto, { filename: VENTANA });
  if (op.hojas) vm.runInContext("Date.now = () => 0;", contexto);
  contexto.__registroLogger = registro;
  return contexto;
}

/**
 * Hoja falsa que se escribe (PREDICCION, Sesión 14b): guarda celdas, calcula
 * getLastRow/getLastColumn como Sheets (última celda no vacía), registra cada
 * setValues en hoja.__escrituras y acepta sin efecto lo demás (bordes, inmovilizar).
 * Empieza vacía, con 1000 filas y 26 columnas. Como Sheets, getRange y ocultar o
 * mostrar filas y columnas lanzan con 0 filas o columnas o fuera de la hoja
 * (revisión de la 14b: con 0 alumnos simulados, escribirAsignaciones_ falla en Sheets).
 */
function hojaEscribible(nombre) {
  const celdas = new Map();
  const escrituras = [];
  let maxFilas = 1000;
  let maxCols = 26;
  const comprobar = (f, c, nf, nc) => {
    if (!(nf >= 1)) throw new Error("The number of rows in the range must be at least 1.");
    if (!(nc >= 1)) throw new Error("The number of columns in the range must be at least 1.");
    if (!(f >= 1 && c >= 1 && f + nf - 1 <= maxFilas && c + nc - 1 <= maxCols)) {
      throw new Error("The coordinates of the range are outside the dimensions of the sheet.");
    }
  };
  const filas = (f, n) => comprobar(f, 1, n, 1);
  const columnas = (c, n) => comprobar(1, c, 1, n);
  const clave = (f, c) => f + "," + c;
  const vacia = (v) => v === "" || v === null || v === undefined;
  const ultima = (i) => {
    let m = 0;
    for (const [k, v] of celdas) if (!vacia(v)) m = Math.max(m, Number(k.split(",")[i]));
    return m;
  };
  const sinEfecto = (objeto) => new Proxy(objeto, { get: (t, n) => (n in t ? t[n] : () => objeto) });
  const rango = (f, c, nf, nc) => {
    const r = {
      getValues: () => {
        const out = [];
        for (let i = 0; i < nf; i++) {
          const fila = [];
          for (let j = 0; j < nc; j++) {
            const v = celdas.get(clave(f + i, c + j));
            fila.push(vacia(v) ? "" : v);
          }
          out.push(fila);
        }
        return out;
      },
      setValues: (valores) => {
        if (valores.length !== nf || valores.some((x) => x.length !== nc)) throw new Error("setValues: tamaño distinto del rango");
        escrituras.push({ fila: f, columna: c, valores: JSON.parse(JSON.stringify(valores)) });
        valores.forEach((x, i) => x.forEach((v, j) => celdas.set(clave(f + i, c + j), v)));
        return r;
      },
      clearContent: () => {
        for (let i = 0; i < nf; i++) for (let j = 0; j < nc; j++) celdas.delete(clave(f + i, c + j));
        return r;
      }
    };
    return sinEfecto(r);
  };
  const hoja = {
    getName: () => nombre,
    getMaxRows: () => maxFilas,
    getMaxColumns: () => maxCols,
    insertRowsAfter: (_, n) => { maxFilas += n; },
    insertColumnsAfter: (_, n) => { maxCols += n; },
    getLastRow: () => ultima(0),
    getLastColumn: () => ultima(1),
    getRange: (f, c, nf, nc) => {
      const [a, b] = [nf === undefined ? 1 : nf, nc === undefined ? 1 : nc];
      comprobar(f, c, a, b);
      return rango(f, c, a, b);
    },
    hideRows: (f, n) => filas(f, n === undefined ? 1 : n),
    showRows: (f, n) => filas(f, n === undefined ? 1 : n),
    hideColumns: (c, n) => columnas(c, n === undefined ? 1 : n),
    showColumns: (c, n) => columnas(c, n === undefined ? 1 : n),
    getDataRange: () => rango(1, 1, Math.max(ultima(0), 1), Math.max(ultima(1), 1)),
    __escrituras: escrituras
  };
  return new Proxy(hoja, { get: (t, n) => (n in t ? t[n] : () => undefined) });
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

module.exports = { cargarPrediccion, evaluar, hojaFalsa, hojaEscribible, planillaFalsa, serializar, serializarFila, ARCHIVO };
