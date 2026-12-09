/**
 * Datos del semestre 2026-1 (Navegador Académico: cursos de la Escuela y
 * prestación de servicios) y dos funciones que los cargan en la planilla:
 *
 *   actualizarProbAprobacion()  -> MALLAS, columna "prob_aprob"
 *   actualizarParalelos2026()   -> Asignaturas2027-1, columna "Paralelos 2026"
 *
 * Ambas muestran los cambios y piden confirmación si se ejecutan desde el menú.
 * Desde el editor no hay ventana: registran el resumen (Ver → Registros) y aplican.
 * Requiere Dialogos.gs.
 */

// sigla: [promedio simple del % de aprobación de sus secciones terminadas (0 a 1), n.º de secciones]
const APROBACION_2026_1 = {
  'FIS1002': [0.73, 10], 'FIS2120': [0.85, 1], 'FIS3149': [0.86, 2], 'ICA2121': [1.0, 1],
  'ICA213': [0.68, 1], 'ICA5164': [1.0, 1], 'ICD1140': [1.0, 1], 'ICD1341': [0.28, 2],
  'ICD1342': [0.53, 1], 'ICD1401': [0.97, 1], 'ICD2243': [1.0, 1], 'ICD2344': [1.0, 1],
  'ICD3148': [0.95, 1], 'ICD3149': [0.94, 1], 'ICD3350': [1.0, 1], 'ICD4156': [1.0, 1],
  'ICD4157': [1.0, 1], 'ICD4258': [1.0, 1], 'ICD4359': [0.94, 1], 'ICD5167': [1.0, 1],
  'ICD5366': [1.0, 1], 'ICD5465': [1.0, 1], 'ICD5468': [0.92, 1], 'ICD5570': [1.0, 2],
  'ICD6473': [1.0, 1], 'ICD6572': [1.0, 4], 'ICI1241': [0.475, 6], 'ICI1242': [0.505, 2],
  'ICI1243': [1.0, 4], 'ICI1458': [0.93, 4], 'ICI2145': [0.9733, 3], 'ICI2240': [0.935, 2],
  'ICI2241': [0.75, 1], 'ICI3000': [1.0, 1], 'ICI3240': [0.8567, 3], 'ICI3244': [0.9433, 3],
  'ICI3245': [0.9933, 3], 'ICI3344': [1.0, 2], 'ICI4000': [0.97, 1], 'ICI4150': [1.0, 2],
  'ICI4151': [0.9625, 4], 'ICI4242': [1.0, 1], 'ICI4244': [0.98, 2], 'ICI4247': [1.0, 2],
  'ICI4344': [0.9567, 3], 'ICI5247': [0.985, 2], 'ICI5441': [0.9833, 3], 'ICI5442': [1.0, 2],
  'ICI5475': [0.97, 2], 'ICI5540': [1.0, 1], 'ICI5541': [1.0, 4], 'ICI5542': [1.0, 1],
  'ICI5545': [0.975, 2], 'ICI6440': [0.97, 1], 'ICI6441': [1.0, 1], 'ICI6442': [1.0, 1],
  'ICI6540': [0.766, 10], 'ICI6541': [1.0, 13], 'INF1211': [0.3, 4], 'INF1212': [0.9533, 3],
  'INF1214': [0.65, 2], 'INF1413': [0.8767, 3], 'INF2121': [0.7433, 3], 'INF2223': [0.9, 2],
  'INF2236': [0.76, 1], 'INF2322': [0.785, 2], 'INF298': [1.0, 1], 'INF3000': [1.0, 1],
  'INF3132': [0.95, 2], 'INF3233': [0.87, 2], 'INF3234': [0.99, 2], 'INF3235': [0.93, 2],
  'INF3242': [1.0, 1], 'INF3340': [1.0, 1], 'INF4243': [0.5, 1], 'INF4353': [0.94, 1],
  'INF4457': [0.945, 2], 'INF4541': [0.7, 5], 'INF4552': [0.98, 2], 'INF4556': [1.0, 13],
  'INF4560': [1.0, 2], 'ING9001': [0.8705, 40], 'ING9002': [0.8893, 29], 'ING9003': [0.9007, 44],
  'ING9004': [0.95, 23], 'MAT1001': [0.625, 8], 'MAT1002': [0.3286, 7], 'MAT1003': [0.7037, 8],
  'MAT1004': [0.6118, 11], 'MAT3105': [1.0, 1], 'OII421': [0.89, 1], 'OII438': [0.98, 1],
  'OII450': [0.98, 1], 'OII461': [0.87, 1], 'OII463': [0.93, 1], 'OII465': [0.94, 1],
  'OII466': [0.89, 1], 'OII467': [1.0, 1], 'QUI1149': [1.0, 1], 'QUI127': [0.885, 2],
};

// sigla: número de secciones (paralelos) dictadas en 2026-1
const PARALELOS_2026_1 = {
  'FIS1002': 10, 'FIS2120': 1, 'FIS3149': 2, 'ICA2121': 1, 'ICA213': 1, 'ICA5164': 1, 'ICD1140': 1,
  'ICD1341': 2, 'ICD1342': 1, 'ICD1401': 1, 'ICD2243': 1, 'ICD2344': 1, 'ICD3148': 1, 'ICD3149': 1,
  'ICD3350': 1, 'ICD4156': 1, 'ICD4157': 1, 'ICD4258': 1, 'ICD4359': 1, 'ICD5167': 1, 'ICD5366': 1,
  'ICD5465': 1, 'ICD5468': 1, 'ICD5570': 10, 'ICD6473': 1, 'ICD6572': 6, 'ICI1241': 6,
  'ICI1242': 2, 'ICI1243': 4, 'ICI1458': 4, 'ICI2145': 3, 'ICI2240': 3, 'ICI2241': 1, 'ICI3000': 1,
  'ICI3240': 3, 'ICI3244': 3, 'ICI3245': 3, 'ICI3344': 2, 'ICI4000': 1, 'ICI4150': 2, 'ICI4151': 4,
  'ICI4242': 1, 'ICI4244': 2, 'ICI4247': 2, 'ICI4344': 3, 'ICI5247': 2, 'ICI5440': 1, 'ICI5441': 3,
  'ICI5442': 2, 'ICI5475': 2, 'ICI5540': 1, 'ICI5541': 15, 'ICI5542': 1, 'ICI5545': 2,
  'ICI6440': 1, 'ICI6441': 1, 'ICI6442': 1, 'ICI6540': 15, 'ICI6541': 15, 'INF1211': 4,
  'INF1212': 3, 'INF1214': 2, 'INF1413': 3, 'INF2121': 3, 'INF2223': 2, 'INF2236': 1, 'INF2322': 2,
  'INF298': 1, 'INF3000': 1, 'INF3132': 2, 'INF3233': 2, 'INF3234': 2, 'INF3235': 2, 'INF3242': 1,
  'INF3340': 1, 'INF4243': 1, 'INF4353': 1, 'INF4457': 2, 'INF4541': 5, 'INF4552': 2,
  'INF4556': 15, 'INF4560': 15, 'ING9001': 40, 'ING9002': 29, 'ING9003': 44, 'ING9004': 23,
  'MAT1001': 8, 'MAT1002': 7, 'MAT1003': 8, 'MAT1004': 11, 'MAT3105': 1, 'OII421': 1, 'OII438': 1,
  'OII450': 1, 'OII461': 1, 'OII463': 1, 'OII465': 1, 'OII466': 1, 'OII467': 1, 'PME200': 1,
  'QUI1149': 1, 'QUI127': 2,
};

const DATOS_HOJA_ASIGNATURAS = 'Asignaturas2027-1';

// ---------------------------------------------------------------------------
// prob_aprob en MALLAS
// ---------------------------------------------------------------------------

/**
 * Para cada fila junta la clave y sus equivalentes ("Homologaciones" y
 * "Se Dicta Homologable?") que tengan dato, y promedia sus % de aprobación.
 * Las filas sin ningún curso con dato no se tocan.
 */
function actualizarProbAprobacion() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const hoja = ss.getSheetByName('MALLAS');
  if (!hoja) throw new Error('No encuentro la hoja "MALLAS".');
  const r = calcularProbAprobacion_(hoja.getDataRange().getValues(), APROBACION_2026_1);
  if (!r.cambios.length) { avisarUi_('prob_aprob ya está al día.'); return; }

  const muestra = r.cambios.slice(0, 40).map(c =>
    `${c.clave} (${c.carrera}): ${c.antes === '' ? '—' : c.antes} → ${c.nuevo}` +
    (c.cursos.length > 1 ? `  [${c.cursos.join(', ')}]` : ''));
  const ok = confirmar_(
    `Se actualizará prob_aprob en ${r.cambios.length} filas` +
    (r.cambios.length > 40 ? ' (se muestran 40):' : ':') + '\n\n' + muestra.join('\n') +
    `\n\nSin dato 2026-1 (se mantienen): ${r.sinDato.join(', ') || 'ninguna'}.\n\n¿Escribir en MALLAS?`);
  if (!ok) return;
  hoja.getRange(2, r.col + 1, r.columna.length, 1).setValues(r.columna);
  ss.toast(`${r.cambios.length} filas actualizadas.`, 'prob_aprob', 5);
}

function calcularProbAprobacion_(datos, aprob) {
  const e = datos[0].map(x => String(x).trim());
  const iC = e.indexOf('Clave'), iP = e.indexOf('prob_aprob'), iH = e.indexOf('Homologaciones'),
        iA = e.indexOf('Se Dicta Homologable?'), iK = e.indexOf('Carrera');
  if ([iC, iP, iH, iA].includes(-1)) {
    throw new Error('MALLAS necesita "Clave", "prob_aprob", "Homologaciones" y "Se Dicta Homologable?".');
  }
  const lista = v => String(v).split(',').map(s => s.trim()).filter(Boolean);
  const columna = [], cambios = [], sinDato = [];
  for (let i = 1; i < datos.length; i++) {
    const f = datos[i];
    const clave = String(f[iC]).trim();
    if (!clave) { columna.push([f[iP]]); continue; }
    const grupo = [...new Set([clave, ...lista(f[iH]), ...lista(f[iA])])].filter(k => aprob[k]);
    if (!grupo.length) { columna.push([f[iP]]); sinDato.push(clave); continue; }
    const nuevo = Math.round(grupo.reduce((s, k) => s + aprob[k][0], 0) / grupo.length * 100) / 100;
    const antes = typeof f[iP] === 'number' ? f[iP] : parseFloat(String(f[iP]).replace(',', '.'));
    columna.push([nuevo]);
    if (isNaN(antes) || Math.abs(antes - nuevo) > 0.005) {
      cambios.push({ clave, carrera: iK === -1 ? '' : String(f[iK]).trim(),
                     antes: isNaN(antes) ? '' : antes, nuevo, cursos: grupo });
    }
  }
  return { col: iP, columna, cambios, sinDato: [...new Set(sinDato)] };
}

// ---------------------------------------------------------------------------
// Paralelos 2026 en Asignaturas2027-1
// ---------------------------------------------------------------------------

/** Escribe cuántos paralelos tuvo cada sigla en 2026-1. Las que no tienen dato no se tocan. */
function actualizarParalelos2026() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const hoja = ss.getSheetByName(DATOS_HOJA_ASIGNATURAS);
  if (!hoja) throw new Error(`No encuentro la hoja "${DATOS_HOJA_ASIGNATURAS}".`);
  const r = calcularParalelos_(hoja.getDataRange().getValues(), PARALELOS_2026_1);

  const ok = confirmar_(
    `${DATOS_HOJA_ASIGNATURAS}: se escribirán los paralelos 2026-1 en la columna ` +
    `"${r.titulo}" para ${r.conDato} asignaturas (${r.cambios} cambian).\n\n` +
    `Sin dato 2026-1 (no se tocan): ${r.sinDato.join(', ') || 'ninguna'}.\n\n¿Escribir?`);
  if (!ok) return;
  hoja.getRange(2, r.col + 1, r.columna.length, 1).setValues(r.columna);
  ss.toast(`${r.conDato} asignaturas con paralelos 2026-1.`, DATOS_HOJA_ASIGNATURAS, 5);
}

function calcularParalelos_(datos, paralelos) {
  const norm = x => String(x).replace(/\s+/g, ' ').trim();
  const e = datos[0].map(norm);
  const iC = e.indexOf('Clave');
  const iP = e.findIndex(h => /^paralelos 2026$/i.test(h));
  if (iC === -1 || iP === -1) {
    throw new Error('La hoja necesita las columnas "Clave" y "Paralelos 2026" en la fila 1.');
  }
  const columna = [], sinDato = [];
  let conDato = 0, cambios = 0;
  for (let i = 1; i < datos.length; i++) {
    const clave = String(datos[i][iC]).trim();
    const actual = datos[i][iP];
    if (clave && paralelos[clave] !== undefined) {
      columna.push([paralelos[clave]]);
      conDato++;
      if (actual !== paralelos[clave]) cambios++;
    } else {
      columna.push([actual]);
      if (clave && !/^OII$/.test(clave)) sinDato.push(clave);
    }
  }
  return { col: iP, titulo: e[iP], columna, conDato, cambios, sinDato };
}