/**
 * Copia los cursos de la hoja de asignaturas activa (donde estás parado) a
 * CursosYProfes: una fila por paralelo, con la Clave en B y el número de paralelo
 * en C, según la cantidad de paralelos de la columna Q.
 *
 *   - Respalda CursosYProfes antes de escribir.
 *   - Los datos escritos a mano (profesor, tipo docente, correos, etc.) se
 *     conservan para cada paralelo que ya existía (misma clave y número).
 *   - Las fórmulas de las demás columnas se extienden a todas las filas.
 *   - Avisa qué paralelos con profesor asignado desaparecen.
 * Requiere Dialogos.gs.
 *
 * Menú: .addItem('Copiar cursos a CursosYProfes', 'copiarCursosAProfes')
 */

const COPIA_CONFIG = {
  HOJA_DESTINO: 'CursosYProfes',
  COL_PARALELOS: 'Q',          // en la hoja de asignaturas
  COL_CLAVE_DESTINO: 2,        // B
  COL_PAR_DESTINO: 3,          // C
};

function copiarCursosAProfes() {
  const C = COPIA_CONFIG;
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const origen = ss.getActiveSheet();
  const destino = ss.getSheetByName(C.HOJA_DESTINO);
  if (!destino) throw new Error(`No encuentro la hoja "${C.HOJA_DESTINO}".`);
  if (origen.getName() === C.HOJA_DESTINO) {
    throw new Error('Párate en la hoja de asignaturas (por ejemplo Asignaturas2027-1) antes de copiar.');
  }

  // 1. Paralelos a crear, desde la hoja activa
  const datosO = origen.getDataRange().getValues();
  const encO = datosO[0].map(h => String(h).replace(/\s+/g, ' ').trim());
  const iClave = encO.indexOf('Clave');
  if (iClave === -1) throw new Error(`La hoja "${origen.getName()}" no tiene la columna "Clave".`);
  const iPar = letraAColumna_(C.COL_PARALELOS) - 1;
  const paralelos = [];
  const sinNumero = [];
  const vistas = new Set();
  for (let i = 1; i < datosO.length; i++) {
    const clave = String(datosO[i][iClave]).trim();
    if (!clave || vistas.has(clave)) continue;
    vistas.add(clave);
    const v = datosO[i][iPar];
    const n = typeof v === 'number' ? v : parseFloat(String(v).replace(',', '.'));
    if (!isFinite(n)) { if (String(v).trim() !== '') sinNumero.push(`${clave} ("${v}")`); continue; }
    for (let p = 1; p <= Math.round(n); p++) paralelos.push([clave, p]);
  }
  if (!paralelos.length) throw new Error(`La columna ${C.COL_PARALELOS} de "${origen.getName()}" no tiene paralelos.`);

  // 2. Estado actual de CursosYProfes
  const ancho = destino.getLastColumn();
  const ultima = Math.max(destino.getLastRow(), 2);
  const encD = destino.getRange(1, 1, 1, ancho).getValues()[0].map(String);
  const valores = destino.getRange(2, 1, ultima - 1, ancho).getValues();
  const formulas = destino.getRange(2, 1, ultima - 1, ancho).getFormulas();
  const fijas = [C.COL_CLAVE_DESTINO, C.COL_PAR_DESTINO];
  const modelo = [];      // por columna: fila con fórmula a copiar, o null si es manual
  for (let c = 0; c < ancho; c++) {
    const i = formulas.findIndex(f => f[c] !== '');
    modelo.push(i === -1 ? null : i + 2);
  }
  const manuales = [];
  for (let c = 1; c <= ancho; c++) if (!fijas.includes(c) && modelo[c - 1] === null) manuales.push(c);

  // Datos manuales por paralelo existente
  const clave = (k, p) => `${String(k).trim()}-${Math.round(Number(p))}`;
  const previos = new Map();
  valores.forEach(f => {
    const k = String(f[C.COL_CLAVE_DESTINO - 1]).trim();
    if (!k) return;
    previos.set(clave(k, f[C.COL_PAR_DESTINO - 1]), manuales.map(c => f[c - 1]));
  });
  const nuevos = new Set(paralelos.map(([k, p]) => clave(k, p)));
  const conDatos = fila => fila.some(v => v !== '' && v !== null);
  const perdidos = [...previos].filter(([k, f]) => !nuevos.has(k) && conDatos(f)).map(([k]) => k);
  const conservados = paralelos.filter(([k, p]) => previos.has(clave(k, p))).length;

  // 3. Confirmación
  const n = paralelos.length;
  const nCursos = new Set(paralelos.map(p => p[0])).size;
  const ok = confirmar_(
    `Se copiarán ${nCursos} cursos de "${origen.getName()}" a ${C.HOJA_DESTINO}: ` +
    `${n} paralelos (columna ${C.COL_PARALELOS}, "${encO[iPar] || ''}").\n\n` +
    `${conservados} paralelos ya existían y conservan sus datos (${manuales.map(c => encD[c - 1]).join(', ')}).\n` +
    `${n - conservados} paralelos son nuevos y quedan sin profesor.\n` +
    (perdidos.length ? `\nDesaparecen paralelos con datos: ${perdidos.join(', ')}.\n` : '') +
    (sinNumero.length ? `\nSin número de paralelos (se omiten): ${sinNumero.join(', ')}.\n` : '') +
    `\nSe hará un respaldo de ${C.HOJA_DESTINO}. ¿Continuar?`);
  if (!ok) return;

  // 4. Respaldo
  const sello = Utilities.formatDate(new Date(), ss.getSpreadsheetTimeZone(), 'yyyy-MM-dd HH:mm');
  destino.copyTo(ss).setName(`${C.HOJA_DESTINO} (respaldo ${sello})`);

  // 5. Filas suficientes y fórmulas extendidas (antes de sobrescribir)
  if (destino.getMaxRows() < n + 1) destino.insertRowsAfter(destino.getMaxRows(), n + 1 - destino.getMaxRows());
  for (let c = 1; c <= ancho; c++) {
    const m = modelo[c - 1];
    if (m !== null && !fijas.includes(c)) destino.getRange(m, c).copyTo(destino.getRange(2, c, n, 1));
  }

  // 6. Clave, paralelo y datos manuales
  destino.getRange(2, C.COL_CLAVE_DESTINO, n, 1).setValues(paralelos.map(p => [p[0]]));
  destino.getRange(2, C.COL_PAR_DESTINO, n, 1).setValues(paralelos.map(p => [p[1]]));
  manuales.forEach((c, j) => {
    destino.getRange(2, c, n, 1).setValues(paralelos.map(([k, p]) => {
      const f = previos.get(clave(k, p));
      return [f ? f[j] : ''];
    }));
  });

  // 7. Limpiar filas sobrantes
  if (destino.getLastRow() > n + 1) {
    destino.getRange(n + 2, 1, destino.getLastRow() - n - 1, ancho).clearContent();
  }
  ss.toast(`${n} paralelos copiados a ${C.HOJA_DESTINO}.`, 'Cursos', 6);
}

function letraAColumna_(letra) {
  let n = 0;
  for (const ch of String(letra).toUpperCase()) n = n * 26 + (ch.charCodeAt(0) - 64);
  return n;
}