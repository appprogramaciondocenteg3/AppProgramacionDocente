"use strict";
/**
 * Carga el motor antiguo (legacy/apps-script-2026-12-07/PF_Todo.gs) en un
 * contexto vm de Node, SIN modificarlo. Las APIs de Google se reemplazan por
 * stubs vacíos: el motor puro no las usa y, si alguna función las llamara,
 * fallaría de forma visible en vez de inventar un resultado.
 *
 * Uso: const motor = require("./cargar-legacy").cargarMotor();
 *      motor.pfRandom_(12345)();
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const RAIZ = path.resolve(__dirname, "..", "..");
const ARCHIVO = path.join(RAIZ, "legacy", "apps-script-2026-12-07", "PF_Todo.gs");

function stubVacio() {
  // Objeto al que se le puede pedir cualquier propiedad: devuelve undefined.
  return Object.freeze({});
}

function cargarMotor() {
  const codigo = fs.readFileSync(ARCHIVO, "utf8");
  const registro = [];
  const sandbox = {
    SpreadsheetApp: stubVacio(),
    PropertiesService: stubVacio(),
    CacheService: stubVacio(),
    Utilities: stubVacio(),
    HtmlService: stubVacio(),
    Session: stubVacio(),
    LockService: stubVacio(),
    ScriptApp: stubVacio(),
    DriveApp: stubVacio(),
    Logger: { log: function (x) { registro.push(String(x)); } },
    console: console
  };
  const contexto = vm.createContext(sandbox);
  vm.runInContext(codigo, contexto, { filename: ARCHIVO });
  contexto.__registroLogger = registro;
  return contexto;
}

/** Copia una estructura del contexto vm a objetos normales de este reino. */
function plano(x) {
  return x === undefined ? null : JSON.parse(JSON.stringify(x));
}

module.exports = { cargarMotor, plano, RAIZ, ARCHIVO };
