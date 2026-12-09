"use strict";
/**
 * Ejecuta runTestsPF del código antiguo, tal cual, e informa el resultado.
 * Uso: node tools/paridad/run-tests-pf.js   (código de salida 0 si «TODO OK»)
 */
const { cargarMotor } = require("./cargar-legacy");

const motor = cargarMotor();
const texto = motor.runTestsPF();
const lineas = texto.split("\n");
const ultima = lineas[lineas.length - 1];
const afirmaciones = lineas.filter(function (l) { return /^(OK   |FALLA )/.test(l); });
const fallas = afirmaciones.filter(function (l) { return l.indexOf("FALLA") === 0; });

if (process.argv.includes("--detalle")) console.log(texto);
else fallas.forEach(function (l) { console.log(l); });

console.log("Resultado de runTestsPF: " + ultima);
console.log("Afirmaciones reales (líneas OK/FALLA): " + afirmaciones.length +
  " · fallas: " + fallas.length);
console.log("Nota: runTestsPF agrega una línea vacía antes de contar, así que " +
  "«N comprobaciones» = N − 1 afirmaciones.");
process.exit(ultima.indexOf("TODO OK") === 0 ? 0 : 1);
