"use strict";
/**
 * Carga legacy/apps-script-2026-12-07/test.gs (componente G) en un contexto vm de Node,
 * SIN modificarlo. Solo se usan sus funciones puras (calcularProbAprobacion_ y
 * calcularParalelos_) con datos inventados que llegan por la entrada estándar; las
 * constantes del archivo no se leen ni se copian. Las APIs de Google son stubs vacíos.
 *
 * Uso: echo '{"funcion": "calcularProbAprobacion_", "args": [datos, aprob]}' | node cargar-test-gs.js
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const RAIZ = path.resolve(__dirname, "..", "..");
const ARCHIVO = path.join(RAIZ, "legacy", "apps-script-2026-12-07", "test.gs");
const PERMITIDAS = new Set(["calcularProbAprobacion_", "calcularParalelos_"]);

function cargarTestGs() {
  const sandbox = { SpreadsheetApp: Object.freeze({}), console: console };
  const contexto = vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(ARCHIVO, "utf8"), contexto, { filename: ARCHIVO });
  return contexto;
}

function main() {
  const entrada = JSON.parse(fs.readFileSync(0, "utf8"));
  if (!PERMITIDAS.has(entrada.funcion)) throw new Error("función no permitida: " + entrada.funcion);
  const g = cargarTestGs();
  // Los argumentos se pasan como JSON al reino del contexto, para que Array y Object sean los suyos.
  g.__args = vm.runInContext("(" + JSON.stringify(entrada.args) + ")", g);
  let r;
  try {
    r = vm.runInContext(entrada.funcion + ".apply(null, __args)", g);
  } catch (e) {
    r = { error: String(e && e.message) };
  }
  process.stdout.write(JSON.stringify(r));
}

if (require.main === module) main();

module.exports = { cargarTestGs };
