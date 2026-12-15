"use strict";
/**
 * Genera tools/paridad/esperados/G-01.json … G-12.json ejecutando las funciones
 * ORIGINALES de PF_Todo.gs sobre fixtures/escenario-b/ (HANDOFF §11), y G-13 en
 * adelante con Prediccion.gs sobre fixtures/prediccion-a/ (esperados-prediccion.js;
 * G-18 en adelante, esperados-prediccion-salida.js).
 * Estos archivos son la referencia: manda el código, no el texto del HANDOFF.
 *
 * Uso: node tools/paridad/generar-esperados.js
 */
const fs = require("fs");
const path = require("path");
const { cargarMotor, plano, RAIZ } = require("./cargar-legacy");

const m = cargarMotor();
const DIR_B = path.join(RAIZ, "fixtures", "escenario-b");
const DIR_OUT = path.join(__dirname, "esperados");
const leer = (n) => JSON.parse(fs.readFileSync(path.join(DIR_B, n), "utf8"));

const HORARIO = leer("horario.json");
const PREDICCION = leer("prediccion.json");
const PARAM = leer("config.json");

/** Config del motor: pfConfigPorDefecto() con los parámetros del escenario. */
function config(busquedaLocal) {
  const c = m.pfConfigPorDefecto();
  c.semilla = PARAM.semilla;
  c.ventanaIdeal = PARAM.ventanaIdeal;
  c.usarBusquedaLocal = busquedaLocal;
  return c;
}

/** Copia profunda de la grilla (las celdas son primitivas). */
const copiarGrilla = (g) => g.map((f) => f.slice());

/**
 * Escenario completo sobre una grilla, como simularCompleto (PF_App.html l. 1890):
 * catálogo → cursos por alumno → fotografía → estado → resumen. Además, FO (pfRazones_).
 */
function escenario(grilla, busquedaLocal) {
  const cfg = config(busquedaLocal);
  const cat = m.pfConstruirCatalogo_(grilla, cfg);
  const cursos = m.pfCursosPorAlumno_(PREDICCION, cat, cfg);
  const foto = m.pfConstruirFotografia_(cursos, cat, cfg).fotografia;
  const est = m.pfEstadoDesdeFotografia_(foto, cat.bloquesPorParalelo, cfg.ventanaIdeal);
  const ocupacion = m.pfOcupacionCompleta_(cat, foto);
  const resumen = m.pfArmarResumen_(cat, ocupacion, est, PARAM.replicas, busquedaLocal, 8, foto);
  const razones = m.pfRazones_(cat, ocupacion, est, cfg);
  return { cfg, cat, cursos, foto, est, ocupacion, resumen, razones };
}

function estadoResumido(est) {
  return {
    totVentana: est.totVentana,
    totVentanaCruda: est.totVentanaCruda,
    totChoques: est.totChoques,
    conCarga: est.conCarga,
    histVentanaCruda: est.histVentanaCruda,
    histChoques: est.histChoques
  };
}

const casos = [];
function caso(id, descripcion, entradas, resultado) {
  casos.push({ id, caso: descripcion, entradas, resultado: plano(resultado) });
}

// ---------- G-01 ----------
const rnd = m.pfRandom_(12345);
caso("G-01", "pfRandom_ (mulberry32) con semilla 12345: 3 primeros valores",
  { semilla: 12345 }, [rnd(), rnd(), rnd()]);

// ---------- G-02 ----------
const V = PARAM.ventanaIdeal;
caso("G-02", "Ventanas (R-MET-01/02) y choques con V = 4", { ventanaIdeal: V },
  [[0, 2, 4], [0, 6], [0, 0]].map((b) => ({
    bloques: b,
    cruda: m.pfVentanaCruda_(b),
    penalizada: m.pfVentana_(b, V),
    choques: m.pfChoques_(b)
  })));

// ---------- G-03 ----------
const paralelos = ["ICI1241-1", "ICI124101", "FIN100-14-6", "MAT1002-X", "IER010-100", "ABC12", "CLAVE PROTEGIDA"];
const setA = { "FIN100-14": true };
const numeros = [2.35, -2.35, 0.04, 25700.5, 1234567.25];
caso("G-03", "Normalización (pfNormalizarParalelo_, pfCursoDesdeParalelo_, pfNormalizarCurso_) y pfFmt_",
  { paralelos, setAsignaturas: setA, numeros },
  {
    paralelos: paralelos.map((p) => {
      const n = m.pfNormalizarParalelo_(p);
      return { entrada: p, paralelo: n, asignatura: n === null ? null : m.pfCursoDesdeParalelo_(n) };
    }),
    token: {
      entrada: "FIN100-14",
      sinCorregir: m.pfNormalizarCurso_("FIN100-14", setA, false),
      corregido: m.pfNormalizarCurso_("FIN100-14", setA, true)
    },
    fmt: numeros.map((x) => ({ entrada: x, texto: m.pfFmt_(x) }))
  });

// ---------- G-04 a G-08: fotografía, estado, resumen, FO ----------
const con = escenario(HORARIO, true);
const sin = escenario(HORARIO, false);
const entradasB = { escenario: "fixtures/escenario-b", replicas: PARAM.replicas, semilla: PARAM.semilla, ventanaIdeal: V };

caso("G-04", "Fotografía con mejora local (pfCodificarFotografia_)",
  Object.assign({ usarBusquedaLocal: true }, entradasB),
  { texto: m.pfCodificarFotografia_(con.foto), fotografia: con.foto });
caso("G-05", "Fotografía sin mejora local (pfCodificarFotografia_)",
  Object.assign({ usarBusquedaLocal: false }, entradasB),
  { texto: m.pfCodificarFotografia_(sin.foto), fotografia: sin.foto });
caso("G-06", "Estado (pfEstadoDesdeFotografia_) y resumen (pfArmarResumen_) con mejora local",
  Object.assign({ usarBusquedaLocal: true }, entradasB),
  { estado: estadoResumido(con.est), resumen: con.resumen });
caso("G-07", "Estado y resumen sin mejora local",
  Object.assign({ usarBusquedaLocal: false }, entradasB),
  { estado: estadoResumido(sin.est), resumen: sin.resumen });
caso("G-08", "FO (pfRazones_, R-MET-06) con y sin mejora local", entradasB,
  { conMejoraLocal: con.razones, sinMejoraLocal: sin.razones });

// ---------- G-09 / G-10: sugerencias ----------
function sugerencias(reubicar) {
  const recursos = m.pfRecursos_(HORARIO, con.cat);
  const ctx = m.pfContexto_(con.cat, con.foto, con.cfg, recursos);
  return m.pfSugerencias_(con.est, ctx, "CCC3003-01", 1, 5, { reubicar });
}
const entradasSug = Object.assign({ usarBusquedaLocal: true, paralelo: "CCC3003-01", desde: 1, limite: 5 }, entradasB);
caso("G-09", "pfSugerencias_ para CCC3003-01 desde Lu 3-4 (id 1), con mejora local, sin reubicar: 5 primeras",
  Object.assign({ reubicar: false }, entradasSug), sugerencias(false));
caso("G-10", "pfSugerencias_ para CCC3003-01 desde Lu 3-4 (id 1), con mejora local, reubicando: 5 primeras",
  Object.assign({ reubicar: true }, entradasSug), sugerencias(true));

// ---------- G-11: verificación completa ----------
// Mover CCC3003-1 de Lu 3-4 a Mi 1-2 en S3, como moverEnGrilla (PF_App.html l. 1867):
// se mueven los desplazamientos 0, 1, 2 y 4 (Curso, Actividad, Profesores, Est); Sala no.
const movida = copiarGrilla(HORARIO);
const colS3 = movida[0].indexOf("S3");
const filaDesde = m.pfFilaDeBloque_(movida, 1);    // Lu 3-4
const filaHasta = m.pfFilaDeBloque_(movida, 14);   // Mi 1-2
if (m.pfNormalizarParalelo_(movida[filaDesde][colS3]) !== "CCC3003-01") throw new Error("G-11: origen inesperado");
[0, 1, 2, 4].forEach((o) => {
  movida[filaHasta][colS3 + o] = movida[filaDesde][colS3 + o];
  movida[filaDesde][colS3 + o] = "";
});
const despCon = escenario(movida, true);
const despSin = escenario(movida, false);
function resumenG11(antes, despues) {
  return {
    despues: {
      alumnosConChoque: despues.resumen.alumnosConChoque,
      choques: despues.resumen.choques,
      ventanasPorAlumno: despues.resumen.ventanasPorAlumno,
      desbalance: despues.resumen.desbalance,
      fo: despues.razones.foTotal,
      razones: despues.razones,
      fotografia: m.pfCodificarFotografia_(despues.foto)
    },
    delta: {
      alumnosConChoque: despues.resumen.alumnosConChoque - antes.resumen.alumnosConChoque,
      ventanasPorAlumno: despues.resumen.ventanasPorAlumno - antes.resumen.ventanasPorAlumno,
      desbalance: despues.resumen.desbalance - antes.resumen.desbalance
    }
  };
}
caso("G-11", "Verificación completa (simularCompleto reproducido): mover CCC3003-1 de Lu 3-4 a Mi 1-2 (S3)",
  Object.assign({ paralelo: "CCC3003-01", desde: 1, hasta: 14, sala: "S3" }, entradasB),
  { conMejoraLocal: resumenG11(con, despCon), sinMejoraLocal: resumenG11(sin, despSin) });

// ---------- G-12: combinaciones y salas libres ----------
const filaJu78 = m.pfFilaDeBloque_(HORARIO, 24);
caso("G-12", "pfCombinaciones_ y pfSalasLibres_ (Ju 7-8, id 24, Est 25)",
  { combinaciones: [["AAA1001", "BBB2002"], ["AAA1001", "BBB2002", "CCC3003"]], salasLibres: { bloque: 24, estudiantes: 25 } },
  {
    combinaciones: [
      m.pfCombinaciones_(con.cat, ["AAA1001", "BBB2002"]),
      m.pfCombinaciones_(con.cat, ["AAA1001", "BBB2002", "CCC3003"])
    ],
    salasLibres: m.pfSalasLibres_(HORARIO, filaJu78, -1, 25, con.cfg)
  });

// ---------- G-13 en adelante: predicción (Prediccion.gs, Sesión 14a) ----------
for (const c of require("./esperados-prediccion").casosPrediccion()) casos.push(c);
// ---------- G-18 en adelante: salida de la predicción (Sesión 14b) ----------
for (const c of require("./esperados-prediccion-salida").casosPrediccionSalida()) casos.push(c);

// ---------- escritura ----------
fs.mkdirSync(DIR_OUT, { recursive: true });
for (const c of casos) {
  fs.writeFileSync(path.join(DIR_OUT, c.id + ".json"), JSON.stringify(c, null, 2) + "\n");
}
console.log("Escritos " + casos.length + " archivos en " + path.relative(RAIZ, DIR_OUT));
