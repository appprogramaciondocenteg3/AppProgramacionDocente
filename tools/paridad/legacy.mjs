// Carga el motor antiguo desde legacy/ para ejecutarlo en Node.
//
// Lee legacy/apps-script-2026-12-07/PF_Todo.gs y lo evalúa tal cual en un contexto aislado (vm).
// No lo copia ni lo edita: legacy/ es de solo lectura. Las funciones puras del motor (PF_Indice,
// PF_Metricas, PF_Recursos, PF_Delta…) no usan APIs de Google, así que corren sin cambios.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

export const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
export const RUTA_PF_TODO = path.join(RAIZ, "legacy", "apps-script-2026-12-07", "PF_Todo.gs");

/** Devuelve el contexto con todas las funciones globales de PF_Todo.gs (pfRandom_, runTestsPF…). */
export function cargarLegacy() {
  const codigo = fs.readFileSync(RUTA_PF_TODO, "utf8");
  // Logger es la única API de Apps Script que usan las funciones puras (runTestsPF escribe su salida).
  const contexto = { Logger: { log() {} } };
  vm.createContext(contexto);
  vm.runInContext(codigo, contexto, { filename: RUTA_PF_TODO });
  // Los objetos integrados del contexto (JSON, Array…) no se ven como propiedades desde fuera.
  contexto.__JSON = vm.runInContext("JSON", contexto);
  return contexto;
}

/**
 * Copia un valor al «reino» del contexto: los arreglos y objetos creados aquí tienen otros
 * prototipos que los del código antiguo. Pasarlos por el JSON del contexto los hace nativos allá.
 */
export function aLegacy(legacy, valor) {
  return legacy.__JSON.parse(JSON.stringify(valor));
}

/** Copia un resultado del código antiguo a objetos simples de este lado. */
export function deLegacy(valor) {
  return JSON.parse(JSON.stringify(valor));
}
