/**
 * Predicción de inscripciones: versión Apps Script del notebook Predictor2026.
 *
 * Simula N réplicas del semestre y escribe en la hoja PREDICCION, como valores:
 *   - A:B  correlativo y asignaturas de cada alumno simulado (desde la fila 2)
 *   - G:I  demanda por réplica: de la malla de la fila (G), de la sigla tomada con su
 *          propia clave (H, "Total sin HOM") y tomada como reemplazo de un HOM (I)
 *   - J    max_real: alumnos de cualquier malla que podrían tomar la sigla con su propia
 *          clave (pendiente y prerrequisitos aprobados o en curso); techo de H
 *   - K    Reprueban: alumnos de todas las mallas que cursan la asignatura este
 *          semestre y la reprueban en la simulación (promedio por réplica)
 *   - I…   matriz de co-ocurrencia: fracción de quienes toman la asignatura de la
 *          fila que también toman la de la columna
 *
 * Las filas y columnas de la matriz son las filas marcadas SI en MALLAS, en el mismo
 * orden y con el semestre de cada fila. Una asignatura que está en SI en varias
 * mallas aparece una vez por malla (por ejemplo MAT1001 en ICD, ICI e INF).
 * Cada fila cuenta solo a los alumnos de su malla: G es su demanda por réplica y
 * la matriz, la fracción de ellos que también toma la asignatura de la columna.
 * H es la demanda de la sigla tomada con su propia clave, sumando todas las mallas,
 * e I la de quienes la toman como reemplazo de un ramo HOM. H + I es la demanda total.
 * Los optativos virtuales OPT_4CR_* no entran en la matriz.
 *
 * Diferencias con el notebook:
 *   - Cada alumno usa la malla de su carrera (créditos, semestre, prerrequisitos
 *     y peso de cuello de botella).
 *   - El peso de cuello de botella cuenta asignaturas dependientes distintas
 *     dentro de la malla, sin inflar los ramos comunes a varias carreras.
 *   - El optativo tiene un prerrequisito por carrera.
 *   - Asignaturas HOM: el alumno avanza con la clave de su malla (semestre,
 *     prerrequisitos, dependientes), pero toma y ocupa créditos con el curso que
 *     se dicta según "Se Dicta Homologable?", elegido al azar si hay varios.
 *     Ese curso es el que aparece en la columna B y en la demanda.
 *   - Lo que cursa ahora por homologación se aprueba con la probabilidad del
 *     curso que realmente toma (configurable).
 *   - Generador aleatorio con semilla: misma semilla, mismo resultado.
 *   - No lee el RUT: la salida usa solo el correlativo.
 *   - Ramos que no se pueden tomar juntos (ver PRED_INCOMPAT al final): si dos ramos
 *     de servicio chocan con cualquier combinación de paralelos en HorariosYSalas,
 *     el alumno se queda con el que toma primero (el de menor semestre) y el otro
 *     se posterga; sus créditos quedan para el ramo siguiente.
 */

const PRED_CONFIG = {
  HOJA_ALUMNOS: 'ALUMNOS',
  HOJA_MALLAS: 'MALLAS',
  HOJA_SALIDA: 'PREDICCION',

  N_SIMULACIONES: 20,
  SEMILLA: 12345,
  MAX_CREDITOS: 23,
  RUIDO_PROB: 0.1,        // ± absoluto sobre prob_aprob, por asignatura y réplica
  RUIDO_PRIORIDAD: 0.1,   // ± relativo sobre la prioridad, por alumno y ramo
  PESO_PRERREQ: 0.1,      // puntos por cada asignatura que depende de esta
  SEMESTRE_TOPE: 13,      // prioridad base = SEMESTRE_TOPE - semestre

  N_OPTATIVOS: 4,
  CREDITOS_OPTATIVO: 4,
  PREFIJO_OPTATIVO_EN_CURSO: 'OII',

  // true: lo que cursa por homologación se aprueba con la prob_aprob del curso
  // que realmente toma; false: con la de la clave de su malla.
  PROB_DEL_CURSO_REAL: true,

  // Período que se predice: true = primer semestre (impar), false = segundo (par).
  PERIODO_IMPAR: true,
  // Un ramo HOM de semestre de la otra paridad (que normalmente no se dicta en este
  // período) solo lo toman alumnos atrasados: los que por su avance en créditos
  // (aprobado más lo que cursan ahora) ya completaron ese semestre de su malla.
  RESTRINGIR_HOM_ADELANTO: true,

  // Alumnos nuevos de primer año por carrera. Cada uno toma los ramos de 1.er
  // semestre de su malla que se dictan (o su reemplazo, si son HOM).
  INGRESOS: { ICI: 0, ICD: 0, INF: 0 },
  PRERREQ_OPTATIVO: { ICD: ['ICD3153'], ICI: ['ICI3170'], INF: ['INF2223'] },

  // Traduce carrera y código de plan de ALUMNOS al código de malla de MALLAS.
  // Gana la primera regla que calza, así que el orden importa. "plan" es opcional.
  CARRERAS: [
    { codigo: 'ICI_', patron: /CIVIL.*INFORMATICA/, plan: '101-1' },
    { codigo: 'INF_', patron: /EJECUCION.*INFORMATICA/ },
    { codigo: 'ICD', patron: /CIENCIA DE DATOS/ },
    { codigo: 'ICI', patron: /CIVIL.*INFORMATICA/ },
    { codigo: 'INF', patron: /INFORMATICA/ },
  ],

  // Forma de la hoja PREDICCION
  FILA_PRIMER_ALUMNO: 2,
  FILA_ETIQUETAS_COLUMNA: 1,
  FILA_PRIMERA_MATRIZ: 3,
  COL_ETIQUETAS_FILA: 5,   // E
  COL_TOTAL: 7,            // G malla, H total sin HOM, I vía HOM, J max_real, K reprueban
  COL_PRIMERA_MATRIZ: 12,  // L
};

/**
 * Corre la predicción sin abrir la ventana de parámetros (desde el editor, por
 * ejemplo). Desde el menú conviene usar abrirPrediccion() de ParametrosPrediccion.gs.
 */
function recalcularPrediccion() {
  avisar_(ejecutarPrediccion_());
}

/** Corre la predicción con los parámetros guardados y devuelve el resumen. */
function ejecutarPrediccion_() {
  const lock = LockService.getDocumentLock();
  if (!lock.tryLock(1000)) {
    return 'Ya hay una predicción corriendo. Espera a que termine.';
  }
  try {
    cargarParametrosGuardados_();
    const C = PRED_CONFIG;
    const t0 = Date.now();
    const ss = SpreadsheetApp.getActiveSpreadsheet();

    ss.toast('Leyendo mallas y alumnos…', 'Predicción', -1);
    const { mallas, homolMap, todasClaves, cursos, etiquetas, altsFuera } = leerMallas_(hoja_(ss, C.HOJA_MALLAS));
    const { alumnos, porCarrera, sinCarrera } = leerAlumnos_(hoja_(ss, C.HOJA_ALUMNOS), mallas);
    // Ramos de servicio que chocan con cualquier paralelo: no se pueden tomar juntos
    prepararIncompatibles_(ss);
    const maxReal = contarMaxReal_(mallas, homolMap, alumnos);
    // Los ingresos de primer año también quedan habilitados para su 1.er semestre
    for (const carrera of Object.keys(C.INGRESOS)) {
      const n = Math.max(0, Math.round(Number(C.INGRESOS[carrera]) || 0));
      if (!n || !mallas[carrera]) continue;
      for (const [clave, ramo] of mallas[carrera]) {
        if (ramo.semestre !== 1 || clave.startsWith('OPT_') || ramo.alternativas.length) continue;
        maxReal.set(clave, (maxReal.get(clave) || 0) + n);
      }
    }

    ss.toast(`Simulando ${C.N_SIMULACIONES} réplicas…`, 'Predicción', -1);
    const rng = mulberry32_(C.SEMILLA);
    const filas = [];
    const carrerasFila = [];   // malla del alumno de cada fila, para la matriz
    const ausentes = new Map();
    for (let s = 0; s < C.N_SIMULACIONES; s++) {
      const ruido = new Map();
      for (const clave of todasClaves) ruido.set(clave, (rng() * 2 - 1) * C.RUIDO_PROB);
      for (const al of alumnos) {
        filas.push(al.carrera ? simularAlumno_(al, mallas[al.carrera], cursos, homolMap, ruido, rng, ausentes) : []);
        carrerasFila.push(al.carrera);
      }
      for (const carrera of Object.keys(C.INGRESOS)) {
        const n = Math.max(0, Math.round(Number(C.INGRESOS[carrera]) || 0));
        if (!n || !mallas[carrera]) continue;
        for (let i = 0; i < n; i++) {
          filas.push(simularIngreso_(mallas[carrera], cursos, rng));
          carrerasFila.push(carrera);
        }
      }
    }

    ss.toast('Escribiendo PREDICCION…', 'Predicción', -1);
    const salida = hoja_(ss, C.HOJA_SALIDA);
    escribirAsignaciones_(salida, filas);
    const { nFilas, nCols } = escribirResumen_(salida, filas, carrerasFila, etiquetas, maxReal);
    SpreadsheetApp.flush();

    if (ausentes.size) {
      const top = [...ausentes].sort((a, b) => b[1] - a[1]).slice(0, 20)
        .map(([k, v]) => `${k} (${Math.round(v / C.N_SIMULACIONES)})`);
      Logger.log('Claves pendientes que no están en la malla del alumno: ' + top.join(', '));
    }

    const segundos = Math.round((Date.now() - t0) / 1000);
    const ingresosOk = Object.keys(C.INGRESOS).filter(k => mallas[k] && Number(C.INGRESOS[k]) > 0);
    const totalIngresos = ingresosOk.reduce((s, k) => s + Math.round(Number(C.INGRESOS[k])), 0);
    const ingresosTxt = ingresosOk.map(k => `${k}: ${Math.round(Number(C.INGRESOS[k]))}`).join(', ');
    const carreras = Object.keys(porCarrera).map(k => `${k}: ${porCarrera[k]}`).join(', ');
    const sin = Object.keys(sinCarrera);
    ss.toast('Listo', 'Predicción', 3);
    return (
      `Predicción lista en ${segundos} s (semilla ${C.SEMILLA}).\n\n` +
      `${alumnos.length} alumnos` +
      (totalIngresos ? ` + ${totalIngresos} de primer año (${ingresosTxt})` : '') +
      ` × ${C.N_SIMULACIONES} réplicas = ${filas.length} filas.\n` +
      `Por carrera: ${carreras}.\n` +
      (sin.length
        ? `Sin carrera reconocida (quedan sin ramos): ${sin.map(k => `${k} (${sinCarrera[k]})`).join(', ')}.\n`
        : '') +
      `Matriz de co-ocurrencia: ${nFilas} × ${nCols}.\n\n` +
      (altsFuera.length
        ? `Reemplazos HOM que no están en MALLAS (no se ofrecen): ${altsFuera.join(', ')}.\n\n`
        : '') +
      textoIncompatibles_() +
      'Recuerda regenerar la Fotografía y volver a correr evaluar_fo: ' +
      'ambos usan la predicción anterior hasta que lo hagas.'
    );
  } finally {
    lock.releaseLock();
  }
}

// ---------------------------------------------------------------------------
// Lectura
// ---------------------------------------------------------------------------

function leerMallas_(hoja) {
  const C = PRED_CONFIG;
  const datos = hoja.getDataRange().getValues();
  const col = indiceColumnas_(datos[0],
    ['Clave', 'Cr.', 'Pre-requisitos', 'Semestre', 'Homologaciones', 'SeDicta?',
     'Se Dicta Homologable?', 'Carrera', 'prob_aprob'],
    hoja.getName());

  const mallas = {};            // carrera -> Map(clave -> ramo)
  const homolMap = new Map();   // código cursado -> [claves oficiales]
  const todasClaves = new Set();
  const cursos = new Map();     // clave -> {creditos, prob}, sin importar la carrera
  const etiquetas = [];         // filas SI de MALLAS, en su orden: etiquetas de la matriz
  const vistasSI = new Set();

  for (let i = 1; i < datos.length; i++) {
    const f = datos[i];
    const clave = texto_(f[col['Clave']]);
    const carrera = texto_(f[col['Carrera']]).toUpperCase();
    if (!clave || !carrera) continue;

    const malla = mallas[carrera] || (mallas[carrera] = new Map());
    const prereqs = lista_(f[col['Pre-requisitos']]);
    if (malla.has(clave)) {
      const r = malla.get(clave);
      for (const p of prereqs) if (!r.prereqs.includes(p)) r.prereqs.push(p);
    } else {
      const estado = texto_(f[col['SeDicta?']]).toUpperCase();
      const alternativas = estado === 'HOM' ? lista_(f[col['Se Dicta Homologable?']]) : [];
      malla.set(clave, {
        creditos: numero_(f[col['Cr.']], 0),
        semestre: numero_(f[col['Semestre']], C.SEMESTRE_TOPE),
        prereqs,
        estado,
        seDicta: false,   // se resuelve al terminar de leer
        alternativas,     // vacío = se toma con su propia clave
        prob: numero_(f[col['prob_aprob']], 1),
        veces: 0,
      });
    }
    todasClaves.add(clave);
    if (texto_(f[col['SeDicta?']]).toUpperCase() === 'SI' && !vistasSI.has(carrera + '|' + clave)) {
      vistasSI.add(carrera + '|' + clave);
      etiquetas.push({ clave, carrera, sem: numero_(f[col['Semestre']], C.SEMESTRE_TOPE) });
    }
    if (!cursos.has(clave)) {
      cursos.set(clave, { creditos: numero_(f[col['Cr.']], 0), prob: numero_(f[col['prob_aprob']], 1) });
    }

    for (const h of lista_(f[col['Homologaciones']])) {
      if (!homolMap.has(h)) homolMap.set(h, []);
      if (!homolMap.get(h).includes(clave)) homolMap.get(h).push(clave);
    }
  }

  // Cursos que se dictan (SI en cualquier malla). Una HOM solo se ofrece a través
  // de alternativas que se dicten este semestre.
  const dictados = new Set();
  for (const carrera of Object.keys(mallas)) {
    for (const [clave, r] of mallas[carrera]) if (r.estado === 'SI') dictados.add(clave);
  }

  // Reemplazos HOM que no existen en MALLAS: se descartan, pero se avisa
  const altsFuera = new Set();
  for (const carrera of Object.keys(mallas)) {
    for (const [clave, r] of mallas[carrera]) {
      if (r.estado !== 'HOM') continue;
      for (const a of r.alternativas) if (!todasClaves.has(a)) altsFuera.add(`${a} (de ${clave})`);
    }
  }

  for (const carrera of Object.keys(mallas)) {
    const malla = mallas[carrera];
    for (const r of malla.values()) {
      r.alternativas = r.alternativas.filter(a => dictados.has(a));
      r.seDicta = r.estado === 'SI' || r.alternativas.length > 0;
    }

    // Cuello de botella: cuántas asignaturas distintas de esta malla dependen de cada una
    const dependientes = new Map();
    for (const [clave, r] of malla) {
      for (const p of r.prereqs) {
        if (!dependientes.has(p)) dependientes.set(p, new Set());
        dependientes.get(p).add(clave);
      }
    }
    for (const [clave, r] of malla) r.veces = dependientes.has(clave) ? dependientes.get(clave).size : 0;

    // Optativos virtuales (después del conteo, para que su prerrequisito no sume peso)
    const req = C.PRERREQ_OPTATIVO[carrera] || [];
    for (let i = 0; i < C.N_OPTATIVOS; i++) {
      const k = 'OPT_4CR_' + i;
      malla.set(k, {
        creditos: C.CREDITOS_OPTATIVO, semestre: C.SEMESTRE_TOPE, prereqs: req.slice(),
        estado: 'SI', seDicta: true, alternativas: [], prob: 1, veces: 0,
      });
      todasClaves.add(k);
    }
  }
  if (!etiquetas.length) throw new Error('MALLAS no tiene asignaturas marcadas SI.');
  return { mallas, homolMap, todasClaves, cursos, etiquetas, altsFuera: [...altsFuera] };
}

function leerAlumnos_(hoja, mallas) {
  const datos = hoja.getDataRange().getValues();
  const col = indiceColumnas_(datos[0],
    ['carrera', 'codigo', 'claves_cursando', 'claves_no_aprobadas', 'opt_faltantes'],
    hoja.getName());

  const alumnos = [];
  const porCarrera = {};
  const sinCarrera = {};
  for (let i = 1; i < datos.length; i++) {
    const f = datos[i];
    const nombre = texto_(f[col['carrera']]);
    const noAprob = lista_(f[col['claves_no_aprobadas']]);
    const cursandoRaw = lista_(f[col['claves_cursando']]);
    if (!nombre && !noAprob.length && !cursandoRaw.length) continue;   // fila vacía

    let carrera = carreraDe_(nombre, texto_(f[col['codigo']]));
    if (carrera && !mallas[carrera]) carrera = null;
    if (carrera) porCarrera[carrera] = (porCarrera[carrera] || 0) + 1;
    else sinCarrera[nombre || '(vacía)'] = (sinCarrera[nombre || '(vacía)'] || 0) + 1;

    alumnos.push({
      carrera,
      // "ICI5444-1" -> "ICI5444"; "FIN100-14-2" -> "FIN100-14"
      cursando: cursandoRaw.map(c => {
        const partes = c.split('-');
        return partes.length > 1 ? partes.slice(0, -1).join('-') : c;
      }),
      noAprobadas: noAprob,
      optativos: numero_(f[col['opt_faltantes']], 0),
    });
  }
  return { alumnos, porCarrera, sinCarrera };
}

function carreraDe_(nombre, plan) {
  const n = nombre.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase();
  for (const regla of PRED_CONFIG.CARRERAS) {
    if (regla.plan && regla.plan !== plan) continue;
    if (regla.patron.test(n)) return regla.codigo;
  }
  return null;
}

// ---------------------------------------------------------------------------
// Simulación de un alumno en una réplica
// ---------------------------------------------------------------------------

function simularAlumno_(al, malla, cursos, homolMap, ruido, rng, ausentes) {
  const C = PRED_CONFIG;
  const pendientes = new Set(al.noAprobadas);

  // 1. Normalizar lo que cursa ahora: clave de su malla -> curso que realmente toma
  const cursando = new Map();
  for (const cod of al.cursando) {
    if (pendientes.has(cod)) {
      if (!cursando.has(cod)) cursando.set(cod, cod);
    } else if (homolMap.has(cod)) {
      for (const oficial of homolMap.get(cod)) {
        if (pendientes.has(oficial) && !cursando.has(oficial)) { cursando.set(oficial, cod); break; }
      }
    }
  }

  // 2. Aprueba o reprueba lo que cursa; aprobar descuenta la clave de su malla
  const reprobados = [];   // claves de su malla que cursa ahora y reprueba
  for (const [clave, real] of cursando) {
    const ramo = malla.get(clave);
    if (!ramo) continue;
    let prob = ramo.prob;
    let r = ruido.get(clave) || 0;
    if (C.PROB_DEL_CURSO_REAL && real !== clave && cursos.has(real)) {
      prob = cursos.get(real).prob;
      r = ruido.get(real) || 0;
    }
    const p = Math.min(1, Math.max(0, prob + r));
    if (rng() <= p) pendientes.delete(clave);
    else reprobados.push(clave);
  }

  // Nivel del alumno según su avance en créditos: el último semestre de la malla que
  // alcanza a cubrir con lo aprobado más lo que cursa ahora (se calcula una vez).
  if (al.nivel === undefined) {
    const porSem = new Map();
    let avance = 0;
    for (const [clave, ramo] of malla) {
      if (clave.startsWith('OPT_')) continue;
      porSem.set(ramo.semestre, (porSem.get(ramo.semestre) || 0) + ramo.creditos);
      if (!al.noAprobadas.includes(clave) || cursando.has(clave)) avance += ramo.creditos;
    }
    let acum = 0, nivel = 0;
    for (const sem of [...porSem.keys()].sort((a, b) => a - b)) {
      acum += porSem.get(sem);
      if (acum <= avance + 0.5) nivel = sem; else break;
    }
    al.nivel = nivel;
  }

  // 3. Optativos que le faltan, descontando los que ya cursa
  const enCurso = al.cursando.filter(c => c.startsWith(C.PREFIJO_OPTATIVO_EN_CURSO)).length;
  const faltan = Math.min(C.N_OPTATIVOS, Math.max(0, al.optativos - enCurso));
  for (let i = 0; i < faltan; i++) pendientes.add('OPT_4CR_' + i);

  // 4. Ramos disponibles: se dictan y tienen los prerrequisitos aprobados
  const disponibles = [];
  for (const clave of pendientes) {
    const ramo = malla.get(clave);
    if (!ramo) { ausentes.set(clave, (ausentes.get(clave) || 0) + 1); continue; }
    if (!ramo.seDicta) continue;
    if (ramo.prereqs.some(r => pendientes.has(r))) continue;
    if (ramo.alternativas.length && C.RESTRINGIR_HOM_ADELANTO &&
        (ramo.semestre % 2 === 1) !== C.PERIODO_IMPAR && ramo.semestre > al.nivel) continue;
    // HOM: se toma el curso que la reemplaza, al azar si hay varios
    let sigla = clave;
    let creditos = ramo.creditos;
    if (ramo.alternativas.length) {
      sigla = ramo.alternativas[Math.floor(rng() * ramo.alternativas.length)];
      if (cursos.has(sigla)) creditos = cursos.get(sigla).creditos;
    }
    const base = (C.SEMESTRE_TOPE - ramo.semestre) + C.PESO_PRERREQ * ramo.veces;
    disponibles.push({
      sigla,
      hom: ramo.alternativas.length > 0,
      creditos,
      prioridad: base * (1 + (rng() * 2 - 1) * C.RUIDO_PRIORIDAD),
    });
  }
  disponibles.sort((a, b) => b.prioridad - a.prioridad);

  // 5. Toma en orden de prioridad; si un ramo no cabe, sigue con los más chicos.
  // Si choca siempre con uno que ya tomó (ramos de servicio con el mismo horario),
  // lo posterga: se queda con el de mayor prioridad, normalmente el de menor semestre.
  const tomados = [];
  tomados.viaHom = new Set();   // siglas que toma como reemplazo de un ramo HOM
  tomados.reprobados = reprobados;
  let creditos = 0;
  for (const r of disponibles) {
    if (tomados.includes(r.sigla)) continue;   // dos HOM que caen en el mismo curso
    if (chocaConTomados_(r.sigla, tomados)) continue;
    if (creditos + r.creditos > C.MAX_CREDITOS) continue;
    tomados.push(r.sigla);
    if (r.hom) tomados.viaHom.add(r.sigla);
    creditos += r.creditos;
  }
  return tomados;
}

/** Alumno nuevo: toma los ramos de 1.er semestre de su malla que se ofrecen. */
function simularIngreso_(malla, cursos, rng) {
  const C = PRED_CONFIG;
  const tomados = [];
  tomados.viaHom = new Set();
  let creditos = 0;
  for (const [clave, ramo] of malla) {
    if (ramo.semestre !== 1 || !ramo.seDicta || clave.startsWith('OPT_')) continue;
    let sigla = clave, cr = ramo.creditos;
    if (ramo.alternativas.length) {
      sigla = ramo.alternativas[Math.floor(rng() * ramo.alternativas.length)];
      if (cursos.has(sigla)) cr = cursos.get(sigla).creditos;
    }
    if (chocaConTomados_(sigla, tomados)) continue;
    if (tomados.includes(sigla) || creditos + cr > C.MAX_CREDITOS) continue;
    tomados.push(sigla);
    if (ramo.alternativas.length) tomados.viaHom.add(sigla);
    creditos += cr;
  }
  return tomados;
}

// ---------------------------------------------------------------------------
// max_real: techo de la demanda sin HOM (columna J de PREDICCION)
// ---------------------------------------------------------------------------

/** Claves de la malla del alumno que está cursando ahora (resolviendo homologaciones). */
function cursandoEnMalla_(al, homolMap) {
  const pendientes = new Set(al.noAprobadas);
  const res = new Set();
  for (const cod of al.cursando) {
    if (pendientes.has(cod)) { res.add(cod); continue; }
    for (const oficial of homolMap.get(cod) || []) {
      if (pendientes.has(oficial) && !res.has(oficial)) { res.add(oficial); break; }
    }
  }
  return res;
}

/**
 * Map sigla -> máximo de alumnos, de cualquier malla, que podrían tomarla el próximo
 * semestre con su propia clave: la tienen pendiente (aunque la estén cursando, por si
 * la reprueban) y tienen cada prerrequisito aprobado o en curso. No cuenta a quienes
 * llegarían vía HOM. Es el techo de "Total sin HOM" (H).
 */
function contarMaxReal_(mallas, homolMap, alumnos) {
  const conteo = new Map();
  for (const al of alumnos) {
    if (!al.carrera || !mallas[al.carrera]) continue;
    const malla = mallas[al.carrera];
    const pendientes = new Set(al.noAprobadas);
    const cursando = cursandoEnMalla_(al, homolMap);
    for (const clave of pendientes) {
      const ramo = malla.get(clave);
      if (!ramo || !ramo.prereqs.every(p => !pendientes.has(p) || cursando.has(p))) continue;
      conteo.set(clave, (conteo.get(clave) || 0) + 1);
    }
  }
  return conteo;
}

// ---------------------------------------------------------------------------
// Parámetros guardados (los escribe la ventana de ParametrosPrediccion.gs)
// ---------------------------------------------------------------------------

const PRED_PROP_PARAMETROS = 'PRED_PARAMETROS';
const PRED_EDITABLES = ['N_SIMULACIONES', 'SEMILLA', 'MAX_CREDITOS', 'RUIDO_PROB', 'RUIDO_PRIORIDAD',
  'PESO_PRERREQ', 'PROB_DEL_CURSO_REAL', 'N_OPTATIVOS', 'INGRESOS', 'PERIODO_IMPAR',
  'RESTRINGIR_HOM_ADELANTO'];

function cargarParametrosGuardados_() {
  let guardados = {};
  try {
    guardados = JSON.parse(PropertiesService.getDocumentProperties().getProperty(PRED_PROP_PARAMETROS) || '{}');
  } catch (e) { guardados = {}; }
  for (const k of PRED_EDITABLES) {
    if (guardados[k] === undefined) continue;
    PRED_CONFIG[k] = k === 'INGRESOS' ? Object.assign({}, PRED_CONFIG.INGRESOS, guardados[k]) : guardados[k];
  }
}

// ---------------------------------------------------------------------------
// Escritura
// ---------------------------------------------------------------------------

function escribirAsignaciones_(hoja, filas) {
  const f0 = PRED_CONFIG.FILA_PRIMER_ALUMNO;
  const necesarias = f0 + filas.length - 1;
  if (hoja.getMaxRows() < necesarias) {
    hoja.insertRowsAfter(hoja.getMaxRows(), necesarias - hoja.getMaxRows());
  }
  const ultima = hoja.getLastRow();
  if (ultima >= f0) hoja.getRange(f0, 1, ultima - f0 + 1, 2).clearContent();
  hoja.getRange(f0, 1, filas.length, 2).setValues(filas.map((r, i) => [i + 1, r.join(', ')]));
}

function escribirResumen_(hoja, filas, carrerasFila, etiquetas, maxReal) {
  const C = PRED_CONFIG;
  const f0 = C.FILA_PRIMERA_MATRIZ;
  const n = etiquetas.length;
  const etiqFila = etiquetas.map(e => e.clave);
  const etiqCol = etiqFila;

  // Limpiar etiquetas, totales y matriz anteriores (A:B no se toca)
  const ultimaFila = hoja.getLastRow();
  const ultimaCol = hoja.getLastColumn();
  // Alto de la matriz anterior (último valor en E), para limpiar también sus bordes
  let altoAnterior = 0;
  if (ultimaFila >= f0) {
    const e = hoja.getRange(f0, C.COL_ETIQUETAS_FILA, ultimaFila - f0 + 1, 1).getValues();
    for (let i = e.length - 1; i >= 0; i--) if (texto_(e[i][0]) !== '') { altoAnterior = i + 1; break; }
  }
  const altoBordes = Math.max(altoAnterior, n) + f0 - 1;
  const anchoBordes = Math.max(ultimaCol, C.COL_PRIMERA_MATRIZ + n - 1) - C.COL_ETIQUETAS_FILA + 1;
  if (ultimaFila >= f0 && ultimaCol >= C.COL_ETIQUETAS_FILA) {
    hoja.getRange(f0, C.COL_ETIQUETAS_FILA, ultimaFila - f0 + 1, ultimaCol - C.COL_ETIQUETAS_FILA + 1).clearContent();
  }
  if (ultimaCol >= C.COL_PRIMERA_MATRIZ) {
    hoja.getRange(C.FILA_ETIQUETAS_COLUMNA, C.COL_PRIMERA_MATRIZ, 2, ultimaCol - C.COL_PRIMERA_MATRIZ + 1).clearContent();
  }
  const colsNecesarias = C.COL_PRIMERA_MATRIZ + n - 1;
  if (hoja.getMaxColumns() < colsNecesarias) {
    hoja.insertColumnsAfter(hoja.getMaxColumns(), colsNecesarias - hoja.getMaxColumns());
  }
  if (hoja.getMaxRows() < f0 + n - 1) {
    hoja.insertRowsAfter(hoja.getMaxRows(), f0 + n - 1 - hoja.getMaxRows());
  }

  // Mostrar filas y columnas de la matriz que hubieran quedado ocultas de versiones anteriores
  hoja.showColumns(C.COL_ETIQUETAS_FILA, colsNecesarias - C.COL_ETIQUETAS_FILA + 1);
  hoja.showRows(f0, n);

  // Etiquetas: filas (E = clave, F = semestre) y columnas (fila 1 = clave, fila 2 = semestre)
  hoja.getRange(f0, C.COL_ETIQUETAS_FILA, n, 2).setValues(etiquetas.map(e => [e.clave, e.sem]));
  hoja.getRange(C.FILA_ETIQUETAS_COLUMNA, C.COL_PRIMERA_MATRIZ, 2, n)
    .setValues([etiquetas.map(e => e.clave), etiquetas.map(e => e.sem)]);

  // Conteos. Cada fila de la matriz es (malla, asignatura) y cuenta solo a los
  // alumnos de esa malla; las columnas cuentan a cualquiera. G es la demanda de la
  // malla y H la demanda total de la sigla, ambas por réplica.
  const interesa = new Set(etiqCol);
  const filasDe = new Set(etiquetas.map(e => e.carrera + '|' + e.clave));
  const totalSigla = new Map();   // la toman con su propia clave
  const totalHom = new Map();     // la toman como reemplazo de un ramo HOM
  const reprueban = new Map();    // la cursan ahora y la reprueban (clave de su malla)
  for (const f of filas) for (const k of f.reprobados || []) reprueban.set(k, (reprueban.get(k) || 0) + 1);
  const totalMalla = new Map();
  const juntos = new Map();
  for (let s = 0; s < filas.length; s++) {
    const car = carrerasFila[s];
    const r = filas[s].filter(x => interesa.has(x));
    for (let i = 0; i < r.length; i++) {
      const via = filas[s].viaHom && filas[s].viaHom.has(r[i]) ? totalHom : totalSigla;
      via.set(r[i], (via.get(r[i]) || 0) + 1);
      const fk = car + '|' + r[i];
      if (!filasDe.has(fk)) continue;
      totalMalla.set(fk, (totalMalla.get(fk) || 0) + 1);
      for (let j = 0; j < r.length; j++) {
        if (i === j) continue;
        const k = fk + '|' + r[j];
        juntos.set(k, (juntos.get(k) || 0) + 1);
      }
    }
  }

  const N = C.N_SIMULACIONES;
  const totales = [];
  const matriz = [];
  for (const e of etiquetas) {
    const fk = e.carrera + '|' + e.clave;
    const t = totalMalla.get(fk) || 0;
    totales.push([t / N, (totalSigla.get(e.clave) || 0) / N, (totalHom.get(e.clave) || 0) / N,
                  (maxReal && maxReal.get(e.clave)) || 0, (reprueban.get(e.clave) || 0) / N]);
    matriz.push(etiqCol.map(b => (t === 0 ? 0 : b === e.clave ? 1 : (juntos.get(fk + '|' + b) || 0) / t)));
  }
  hoja.getRange(C.FILA_ETIQUETAS_COLUMNA, C.COL_TOTAL, 2, 5)
    .setValues([['Malla', 'Total sin HOM', 'HOM', 'max_real', 'Reprueban'],
                ['prom.', 'prom.', 'prom.', 'alumnos', 'prom.']]);
  hoja.getRange(f0, C.COL_TOTAL, etiqFila.length, 5).setValues(totales);
  hoja.getRange(f0, C.COL_PRIMERA_MATRIZ, etiqFila.length, etiqCol.length).setValues(matriz);

  dibujarBordesSemestre_(hoja, etiquetas, altoBordes, anchoBordes);
  dejarVisibleSoloMatriz_(hoja, n);
  return { nFilas: etiqFila.length, nCols: etiqCol.length };
}

/**
 * Oculta todo lo que no es la tabla: columnas A:D (los alumnos simulados siguen
 * ahí, solo ocultos), columnas a la derecha de la matriz y filas bajo ella.
 * Deja fijas las filas de encabezado y las columnas de etiquetas y totales.
 */
function dejarVisibleSoloMatriz_(hoja, n) {
  const C = PRED_CONFIG;
  const ultimaCol = C.COL_PRIMERA_MATRIZ + n - 1;
  const ultimaFila = C.FILA_PRIMERA_MATRIZ + n - 1;

  hoja.hideColumns(1, C.COL_ETIQUETAS_FILA - 1);
  if (hoja.getMaxColumns() > ultimaCol) hoja.hideColumns(ultimaCol + 1, hoja.getMaxColumns() - ultimaCol);
  if (hoja.getMaxRows() > ultimaFila) hoja.hideRows(ultimaFila + 1, hoja.getMaxRows() - ultimaFila);

  hoja.setFrozenRows(C.FILA_PRIMERA_MATRIZ - 1);
  hoja.setFrozenColumns(C.COL_PRIMERA_MATRIZ - 1);
}

/** Vuelve a mostrar toda la hoja PREDICCION (por ejemplo, para revisar A:B). */
function mostrarTodoPrediccion() {
  const hoja = hoja_(SpreadsheetApp.getActiveSpreadsheet(), PRED_CONFIG.HOJA_SALIDA);
  hoja.showColumns(1, hoja.getMaxColumns());
  hoja.showRows(1, hoja.getMaxRows());
}

/**
 * Líneas gruesas en cada cambio de semestre o de malla, en filas y columnas de la
 * matriz, y un marco alrededor.
 */
function dibujarBordesSemestre_(hoja, etiquetas, altoBordes, anchoBordes) {
  const C = PRED_CONFIG;
  const f0 = C.FILA_PRIMERA_MATRIZ;
  const n = etiquetas.length;
  const E = C.COL_ETIQUETAS_FILA;
  const I = C.COL_PRIMERA_MATRIZ;
  const GRUESA = SpreadsheetApp.BorderStyle.SOLID_THICK;
  const FINA = SpreadsheetApp.BorderStyle.SOLID;
  const color = '#000000';

  // Quitar los bordes anteriores de toda la zona (etiquetas, totales y matriz)
  hoja.getRange(1, E, altoBordes, anchoBordes).setBorder(false, false, false, false, false, false);

  // Cuadrícula fina dentro de la matriz
  hoja.getRange(f0, I, n, n).setBorder(null, null, null, null, true, true, '#d0d0d0', FINA);

  // Marco: bajo las etiquetas de columna y a la derecha de los totales
  const alto = f0 + n - 1;
  const ancho = I + n - E;
  hoja.getRange(1, E, alto, ancho).setBorder(true, true, true, true, null, null, color, GRUESA);
  hoja.getRange(f0, E, n, ancho).setBorder(true, null, null, null, null, null, color, GRUESA);
  hoja.getRange(1, I, alto, n).setBorder(null, true, null, null, null, null, color, GRUESA);

  // Una línea gruesa en cada cambio de semestre (o de carrera)
  for (let i = 1; i < n; i++) {
    if (etiquetas[i].sem === etiquetas[i - 1].sem && etiquetas[i].carrera === etiquetas[i - 1].carrera) continue;
    hoja.getRange(f0 + i, E, 1, ancho).setBorder(true, null, null, null, null, null, color, GRUESA);
    hoja.getRange(1, I + i, alto, 1).setBorder(null, true, null, null, null, null, color, GRUESA);
  }
}

// ---------------------------------------------------------------------------
// Ramos que no se pueden tomar juntos
// ---------------------------------------------------------------------------
//
// Al empezar cada predicción se lee HorariosYSalas y se buscan los pares de ramos
// que chocan con CUALQUIER combinación de sus paralelos (ningún alumno puede
// tomarlos juntos). Por defecto solo se consideran ramos de servicio (todos sus
// paralelos terminan en -XX: su horario lo fija otra unidad y no se puede mover).
// En el paso 5 de simularAlumno_, si el siguiente ramo choca siempre con uno ya
// tomado, se salta y sus créditos quedan para el que sigue. La lista se calcula del
// horario en cada corrida: si cambian los bloques de un ramo de servicio, cambian
// los pares.

const PRED_INCOMPAT = {
  ACTIVO: true,
  HOJA_HORARIOS: 'HorariosYSalas',
  // true: solo pares de ramos de servicio (-XX). false: cualquier par de ramos que
  // choque con todos sus paralelos (incluidos los propios).
  SOLO_SERVICIO: true,
  // Pares que se agregan a mano, por ejemplo [['FIS2120', 'FIS3149']].
  EXTRA: [],
};

let PRED_INCOMPATIBLES = new Map();      // sigla -> Set(siglas con las que choca siempre)
let PRED_INCOMPAT_PARES = [];            // [{ a, b, bloques }] para el resumen
let PRED_INCOMPAT_SALTADOS = new Map();  // "postergada|por cuál" -> veces (en todas las réplicas)

/** Lee el horario y deja lista la tabla de incompatibles para esta corrida. */
function prepararIncompatibles_(ss) {
  PRED_INCOMPATIBLES = new Map();
  PRED_INCOMPAT_PARES = [];
  PRED_INCOMPAT_SALTADOS = new Map();
  if (!PRED_INCOMPAT.ACTIVO) return;

  const hoja = ss.getSheetByName(PRED_INCOMPAT.HOJA_HORARIOS);
  if (!hoja) throw new Error(`No encuentro la hoja "${PRED_INCOMPAT.HOJA_HORARIOS}" para revisar los ramos que chocan.`);
  const pares = paresIncompatibles_(hoja.getDataRange().getValues(), PRED_INCOMPAT.SOLO_SERVICIO);
  for (const [a, b] of PRED_INCOMPAT.EXTRA) {
    if (!pares.some(p => (p.a === a && p.b === b) || (p.a === b && p.b === a))) pares.push({ a, b, bloques: ['(a mano)'] });
  }
  for (const p of pares) {
    if (!PRED_INCOMPATIBLES.has(p.a)) PRED_INCOMPATIBLES.set(p.a, new Set());
    if (!PRED_INCOMPATIBLES.has(p.b)) PRED_INCOMPATIBLES.set(p.b, new Set());
    PRED_INCOMPATIBLES.get(p.a).add(p.b);
    PRED_INCOMPATIBLES.get(p.b).add(p.a);
  }
  PRED_INCOMPAT_PARES = pares;
}

/**
 * Pura: de la grilla de HorariosYSalas, los pares de asignaturas que chocan con
 * cualquier combinación de paralelos. Las salas son las columnas cuyo título en la
 * fila 2 es "Curso"; cada fila con clave de bloque ("Lu 1 - 2") es un bloque.
 * "FIS2120-XX" es la asignatura FIS2120; "FIN100-14-2" es FIN100-14.
 */
function paresIncompatibles_(datos, soloServicio) {
  const enc = (datos[1] || []).map(t => String(t || '').trim().toUpperCase());
  const salas = [];
  enc.forEach((t, c) => { if (t === 'CURSO') salas.push(c); });

  const bloques = new Map();     // paralelo -> Set(bloques)
  const paralelos = new Map();   // asignatura -> Set(paralelos)
  for (let r = 2; r < datos.length; r++) {
    const clave = String(datos[r][0] || '').trim();
    if (!/^(Lu|Ma|Mi|Ju|Vi) /.test(clave)) continue;
    for (const c of salas) {
      const cod = String(datos[r][c] || '').trim().toUpperCase().replace(/\s+/g, '');
      const guion = cod.lastIndexOf('-');
      if (guion <= 0) continue;                 // reservas y textos sueltos
      const asig = cod.slice(0, guion);
      if (!bloques.has(cod)) bloques.set(cod, new Set());
      bloques.get(cod).add(clave);
      if (!paralelos.has(asig)) paralelos.set(asig, new Set());
      paralelos.get(asig).add(cod);
    }
  }

  const candidatas = [...paralelos.keys()].filter(a =>
    !soloServicio || [...paralelos.get(a)].every(p => /-XX$/.test(p))).sort();
  const pares = [];
  for (let i = 0; i < candidatas.length; i++) {
    for (let j = i + 1; j < candidatas.length; j++) {
      const a = candidatas[i], b = candidatas[j];
      let siempre = true;
      const donde = new Set();
      for (const p of paralelos.get(a)) {
        for (const q of paralelos.get(b)) {
          const comunes = [...bloques.get(p)].filter(x => bloques.get(q).has(x));
          if (!comunes.length) siempre = false;
          comunes.forEach(x => donde.add(x));
        }
      }
      if (siempre) pares.push({ a, b, bloques: [...donde] });
    }
  }
  return pares;
}

/** ¿La sigla choca siempre con alguna que el alumno ya tomó? Cuenta las veces que se posterga. */
function chocaConTomados_(sigla, tomados) {
  const con = PRED_INCOMPATIBLES.get(sigla);
  if (!con) return false;
  for (const t of tomados) {
    if (con.has(t)) {
      const k = sigla + '|' + t;   // se posterga "sigla" porque ya tomó "t"
      PRED_INCOMPAT_SALTADOS.set(k, (PRED_INCOMPAT_SALTADOS.get(k) || 0) + 1);
      return true;
    }
  }
  return false;
}

/** Líneas para el resumen de la predicción. */
function textoIncompatibles_() {
  if (!PRED_INCOMPAT.ACTIVO) return '';
  const alcance = PRED_INCOMPAT.SOLO_SERVICIO
    ? 'Solo entre ramos de servicio: si uno de servicio choca con un ramo propio, el alumno toma los dos (con choque), ' +
      'para que se vea en el panel y se pueda mover el propio.\n'
    : '';
  if (!PRED_INCOMPAT_PARES.length) return 'Ramos de servicio que no se pueden tomar juntos: ninguno con el horario actual.\n\n';
  const N = PRED_CONFIG.N_SIMULACIONES || 1;
  const fmt = x => String(Math.round(x * 10) / 10).replace('.', ',');
  const pares = PRED_INCOMPAT_PARES.map(p => `${p.a} con ${p.b} (${p.bloques.join(', ')})`).join('; ');
  // Por ramo que se deja para más adelante, y por cuál: alumnos por semestre simulado.
  const porRamo = new Map();
  for (const [k, v] of PRED_INCOMPAT_SALTADOS) {
    const [post, por] = k.split('|');
    if (!porRamo.has(post)) porRamo.set(post, { total: 0, por: [] });
    porRamo.get(post).total += v;
    porRamo.get(post).por.push(`${fmt(v / N)} porque ya toman ${por}`);
  }
  const lineas = [...porRamo].sort((x, y) => y[1].total - x[1].total)
    .map(([k, d]) => `  · ${k}: ${fmt(d.total / N)} alumnos lo dejan para más adelante (${d.por.join('; ')})`);
  return `Ramos de servicio que no se pueden tomar juntos (chocan con cualquier paralelo): ${pares}.\n` + alcance +
    (lineas.length
      ? 'En cada semestre simulado, en promedio:\n' + lineas.join('\n') + '\nEsos alumnos toman otro ramo en su lugar.\n\n'
      : 'Ningún alumno los tenía juntos.\n\n');
}

// ---------------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------------

/** Generador pseudoaleatorio con semilla (mulberry32), valores en [0, 1). */
function mulberry32_(semilla) {
  let a = semilla >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hoja_(ss, nombre) {
  const h = ss.getSheetByName(nombre);
  if (!h) throw new Error(`No encuentro la hoja "${nombre}".`);
  return h;
}

function indiceColumnas_(encabezados, nombres, hoja) {
  const idx = {};
  const limpios = encabezados.map(e => texto_(e));
  for (const n of nombres) {
    const i = limpios.indexOf(n);
    if (i === -1) throw new Error(`La hoja "${hoja}" no tiene la columna "${n}" en la fila 1.`);
    idx[n] = i;
  }
  return idx;
}

function texto_(v) {
  return v === null || v === undefined ? '' : String(v).trim();
}

function numero_(v, porDefecto) {
  if (typeof v === 'number') return v;
  const s = texto_(v).replace(',', '.');
  if (s === '') return porDefecto;
  const n = parseFloat(s);
  return isNaN(n) ? porDefecto : n;
}

function lista_(v) {
  return texto_(v).split(',').map(s => s.trim()).filter(Boolean);
}

function avisar_(msg) {
  try { SpreadsheetApp.getUi().alert(msg); } catch (e) { Logger.log(msg); }
}