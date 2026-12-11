"use strict";
/**
 * Carga funciones del NAVEGADOR (legacy/apps-script-2026-12-07/PF_App.html) junto al
 * motor antiguo (PF_Todo.gs, vía cargar-legacy.js), SIN modificar legacy/.
 *
 * Extrae del HTML solo las funciones nombradas en FUNCIONES (un escáner de llaves que
 * respeta textos y comentarios) y las evalúa en el mismo contexto vm del motor, con las
 * variables globales de la app declaradas (cfg, ctx, grilla, catalogo, recursos,
 * salasInfo, mov, asig, pendientes, pilaDeshacer, versionHorario, resumen, D…). La
 * interfaz (pintar*, elegirClase, avisoDetalle, $…) son funciones vacías y
 * filasPrediccion() devuelve la variable global __PREDICCION (filas ya decodificadas).
 *
 * Uso (desde Node):
 *   const cl = require("./cargar-cliente");
 *   const c = cl.cargarCliente();
 *   cl.evaluar(c, "grilla = ...; moverEnGrilla(grilla, e, 9, 13, 'X-01', [])");
 * En el contexto, `m` es el propio contexto (como en cargar-legacy: m.pfConstruirCatalogo_).
 * Sirve a backend/tests (fixture legacy_cliente); ver specs/cambios/SPEC.md.
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { cargarMotor, RAIZ } = require("./cargar-legacy");

const HTML = path.join(RAIZ, "legacy", "apps-script-2026-12-07", "PF_App.html");

/** Funciones del navegador que se cargan (lógica de cambios, R-MOV-06/08, R-ASG, R-GUA-01). */
const FUNCIONES = [
  "R", "reconstruir", "calcularResumen", "armarSalas", "usarFotografia", "generarFotografia",
  "moverEnGrilla", "simularCompleto", "repartirDeNuevo", "simulacionActual", "simularDestino",
  "aplicarMovimiento", "deshacerUltimo", "grillaConClase", "simularAgregar", "estimarAgregar", "agregarClase"
];

/** Globales de la app (PF_App.html l. 204-214 y 1886) y lo que la interfaz pone. */
const GLOBALES =
  "var m = this;\n" +
  "var D = { prediccion: null }, cfg, grilla, catalogo, recursos, ctx, salasInfo, resumenInicial, resumen;\n" +
  "var vista = { combinacion: null }, versionHorario = 0, mov = null, asig = null, bloqueVisto = null;\n" +
  "var pendientes = [], grillaOriginal = null, pilaDeshacer = [];\n" +
  "var simBase = { version: -1, resumen: null };\n" +
  "var __PREDICCION = null;\n" +
  "function filasPrediccion() { return __PREDICCION; }\n" +
  "function $() { return { checked: false, disabled: false, textContent: '' }; }\n" +
  "function horasFaltantes() { return {}; }\n" +
  ["pintarTodo", "pintarGrilla", "pintarDetalle", "pintarCifras", "elegirClase", "avisoDetalle", "guardar",
   "guardarFotografia"].map(function (n) { return "function " + n + "() {}\n"; }).join("");

/** Fin (exclusivo) del bloque que empieza en la llave `inicio`, saltando textos y comentarios. */
function finDeBloque(fuente, inicio) {
  let nivel = 0;
  for (let i = inicio; i < fuente.length; i++) {
    const ch = fuente[i];
    if (ch === "'" || ch === '"' || ch === "`") {
      for (i++; i < fuente.length && fuente[i] !== ch; i++) if (fuente[i] === "\\") i++;
    } else if (ch === "/" && fuente[i + 1] === "/") {
      while (i < fuente.length && fuente[i] !== "\n") i++;
    } else if (ch === "/" && fuente[i + 1] === "*") {
      i = fuente.indexOf("*/", i + 2) + 1;
    } else if (ch === "{") {
      nivel++;
    } else if (ch === "}") {
      nivel--;
      if (nivel === 0) return i + 1;
    }
  }
  throw new Error("bloque sin cerrar desde " + inicio);
}

/** El texto de `function nombre(...) {...}` de nivel superior en el HTML. */
function extraer(fuente, nombre) {
  const re = new RegExp("\\nfunction " + nombre + "\\s*\\(", "g");
  const hallados = [];
  let x;
  while ((x = re.exec(fuente))) hallados.push(x.index + 1);
  if (hallados.length !== 1) throw new Error(nombre + ": " + hallados.length + " definiciones en PF_App.html");
  const inicio = hallados[0];
  const llave = fuente.indexOf("{", fuente.indexOf(")", inicio));
  return fuente.slice(inicio, finDeBloque(fuente, llave));
}

function cargarCliente() {
  const c = cargarMotor();
  const fuente = fs.readFileSync(HTML, "utf8");
  const codigo = GLOBALES + FUNCIONES.map(function (n) { return extraer(fuente, n); }).join("\n");
  vm.runInContext(codigo, c, { filename: HTML + " (funciones extraídas)" });
  return c;
}

/** Ejecuta `codigo` en el contexto y devuelve el valor de su última expresión. */
function evaluar(c, codigo) {
  return vm.runInContext(codigo, c);
}

module.exports = { cargarCliente, evaluar, extraer, FUNCIONES };
