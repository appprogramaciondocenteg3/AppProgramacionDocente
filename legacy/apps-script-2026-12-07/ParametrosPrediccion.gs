/**
 * Ventana de la predicción: muestra los parámetros guardados, permite cambiarlos
 * y ejecuta la predicción. Los valores se guardan en la planilla (propiedades del
 * documento). Requiere Prediccion.gs.
 *
 * Menú: .addItem('Predicción de inscripciones…', 'abrirPrediccion')
 */

function abrirPrediccion() {
  const html = HtmlService.createHtmlOutput(PARAMETROS_HTML).setWidth(420).setHeight(660);
  SpreadsheetApp.getUi().showModalDialog(html, 'Predicción de inscripciones');
}

/** Valores actuales (guardados o por defecto), para llenar el formulario. */
function obtenerParametrosPrediccion() {
  cargarParametrosGuardados_();
  const p = {};
  for (const k of PRED_EDITABLES) p[k] = PRED_CONFIG[k];
  return p;
}

/** Valores por defecto de PRED_CONFIG (sin lo guardado). No guarda nada. */
function obtenerValoresPorDefectoPrediccion() {
  const p = {};
  for (const k of PRED_EDITABLES) p[k] = PRED_CONFIG[k];
  return p;
}

/** Valida y guarda lo que viene del formulario. Devuelve los valores guardados. */
function guardarParametrosPrediccion(p) {
  const entero = (v, min, max, nombre) => {
    const n = Math.round(Number(v));
    if (!isFinite(n) || n < min || n > max) throw new Error(`${nombre}: debe ser un entero entre ${min} y ${max}.`);
    return n;
  };
  const real = (v, min, max, nombre) => {
    const n = Number(String(v).replace(',', '.'));
    if (!isFinite(n) || n < min || n > max) throw new Error(`${nombre}: debe estar entre ${min} y ${max}.`);
    return n;
  };
  const ingresos = {};
  for (const c of Object.keys(PRED_CONFIG.INGRESOS)) {
    ingresos[c] = entero((p.INGRESOS || {})[c] || 0, 0, 1000, `Ingresos ${c}`);
  }
  const limpio = {
    N_SIMULACIONES: entero(p.N_SIMULACIONES, 1, 200, 'Réplicas'),
    SEMILLA: entero(p.SEMILLA, 0, 2147483647, 'Semilla'),
    MAX_CREDITOS: real(p.MAX_CREDITOS, 1, 60, 'Tope de créditos'),
    RUIDO_PROB: real(p.RUIDO_PROB, 0, 1, 'Ruido de aprobación'),
    RUIDO_PRIORIDAD: real(p.RUIDO_PRIORIDAD, 0, 1, 'Ruido de prioridad'),
    PESO_PRERREQ: real(p.PESO_PRERREQ, 0, 10, 'Peso por dependientes'),
    PROB_DEL_CURSO_REAL: !!p.PROB_DEL_CURSO_REAL,
    PERIODO_IMPAR: String(p.PERIODO_IMPAR) === 'true',
    RESTRINGIR_HOM_ADELANTO: !!p.RESTRINGIR_HOM_ADELANTO,
    N_OPTATIVOS: entero(p.N_OPTATIVOS, 0, 10, 'Optativos'),
    INGRESOS: ingresos,
  };
  PropertiesService.getDocumentProperties().setProperty(PRED_PROP_PARAMETROS, JSON.stringify(limpio));
  return limpio;
}

/** Guarda los parámetros de la ventana, ejecuta la predicción y devuelve el resumen. */
function ejecutarPrediccionDesdeVentana(p) {
  guardarParametrosPrediccion(p);
  return ejecutarPrediccion_();
}

const PARAMETROS_HTML = `<!DOCTYPE html>
<html><head><base target="_top">
<style>
  body { font-family: Arial, sans-serif; font-size: 13px; color: #202124; margin: 12px; }
  h3 { font-size: 13px; margin: 18px 0 6px; color: #5f6368; text-transform: uppercase; letter-spacing: .04em; }
  label { display: block; margin: 8px 0 2px; }
  small { display: block; color: #5f6368; margin-bottom: 2px; }
  input[type=number] { width: 100%; box-sizing: border-box; padding: 5px; font-size: 13px; }
  .fila { display: flex; gap: 8px; }
  .fila > div { flex: 1; }
  .check { display: flex; align-items: center; gap: 6px; margin-top: 10px; }
  .botones { margin-top: 18px; display: flex; gap: 8px; flex-wrap: wrap; }
  button { padding: 7px 12px; font-size: 13px; cursor: pointer; }
  .principal { background: #1a73e8; color: #fff; border: none; border-radius: 4px; }
  #estado { margin-top: 12px; min-height: 18px; }
  #resumen { white-space: pre-wrap; background: #f1f3f4; padding: 10px; border-radius: 4px;
             font-family: inherit; font-size: 12px; display: none; }
  #intro { color: #5f6368; margin: 0 0 4px; }
  .error { color: #c5221f; } .ok { color: #188038; }
</style></head>
<body>
  <p id="intro">Revisa los parámetros guardados, cámbialos si hace falta y ejecuta.</p>
  <div id="formulario">
  <h3>Ingresos de primer año</h3>
  <small>Alumnos nuevos estimados. Toman los ramos de 1.er semestre de su malla.</small>
  <div class="fila">
    <div><label for="ICI">ICI</label><input type="number" id="ICI" min="0" step="1"></div>
    <div><label for="ICD">ICD</label><input type="number" id="ICD" min="0" step="1"></div>
    <div><label for="INF">INF</label><input type="number" id="INF" min="0" step="1"></div>
  </div>

  <h3>Período</h3>
  <label for="PERIODO_IMPAR">Semestre que se predice</label>
  <select id="PERIODO_IMPAR" style="width:100%;padding:5px;font-size:13px">
    <option value="true">Primer semestre (semestres impares de la malla)</option>
    <option value="false">Segundo semestre (semestres pares de la malla)</option>
  </select>
  <div class="check"><input type="checkbox" id="RESTRINGIR_HOM_ADELANTO">
    <label for="RESTRINGIR_HOM_ADELANTO" style="margin:0">Ramos HOM del otro semestre solo para alumnos atrasados</label></div>
  <small>Un ramo que en su malla es del otro semestre y se ofrece vía HOM solo lo toma quien ya llegó a ese semestre.</small>

  <h3>Simulación</h3>
  <div class="fila">
    <div><label for="N_SIMULACIONES">Réplicas</label><input type="number" id="N_SIMULACIONES" min="1" step="1"></div>
    <div><label for="SEMILLA">Semilla</label><input type="number" id="SEMILLA" min="0" step="1"></div>
  </div>
  <label for="MAX_CREDITOS">Tope de créditos por alumno</label>
  <input type="number" id="MAX_CREDITOS" min="1" step="1">
  <label for="N_OPTATIVOS">Optativos máximos por alumno</label>
  <input type="number" id="N_OPTATIVOS" min="0" step="1">

  <h3>Ajuste fino</h3>
  <label for="RUIDO_PROB">Ruido de aprobación (±)</label>
  <small>Variación de prob_aprob por asignatura en cada réplica.</small>
  <input type="number" id="RUIDO_PROB" min="0" max="1" step="0.01">
  <label for="RUIDO_PRIORIDAD">Ruido de prioridad (±)</label>
  <small>Variación relativa del orden en que cada alumno elige sus ramos.</small>
  <input type="number" id="RUIDO_PRIORIDAD" min="0" max="1" step="0.01">
  <label for="PESO_PRERREQ">Peso por asignatura dependiente</label>
  <small>Cuánto adelanta un ramo cada asignatura que lo tiene de prerrequisito.</small>
  <input type="number" id="PESO_PRERREQ" min="0" step="0.05">
  <div class="check"><input type="checkbox" id="PROB_DEL_CURSO_REAL">
    <label for="PROB_DEL_CURSO_REAL" style="margin:0">Aprobación del curso que realmente cursa (homologados)</label></div>

  </div>
  <div class="botones" id="botones">
    <button class="principal" onclick="ejecutar()">Ejecutar predicción</button>
    <button onclick="soloGuardar()">Guardar sin ejecutar</button>
    <button onclick="porDefecto()">Valores por defecto</button>
    <button onclick="google.script.host.close()">Cancelar</button>
  </div>
  <div id="estado"></div>
  <pre id="resumen"></pre>
  <div class="botones" id="cerrar" style="display:none">
    <button class="principal" onclick="google.script.host.close()">Cerrar</button>
  </div>

<script>
  const NUM = ['N_SIMULACIONES','SEMILLA','MAX_CREDITOS','RUIDO_PROB','RUIDO_PRIORIDAD','PESO_PRERREQ','N_OPTATIVOS'];
  const CARRERAS = ['ICI','ICD','INF'];
  const $ = id => document.getElementById(id);
  function estado(msg, cls) { const e = $('estado'); e.textContent = msg; e.className = cls || ''; }

  function llenar(p) {
    NUM.forEach(k => $(k).value = p[k]);
    CARRERAS.forEach(c => $(c).value = (p.INGRESOS || {})[c] || 0);
    $('PROB_DEL_CURSO_REAL').checked = !!p.PROB_DEL_CURSO_REAL;
    $('PERIODO_IMPAR').value = String(p.PERIODO_IMPAR !== false);
    $('RESTRINGIR_HOM_ADELANTO').checked = !!p.RESTRINGIR_HOM_ADELANTO;
  }
  function leer() {
    const p = { INGRESOS: {} };
    NUM.forEach(k => p[k] = $(k).value);
    CARRERAS.forEach(c => p.INGRESOS[c] = $(c).value);
    p.PROB_DEL_CURSO_REAL = $('PROB_DEL_CURSO_REAL').checked;
    p.PERIODO_IMPAR = $('PERIODO_IMPAR').value;
    p.RESTRINGIR_HOM_ADELANTO = $('RESTRINGIR_HOM_ADELANTO').checked;
    return p;
  }
  function bloquear(si) { document.querySelectorAll('#botones button').forEach(b => b.disabled = si); }
  function porDefecto() {
    google.script.run
      .withSuccessHandler(p => { llenar(p); estado('Valores por defecto cargados. Se guardan al ejecutar o guardar.', 'ok'); })
      .withFailureHandler(e => estado(e.message, 'error'))
      .obtenerValoresPorDefectoPrediccion();
  }
  function soloGuardar() {
    bloquear(true); estado('Guardando…');
    google.script.run
      .withSuccessHandler(() => { estado('Parámetros guardados.', 'ok'); bloquear(false); })
      .withFailureHandler(e => { estado(e.message, 'error'); bloquear(false); })
      .guardarParametrosPrediccion(leer());
  }
  function ejecutar() {
    bloquear(true); estado('Ejecutando la predicción… puede tardar un minuto.');
    google.script.run
      .withSuccessHandler(res => {
        $('formulario').style.display = 'none'; $('botones').style.display = 'none'; $('intro').style.display = 'none';
        estado('');
        $('resumen').textContent = res; $('resumen').style.display = 'block';
        $('cerrar').style.display = 'flex';
      })
      .withFailureHandler(e => { estado(e.message, 'error'); bloquear(false); })
      .ejecutarPrediccionDesdeVentana(leer());
  }
  google.script.run.withSuccessHandler(llenar)
    .withFailureHandler(e => estado(e.message, 'error'))
    .obtenerParametrosPrediccion();
</script>
</body></html>`;