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

/**
 * Sesión 12: diagnósticos y exportar. Se cargan solo con cargarCliente({ diagnosticos: true }),
 * para no cambiar el contexto de las pruebas de la Sesión 11 (su horasFaltantes es un doble vacío).
 */
const FUNCIONES_DIAGNOSTICOS = [
  "fmt", "esc", "semestreDe", "nombreDe", "carrerasDe", "esPrestacion", "textoParalelo", "esA3Celda", "esA3",
  "salaParaTexto", "prioridadAct", "grupoSala", "sobra", "paralelosSinHorario", "horasFaltantes",
  "choquesDeMalla", "choquesDeMallaTodos", "textoChoqueMalla", "chocanEntre", "fueraDePlanilla", "tipoFuera",
  "profesoresAsig", "conflictosProfesorAsig", "conflictosDeProfesores", "solicitudesA3", "marcasA3Cambiadas",
  "sugerenciasSalasPropias", "clasesMoviblesDeSala", "sugerenciasDistribucion", "sobrecupoTotal", "celdasCambiadas",
  // parte C (exportar)
  "codigoTabla", "carrerasTabla", "audienciasTabla", "tablaHorarios", "gruposParaExportar", "clasesVisibles",
  "semanaComoTabla", "profesoresElegidos", "esDelProfesor", "profesoresDeLaClase", "siglasDeLaClase", "siglaDe",
  "esDeSalaMarcada", "directorio", "correoDe"
];
/** Constantes `var` de nivel superior que esas funciones leen. */
const VARIABLES_DIAGNOSTICOS = [
  "INICIOS", "HORAS", "DIAS", "SIN_CARRERA", "ORDEN_CARRERAS", "SALAS_PROPIAS", "PRIORIDAD_ACT", "piscisSinEspacio",
  "NOMBRES_CARRERA", "DIAS_LARGOS", "CAMPOS_TABLA", "camposTabla", "fuentesTabla"
];

/**
 * Sesión 11b: otras ediciones (R-EDI). Se cargan con cargarCliente({ ediciones: true }), que
 * carga también los diagnósticos (las usan eliminarFuera y las sugerencias de distribución).
 */
const FUNCIONES_EDICIONES = [
  "alternarA3", "eliminarFuera", "intercambiarSalas", "aplicarOpDistribucion", "aplicarDistribucion",
  "aplicarSugerenciaSala", "aplicarCambioSala", "abrirCambioSala", "cambiarSala", "cambiarTipo", "eliminarClase",
  "invertirProfesores"
];

/**
 * Sesión 13e: consultas que pidió la interfaz. Se cargan con cargarCliente({ consultas: true }),
 * que carga también los diagnósticos (tipoProfesor usa directorio).
 */
const FUNCIONES_CONSULTAS = ["siglasPorTipo", "tipoProfesor", "alumnosConClase"];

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

/** El texto de `var nombre = …;` de nivel superior (hasta el `;` fuera de llaves, corchetes y paréntesis). */
function extraerVariable(fuente, nombre) {
  const re = new RegExp("\\nvar " + nombre + "\\s*=", "g");
  const hallados = [];
  let x;
  while ((x = re.exec(fuente))) hallados.push(x.index + 1);
  if (hallados.length !== 1) throw new Error(nombre + ": " + hallados.length + " declaraciones en PF_App.html");
  let nivel = 0;
  for (let i = hallados[0]; i < fuente.length; i++) {
    const ch = fuente[i];
    if (ch === "'" || ch === '"' || ch === "`") {
      for (i++; i < fuente.length && fuente[i] !== ch; i++) if (fuente[i] === "\\") i++;
    } else if (ch === "/" && fuente[i + 1] === "/") {
      while (i < fuente.length && fuente[i] !== "\n") i++;
    } else if ("([{".indexOf(ch) !== -1) {
      nivel++;
    } else if (")]}".indexOf(ch) !== -1) {
      nivel--;
    } else if (ch === ";" && nivel === 0) {
      return fuente.slice(hallados[0], i + 1);
    }
  }
  throw new Error(nombre + ": declaración sin cerrar");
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

function cargarCliente(opciones) {
  const c = cargarMotor();
  const fuente = fs.readFileSync(HTML, "utf8");
  let codigo = GLOBALES + FUNCIONES.map(function (n) { return extraer(fuente, n); }).join("\n");
  if (opciones && (opciones.diagnosticos || opciones.ediciones || opciones.consultas)) {
    // La declaración posterior de horasFaltantes reemplaza al doble vacío de GLOBALES.
    codigo += "\n" + VARIABLES_DIAGNOSTICOS.map(function (n) { return extraerVariable(fuente, n); }).join("\n") +
      "\n" + FUNCIONES_DIAGNOSTICOS.map(function (n) { return extraer(fuente, n); }).join("\n");
  }
  if (opciones && opciones.ediciones) {
    codigo += "\nvar marcadosFuera = {};\n" + FUNCIONES_EDICIONES.map(function (n) { return extraer(fuente, n); }).join("\n");
  }
  if (opciones && opciones.consultas) {
    codigo += "\n" + FUNCIONES_CONSULTAS.map(function (n) { return extraer(fuente, n); }).join("\n");
  }
  vm.runInContext(codigo, c, { filename: HTML + " (funciones extraídas)" });
  return c;
}

/** Ejecuta `codigo` en el contexto y devuelve el valor de su última expresión. */
function evaluar(c, codigo) {
  return vm.runInContext(codigo, c);
}

module.exports = { cargarCliente, evaluar, extraer, extraerVariable, FUNCIONES, FUNCIONES_DIAGNOSTICOS, FUNCIONES_EDICIONES,
  FUNCIONES_CONSULTAS };
