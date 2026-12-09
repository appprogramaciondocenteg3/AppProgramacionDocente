/**
 * PF_Todo.gs — panel de sugerencias de horario, todo en un archivo.
 *
 * Generado desde los módulos sueltos. Pega este archivo completo en el editor de
 * Apps Script, ejecuta pfInstalar una vez y listo: no hay que tocar menu.gs ni
 * crear un archivo HTML aparte.
 *
 * Contiene, en este orden: PF_Indice.gs, PF_Metricas.gs, PF_Recursos.gs, PF_Delta.gs, PF_Marcas.gs, PF_Io.gs, PF_Tests.gs y el panel PF_Panel.html.
 *
 * Requiere el runtime V8 (el panel va en un template literal). Si el proyecto
 * sigue en Rhino, actívalo en Configuración del proyecto antes de pegar esto.
 */


// ======================================================================
// PF_Indice.gs
// ======================================================================

/**
 * PF_Indice.gs — catálogo del horario y fotografía del semestre.
 *
 * Todo lo público de estos módulos lleva el prefijo PF_ / pf para no chocar con
 * los identificadores globales de evaluar_fo.gs, que vive en el mismo proyecto.
 * Apps Script comparte un único ámbito global entre archivos: redeclarar
 * DIAS_INDICE o _calcularVentana rompe el proyecto entero al guardar.
 */

var PF_DIAS = { "Lu": 0, "Ma": 1, "Mi": 2, "Ju": 3, "Vi": 4, "lu": 0, "ma": 1, "mi": 2, "ju": 3, "vi": 4 };
var PF_DIAS_TEXTO = ["Lu", "Ma", "Mi", "Ju", "Vi"];
var PF_BLOQUES = {
  "1 - 2": 0, "3 - 4": 1, "5 - 6": 2, "7 - 8": 3, "9 - 10": 4, "11 - 12": 5, "13 - 14": 6,
  "1-2": 0, "3-4": 1, "5-6": 2, "7-8": 3, "9-10": 4, "11-12": 5, "13-14": 6
};
var PF_BLOQUES_TEXTO = ["1 - 2", "3 - 4", "5 - 6", "7 - 8", "9 - 10", "11 - 12", "13 - 14"];
var PF_TOTAL_DIAS = 5;
var PF_BLOQUES_POR_DIA = 7;
var PF_TOTAL_BLOQUES = PF_TOTAL_DIAS * PF_BLOQUES_POR_DIA;

/** Valores por defecto. corregirSiglasConGuion cambia la serie histórica de FO: ver PF_Tests. */
function pfConfigPorDefecto() {
  return {
    ventanaIdeal: 4,
    cvIdeal: 0.1,
    alfa: 1,
    semilla: 12345,
    usarBusquedaLocal: true,
    corregirSiglasConGuion: false,
    hojaHorarios: "HorariosYSalas",
    hojaMatriculas: "PREDICCION",
    hojaFotografia: "_Fotografia",
    // Al regenerar, la estimación de alumnos por paralelo (inscritos simulados
    // / réplicas) se escribe en esta columna, cruzando por la columna del
    // paralelo. HorariosYSalas lee esta columna para su Est., así que la grilla
    // pasa a mostrar la estimación simulada. Solo se escribe si el encabezado
    // coincide (o está vacío), y las fórmulas que había se respaldan antes.
    // Asignaturas del semestre: la simulación solo considera las que están en
    // esta hoja (columna de claves). "auto" usa la hoja cuyo nombre es
    // "Asignaturas" + semestre (Asignaturas2027-1), la más reciente si hay varias.
    // Claves protegidas de la Escuela: bloques donde no deben programarse clases
    // (Programación de Docencia, claves protegidas 1er semestre 2027: jueves 7-8).
    bloquesProtegidos: ["Ju 7 - 8"],
    // Salas que no existen: son una réplica de otra, que se anota también ahí cuando
    // el curso tiene muchos alumnos. Nunca se ofrecen como sala, y la réplica
    // acompaña al curso cuando se mueve.
    salasReplica: { "IBC 2-B": "IBC 2-C" },
    hojaAsignaturas: "auto",
    // Hojas de vistas del horario (grillas de DEBUGHORARIO): al pinchar un
    // bloque, el panel pregunta qué asignatura de ese bloque analizar.
    hojasVista: ["GeneraHorarios", "Sinópticos"],
    columnaClaveAsignaturas: "A",
    columnaNombreAsignaturas: "C",
    columnaSemestreAsignaturas: "D",
    columnaCarreraAsignaturas: "F",
    columnaTipoAsignaturas: "B",
    columnaAudienciaAsignaturas: "G",
    // Horas pedagógicas por tipo de clase que pide la malla (cada bloque son 2 horas).
    hojaMallas: "MALLAS",
    hojaDirectorio: "DIRECTORIO",
    hojaCursos: "CursosYProfes",
    columnaParaleloCursos: "D",
    columnaProfesorCursos: "H",
    columnaClaveCursos: "B",
    columnaNumeroCursos: "C",
    // Al crear un paralelo copiando la fila de otro, estas columnas quedan en blanco.
    columnasLimpiarCursos: ["H", "I", "R", "S", "T"],
    // Un paralelo del horario que no está en esa columna quizás no se dicte:
    // se marca y queda fuera de la simulación.
    exigirParaleloEnCursos: true,
    columnaEstimacion: "K",
    encabezadoEstimacion: "Estimación",
    // Al evaluar un movimiento, los alumnos a quienes el cambio empeora vuelven
    // a elegir paralelo. Afecta el ranking de sugerencias y las marcas.
    reubicarAfectados: true
  };
}

/**
 * Réplicas del semestre que trae PREDICCION. Se preguntan al regenerar la
 * fotografía y quedan guardadas con ella. Si no hay a quién preguntar y nunca
 * se eligieron, se usa esto.
 */
var PF_REPLICAS_POR_DEFECTO = 20;

/**
 * Cifra por semestre, con un decimal y coma. PREDICCION trae varias réplicas del
 * mismo semestre, así que todo conteo de alumnos o choques se divide por ellas
 * antes de mostrarlo. "≈0" distingue "casi nada" de "nada".
 */
function pfFmt_(x) {
  var n = Number(x) || 0;
  if (n === 0) return "0";
  // Simétrico: Math.round(-23.5) da -23, y -2,35 debe verse como -2,4 igual que 2,35 como 2,4.
  var r = (n < 0 ? -1 : 1) * Math.round(Math.abs(n) * 10) / 10;
  if (r === 0) return "≈0";
  var partes = String(Math.abs(r)).split(".");
  return (r < 0 ? "-" : "") + pfMiles_(partes[0]) + (partes[1] ? "," + partes[1] : "");
}

/** 25700 -> "25.700". Solo para mensajes. */
function pfMiles_(n) {
  return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

/*
 * Sobre las réplicas no se valida nada: PREDICCION incluye matrículas nuevas
 * simuladas, que varían entre réplicas, así que ni las filas por réplica ni su
 * relación con ALUMNOS dicen si el número es correcto. Lo decide quien regenera.
 */

/** Texto del usuario -> réplicas. Vacío usa la sugerencia; null si no es un entero razonable. */
function pfLeerReplicas_(texto, sugerido) {
  var t = pfTexto_(texto);
  if (t === "") return sugerido;
  if (!/^\d+$/.test(t)) return null;
  var n = Number(t);
  return (n >= 1 && n <= 1000) ? n : null;
}

function pfTexto_(v) {
  return (v === null || v === undefined) ? "" : String(v).trim();
}

/** Generador con semilla (mulberry32). Reemplaza a Math.random para que todo sea repetible. */
function pfRandom_(semilla) {
  var a = semilla >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    var t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function pfBarajar_(arr, rnd) {
  for (var i = arr.length - 1; i > 0; i--) {
    var j = Math.floor(rnd() * (i + 1));
    var tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp;
  }
  return arr;
}

function pfNormalizarDia_(dia) {
  var raw = pfTexto_(dia);
  return raw.length >= 3 ? raw.slice(0, 2) : raw;
}

/** "ICI1241-1" -> "ICI1241-01"; "FIN100-14-6" -> "FIN100-14-06". null si no parece paralelo. */
function pfNormalizarParalelo_(materia) {
  var raw = pfTexto_(materia);
  if (!raw) return null;
  if (raw.length <= 6) return null;
  if (raw === "CLAVE PROTEGIDA") return null;
  if (raw.indexOf("-") === -1) return raw.slice(0, -2) + "-" + raw.slice(-2);
  var parts = raw.split("-");
  if (parts.length > 2) parts = [parts.slice(0, -1).join("-"), parts[parts.length - 1]];
  var curso = pfTexto_(parts[0]);
  var p = pfTexto_(parts[1]);
  if (!curso) return raw;
  if (!p) return curso;
  return curso + "-" + (p.length >= 2 ? p : "0" + p);
}

function pfCursoDesdeParalelo_(idParalelo) {
  return idParalelo ? idParalelo.slice(0, -3) : "";
}

/**
 * Paralelo externo: cursos de servicio (MAT, FIS, IER...) que en la hoja van con
 * paralelo "XX" porque su bloque lo fija otra unidad. Cuentan para choques y
 * ventanas, pero no tiene sentido sugerir moverlos.
 */
function pfEsExterno_(idParalelo) {
  return /-XX$/i.test(pfTexto_(idParalelo));
}

/**
 * Sigla de la matrícula -> sigla del catálogo.
 * Con corregir=true, una sigla que ya existe en el catálogo se respeta tal cual,
 * que es lo que rescata a FIN100-14. Con false reproduce el comportamiento actual.
 */
function pfNormalizarCurso_(materia, setAsignaturas, corregir) {
  var raw = pfTexto_(materia);
  if (!raw) return "";
  if (corregir && setAsignaturas && setAsignaturas[raw]) return raw;
  if (raw.indexOf("-") !== -1) return pfTexto_(raw.split("-")[0]);
  if (raw.length <= 7) return raw;
  if (raw.length >= 3 && /^\d{2}$/.test(raw.slice(-2))) return pfTexto_(raw.slice(0, -2));
  return raw;
}

/** Columnas donde empieza cada sala: se cortan donde el encabezado deja de decir Curso. */
function pfColumnasDeSala_(datosHorario) {
  var encabezado = datosHorario[1] || [];
  var columnas = [];
  for (var c = 3; c < encabezado.length; c += 5) {
    if (pfTexto_(encabezado[c]).toUpperCase() !== "CURSO") break;
    columnas.push(c);
  }
  return columnas;
}

/**
 * Avisa si la grilla no respeta el patrón de cinco columnas por sala. El corte de
 * pfColumnasDeSala_ es silencioso: si a una sala le falta una columna, todas las
 * salas siguientes desaparecen del catálogo sin que nadie lo note. Devuelve textos
 * para mostrar; vacío significa que la forma es la esperada.
 */
function pfValidarColumnas_(datosHorario) {
  var encabezado = datosHorario[1] || [];
  var columnas = pfColumnasDeSala_(datosHorario);
  var avisos = [];
  var sueltas = [];
  for (var c = 3; c < encabezado.length; c++) {
    if (pfTexto_(encabezado[c]).toUpperCase() === "CURSO" && columnas.indexOf(c) === -1) {
      sueltas.push(pfLetraColumna_(c));
    }
  }
  if (sueltas.length) {
    avisos.push("Hay columnas 'Curso' fuera del paso de cinco (" + sueltas.join(", ") +
      "): a alguna sala anterior le falta o le sobra una columna, y esas salas no se leyeron.");
  }
  for (var k = 0; k < columnas.length; k++) {
    var act = pfTexto_(encabezado[columnas[k] + 1]).toUpperCase();
    if (act && act !== "ACTIVIDAD") {
      avisos.push("La sala en la columna " + pfLetraColumna_(columnas[k]) +
        " no tiene 'Actividad' en su segunda columna.");
    }
  }
  return avisos;
}

/** Índice 0 -> "A", 26 -> "AA". Solo para mensajes. */
function pfLetraColumna_(indice) {
  var s = "", n = indice + 1;
  while (n > 0) {
    var r = (n - 1) % 26;
    s = String.fromCharCode(65 + r) + s;
    n = Math.floor((n - 1) / 26);
  }
  return s;
}

/**
 * Lee la matriz bloque x sala. Cada sala ocupa 5 columnas desde la D (índice 3):
 * Curso | Actividad | Profesores | Sala | Est.
 *
 * El corte por encabezado importa: después de la última sala vienen columnas de
 * disponibilidad y listas de iniciales que, leídas con el paso de 5, se cuelan
 * como asignaturas inventadas e inflan el denominador del desbalance.
 */
function pfConstruirCatalogo_(datosHorario, config) {
  var cfg = config || pfConfigPorDefecto();
  var asignaturas = [], paralelos = [], entradas = [], excluidas = [];
  var vistosA = {}, vistosP = {}, bloquesSet = {}, cursoParalelos = {};
  var columnas = pfColumnasDeSala_(datosHorario);
  var replicas = pfColumnasReplica_(datosHorario, cfg).replica;
  // Solo las asignaturas del semestre, si se conocen. Lo demás (reservas de
  // sala, cursos de otras unidades) queda fuera y se informa.
  var permitidas = null, paralelosOk = null;
  if (cfg.asignaturasSemestre && cfg.asignaturasSemestre.length) {
    permitidas = {};
    for (var q = 0; q < cfg.asignaturasSemestre.length; q++) permitidas[cfg.asignaturasSemestre[q]] = true;
  }
  if (cfg.exigirParaleloEnCursos && cfg.paralelosCursos && cfg.paralelosCursos.length) {
    paralelosOk = {};
    for (var w = 0; w < cfg.paralelosCursos.length; w++) paralelosOk[cfg.paralelosCursos[w]] = true;
  }

  for (var i = 1; i < datosHorario.length; i++) {
    var fila = datosHorario[i] || [];
    var dia = pfNormalizarDia_(fila[0]);
    var bloqueTexto = pfTexto_(fila[2]);
    if (!(dia in PF_DIAS) || !(bloqueTexto in PF_BLOQUES)) continue;
    var idBloque = PF_DIAS[dia] * PF_BLOQUES_POR_DIA + PF_BLOQUES[bloqueTexto];

    for (var k = 0; k < columnas.length; k++) {
      var c = columnas[k];
      var idParalelo = pfNormalizarParalelo_(fila[c]);
      if (!idParalelo) continue;
      var curso = pfCursoDesdeParalelo_(idParalelo);
      if (!curso) continue;
      if (permitidas && !permitidas[curso]) {
        excluidas.push({ paralelo: idParalelo, texto: pfTexto_(fila[c]), curso: curso, bloque: idBloque,
                         fila: i, columna: c, motivo: "asignatura" });
        continue;
      }
      if (paralelosOk && !paralelosOk[idParalelo]) {
        excluidas.push({ paralelo: idParalelo, texto: pfTexto_(fila[c]), curso: curso, bloque: idBloque,
                         fila: i, columna: c, motivo: "paralelo" });
        continue;
      }

      if (!vistosA[curso]) { vistosA[curso] = true; asignaturas.push(curso); }
      if (!vistosP[idParalelo]) {
        vistosP[idParalelo] = true;
        paralelos.push(idParalelo);
        bloquesSet[idParalelo] = {};
        if (!cursoParalelos[curso]) cursoParalelos[curso] = [];
        cursoParalelos[curso].push(idParalelo);
      }
      bloquesSet[idParalelo][idBloque] = true;
      entradas.push({
        paralelo: idParalelo,
        bloque: idBloque,
        actividad: pfTexto_(fila[c + 1]).toUpperCase(),
        profesor: pfTexto_(fila[c + 2]),
        sala: pfTexto_(fila[c + 3]),
        fila: i,      // índice en la matriz leída; la fila de la hoja es i + 1
        columna: c,   // índice de la celda del curso; la columna de la hoja es c + 1
        // La misma clase anotada en una sala réplica (IBC 2-B junto a IBC 2-C): no es otra clase.
        replica: (c in replicas) && pfNormalizarParalelo_(fila[replicas[c]]) === idParalelo
      });
    }
  }

  var bloquesPorParalelo = {};
  for (var p in bloquesSet) {
    var lista = [];
    for (var b in bloquesSet[p]) lista.push(Number(b));
    lista.sort(function (x, y) { return x - y; });
    bloquesPorParalelo[p] = lista;
  }
  return {
    asignaturas: asignaturas,
    paralelos: paralelos,
    bloquesPorParalelo: bloquesPorParalelo,
    cursoParalelos: cursoParalelos,
    setAsignaturas: vistosA,
    entradas: entradas,
    excluidas: excluidas,
    columnasDeSala: columnas
  };
}

/** Cursos inscritos por alumno, filtrados contra el catálogo. */
function pfCursosPorAlumno_(datosMatricula, catalogo, config) {
  var cfg = config || pfConfigPorDefecto();
  var salida = [];
  for (var i = 1; i < datosMatricula.length; i++) {
    var fila = datosMatricula[i] || [];
    var materias = pfTexto_(fila[1]).split(",");
    var vistos = {}, cursos = [];
    for (var j = 0; j < materias.length; j++) {
      var curso = pfNormalizarCurso_(materias[j], catalogo.setAsignaturas, cfg.corregirSiglasConGuion);
      if (curso && catalogo.setAsignaturas[curso] && !vistos[curso]) {
        vistos[curso] = true;
        cursos.push(curso);
      }
    }
    salida.push(cursos);
  }
  return salida;
}

/**
 * Fotografía del semestre: qué paralelo toma cada alumno.
 * Mismo método que evaluar_fo.gs — variable más restringida primero, valor menos
 * cargado primero, branch and bound sobre choques — pero con azar sembrado.
 */
function pfConstruirFotografia_(cursosPorAlumno, catalogo, config) {
  var cfg = config || pfConfigPorDefecto();
  var ocupacion = {};
  for (var i = 0; i < catalogo.paralelos.length; i++) ocupacion[catalogo.paralelos[i]] = 0;
  var rnd = pfRandom_(cfg.semilla);
  var fotografia = [];
  for (var e = 0; e < cursosPorAlumno.length; e++) {
    fotografia.push(pfAsignarAlumno_(cursosPorAlumno[e] || [], catalogo.cursoParalelos,
                                     catalogo.bloquesPorParalelo, ocupacion, cfg, rnd));
  }
  return { fotografia: fotografia, ocupacion: ocupacion };
}

/**
 * Elige paralelo para cada asignatura de un alumno: variable más restringida
 * primero, valor menos cargado primero, branch and bound sobre choques y luego
 * búsqueda local sobre ventanas. Suma al alumno en `ocupacion`.
 *
 * Es la misma pieza para armar la fotografía entera y para reubicar a un solo
 * alumno después de mover un curso.
 */
function pfAsignarAlumno_(crudos, cursoParalelos, bloquesPorParalelo, ocupacion, cfg, rnd) {
  var cursos = [];
  for (var k = 0; k < crudos.length; k++) {
    if (cursoParalelos[crudos[k]] && cursoParalelos[crudos[k]].length) cursos.push(crudos[k]);
  }
  if (!cursos.length) return [];

  cursos.sort(function (a, b) { return cursoParalelos[a].length - cursoParalelos[b].length; });

  var mejor = { choques: Infinity, path: null };
  pfBacktrack_(0, 0, 0, 0, {}, cursos, cursoParalelos, bloquesPorParalelo, ocupacion, mejor);
  var path = mejor.path || {};

  var asignacion = {}, counts = pfCeros_(PF_TOTAL_BLOQUES);
  for (var q = 0; q < cursos.length; q++) {
    var idp = path[cursos[q]];
    if (!idp) continue;
    asignacion[cursos[q]] = idp;
    ocupacion[idp] = (ocupacion[idp] || 0) + 1;
    pfSumarBloques_(counts, bloquesPorParalelo[idp], 1);
  }

  if (cfg.usarBusquedaLocal) {
    pfBusquedaLocal_(cursos, asignacion, counts, ocupacion, cursoParalelos,
                     bloquesPorParalelo, cfg.ventanaIdeal, rnd);
  }

  var elegidos = [];
  for (var r = 0; r < cursos.length; r++) {
    if (asignacion[cursos[r]]) elegidos.push(asignacion[cursos[r]]);
  }
  return elegidos;
}

function pfOcupacionDesdeFotografia_(fotografia) {
  var ocupacion = {};
  for (var i = 0; i < fotografia.length; i++) {
    var l = fotografia[i] || [];
    for (var j = 0; j < l.length; j++) ocupacion[l[j]] = (ocupacion[l[j]] || 0) + 1;
  }
  return ocupacion;
}

/**
 * Inscritos simulados por paralelo, incluidos los del catálogo que no tienen
 * a nadie (quedan en 0). Es lo que se escribe en la columna de estimación: un
 * paralelo que se quedó sin alumnos debe mostrar 0, no volver a su fórmula.
 */
function pfOcupacionCompleta_(catalogo, fotografia) {
  var ocupacion = {};
  for (var i = 0; i < catalogo.paralelos.length; i++) ocupacion[catalogo.paralelos[i]] = 0;
  var suma = pfOcupacionDesdeFotografia_(fotografia);
  for (var p in suma) ocupacion[p] = suma[p];
  return ocupacion;
}

function pfCambiarOcupacion_(ocupacion, paralelos, signo) {
  for (var i = 0; i < paralelos.length; i++) {
    ocupacion[paralelos[i]] = (ocupacion[paralelos[i]] || 0) + signo;
  }
}

function pfCeros_(n) {
  var a = new Array(n);
  for (var i = 0; i < n; i++) a[i] = 0;
  return a;
}

function pfSumarBloques_(counts, bloques, signo) {
  if (!bloques) return;
  for (var i = 0; i < bloques.length; i++) {
    var b = bloques[i];
    if (b >= 0 && b < PF_TOTAL_BLOQUES) counts[b] += signo;
  }
}

/**
 * state son DOS máscaras de 32 bits, no una de 35.
 * Los operadores de bits de JavaScript truncan a 32, así que con una sola palabra
 * los bloques 32, 33 y 34 (el final del viernes) se solapan con los del lunes
 * temprano y aparecen choques fantasma. Es el tipo de error que no se nota:
 * la corrida termina, entrega un número, y el número está mal.
 */
function pfBacktrack_(pos, lo, hi, choques, path, cursos, cursoParalelos, bloquesPorParalelo, ocupacion, mejor) {
  if (pos >= cursos.length) {
    mejor.choques = choques;
    mejor.path = path;
    return;
  }
  var curso = cursos[pos];
  var paralelos = cursoParalelos[curso].slice().sort(function (p1, p2) {
    return (ocupacion[p1] || 0) - (ocupacion[p2] || 0);
  });
  for (var i = 0; i < paralelos.length; i++) {
    var idp = paralelos[i];
    var bloques = bloquesPorParalelo[idp] || [];
    var cp = 0, nlo = lo, nhi = hi;
    for (var j = 0; j < bloques.length; j++) {
      var b = bloques[j];
      if (b < 0 || b >= PF_TOTAL_BLOQUES) continue;
      if (b < 32) {
        if ((nlo >>> b) & 1) cp++;
        nlo |= (1 << b);
      } else {
        if ((nhi >>> (b - 32)) & 1) cp++;
        nhi |= (1 << (b - 32));
      }
    }
    if (choques + cp >= mejor.choques) continue;
    var np = {};
    for (var key in path) np[key] = path[key];
    np[curso] = idp;
    pfBacktrack_(pos + 1, nlo, nhi, choques + cp, np, cursos, cursoParalelos, bloquesPorParalelo, ocupacion, mejor);
  }
}

/** Hill climbing sobre ventanas que nunca acepta un choque nuevo. */
function pfBusquedaLocal_(cursos, asignacion, counts, ocupacion, cursoParalelos,
                          bloquesPorParalelo, ventanaIdeal, rnd) {
  var orden = pfBarajar_(cursos.slice(), rnd);
  var mejora = true;
  while (mejora) {
    mejora = false;
    for (var i = 0; i < orden.length; i++) {
      var curso = orden[i];
      var idActual = asignacion[curso];
      if (!idActual) continue;

      var vActual = pfVentanaDeConteos_(counts, ventanaIdeal);
      var bloquesActuales = bloquesPorParalelo[idActual] || [];
      pfSumarBloques_(counts, bloquesActuales, -1);

      var candidatos = cursoParalelos[curso] || [];
      var aceptado = false;
      for (var k = 0; k < candidatos.length; k++) {
        var idNuevo = candidatos[k];
        if (idNuevo === idActual) continue;
        var bn = bloquesPorParalelo[idNuevo] || [];
        var choca = false;
        for (var j = 0; j < bn.length; j++) {
          if (bn[j] >= 0 && bn[j] < PF_TOTAL_BLOQUES && counts[bn[j]] > 0) { choca = true; break; }
        }
        if (choca) continue;

        pfSumarBloques_(counts, bn, 1);
        if (pfVentanaDeConteos_(counts, ventanaIdeal) < vActual) {
          asignacion[curso] = idNuevo;
          ocupacion[idActual] = (ocupacion[idActual] || 0) - 1;
          ocupacion[idNuevo] = (ocupacion[idNuevo] || 0) + 1;
          mejora = true; aceptado = true;
          break;
        }
        pfSumarBloques_(counts, bn, -1);
      }
      if (!aceptado) pfSumarBloques_(counts, bloquesActuales, 1);
    }
  }
}

/** pfVentana_ sobre un arreglo de conteos por bloque, sin armar la lista de bloques. */
function pfVentanaDeConteos_(counts, ventanaIdeal) {
  var total = 0;
  for (var d = 0; d < PF_TOTAL_DIAS; d++) total += pfVentanaDia_(counts, d * PF_BLOQUES_POR_DIA);
  return pfPenalizarVentana_(total, pfUmbralVentana_(ventanaIdeal));
}

function pfBloquesDesdeConteos_(counts) {
  var res = [];
  for (var b = 0; b < counts.length; b++) {
    for (var i = 0; i < counts[b]; i++) res.push(b);
  }
  return res;
}

/**
 * Columnas de las salas réplica: { replica: { colRéplica: colReal }, real: { colReal: colRéplica } }
 * (índices 0-based de la celda del curso). Por nombre de sala, sin importar mayúsculas ni espacios.
 */
function pfColumnasReplica_(datosHorario, cfg) {
  var mapa = ((cfg || pfConfigPorDefecto()).salasReplica) || {};
  var porNombre = {}, salida = { replica: {}, real: {} };
  pfSalas_(datosHorario, pfColumnasDeSala_(datosHorario)).forEach(function (s) {
    porNombre[pfTexto_(s.nombre).toUpperCase().replace(/\s+/g, " ")] = s.columna;
  });
  for (var r in mapa) {
    var cr = porNombre[pfTexto_(r).toUpperCase().replace(/\s+/g, " ")];
    var cl = porNombre[pfTexto_(mapa[r]).toUpperCase().replace(/\s+/g, " ")];
    if (cr === undefined || cl === undefined) continue;
    salida.replica[cr] = cl;
    salida.real[cl] = cr;
  }
  return salida;
}

/** ["Ju 7 - 8"] -> { 24: true }. Ignora lo que no reconoce. */
function pfIdsBloques_(etiquetas) {
  var ids = {};
  for (var i = 0; i < (etiquetas || []).length; i++) {
    var t = pfTexto_(etiquetas[i]), dia = t.slice(0, 2), bloque = pfTexto_(t.slice(2)).replace(/\s+/g, " ");
    if (!(dia in PF_DIAS)) continue;
    if (!(bloque in PF_BLOQUES)) bloque = bloque.replace(/\s*-\s*/, " - ");
    if (bloque in PF_BLOQUES) ids[PF_DIAS[dia] * PF_BLOQUES_POR_DIA + PF_BLOQUES[bloque]] = true;
  }
  return ids;
}

function pfEtiquetaBloque_(id) {
  return PF_DIAS_TEXTO[Math.floor(id / PF_BLOQUES_POR_DIA)] + " " + PF_BLOQUES_TEXTO[id % PF_BLOQUES_POR_DIA];
}

// ======================================================================
// PF_Metricas.gs
// ======================================================================

/**
 * PF_Metricas.gs — ventanas, choques, desbalance e histogramas.
 *
 * Todo lo de este archivo es función pura sobre objetos planos: no toca
 * SpreadsheetApp, así que se puede probar entero fuera de Google.
 */

/**
 * Ventanas de un alumno. Réplica exacta de _calcularVentana de evaluar_fo.gs,
 * incluyendo sus dos rarezas: un traslape se cobra como PF_BLOQUES_POR_DIA
 * ventanas, y tener clases en la mañana y en la tarde suma una ventana de almuerzo.
 */
function pfVentana_(bloquesOcupados, ventanaIdeal) {
  if (!bloquesOcupados || bloquesOcupados.length === 0) return 0;
  var umbral = (isFinite(Number(ventanaIdeal)) && Number(ventanaIdeal) > 0) ? Number(ventanaIdeal) : 4;
  var orden = bloquesOcupados.slice().sort(function (a, b) { return a - b; });

  var porDia = {};
  for (var d = 0; d < PF_TOTAL_DIAS; d++) porDia[d] = [];
  for (var i = 0; i < orden.length; i++) {
    var dia = Math.floor(orden[i] / PF_BLOQUES_POR_DIA);
    if (porDia[dia]) porDia[dia].push(orden[i] % PF_BLOQUES_POR_DIA);
  }

  var total = 0;
  for (var dd = 0; dd < PF_TOTAL_DIAS; dd++) {
    var bd = porDia[dd];
    if (bd.length < 2) continue;
    for (var k = 0; k < bd.length - 1; k++) {
      var v = bd[k + 1] - bd[k] - 1;
      if (v < 0) v = PF_BLOQUES_POR_DIA;
      total += v;
    }
    if (bd[0] <= 3 && bd[bd.length - 1] >= 4) total += 1;
  }

  if (total > umbral) return umbral + Math.pow(total - umbral, 2);
  return total;
}

/** Ventanas sin penalizar, para reportar la distribución en unidades entendibles. */
function pfVentanaCruda_(bloquesOcupados) {
  if (!bloquesOcupados || bloquesOcupados.length === 0) return 0;
  var orden = bloquesOcupados.slice().sort(function (a, b) { return a - b; });
  var porDia = {};
  for (var d = 0; d < PF_TOTAL_DIAS; d++) porDia[d] = [];
  for (var i = 0; i < orden.length; i++) {
    var dia = Math.floor(orden[i] / PF_BLOQUES_POR_DIA);
    if (porDia[dia]) porDia[dia].push(orden[i] % PF_BLOQUES_POR_DIA);
  }
  var total = 0;
  for (var dd = 0; dd < PF_TOTAL_DIAS; dd++) {
    var bd = porDia[dd];
    if (bd.length < 2) continue;
    for (var k = 0; k < bd.length - 1; k++) {
      var v = bd[k + 1] - bd[k] - 1;
      if (v < 0) v = PF_BLOQUES_POR_DIA;
      total += v;
    }
    if (bd[0] <= 3 && bd[bd.length - 1] >= 4) total += 1;
  }
  return total;
}

/**
 * Lo mismo que pfVentanaCruda_ para un solo día, a partir de cuántas clases hay
 * en cada uno de sus 7 bloques (más de una = traslape, que se cobra como un día
 * de ventanas). Existe para no reconstruir todo el horario de un alumno cuando
 * un movimiento solo le cambia uno o dos días.
 */
function pfVentanaDia_(conteos, desde) {
  var previo = -1, total = 0, primero = -1, ultimo = -1, n = 0;
  for (var b = 0; b < PF_BLOQUES_POR_DIA; b++) {
    var k = conteos[desde + b];
    if (!k) continue;
    if (primero < 0) primero = b;
    ultimo = b;
    for (var j = 0; j < k; j++) {
      if (previo >= 0) {
        var v = b - previo - 1;
        if (v < 0) v = PF_BLOQUES_POR_DIA;
        total += v;
      }
      previo = b;
      n++;
    }
  }
  if (n < 2) return 0;
  if (primero <= 3 && ultimo >= 4) total += 1;
  return total;
}

function pfUmbralVentana_(ventanaIdeal) {
  return (isFinite(Number(ventanaIdeal)) && Number(ventanaIdeal) > 0) ? Number(ventanaIdeal) : 4;
}

function pfPenalizarVentana_(total, umbral) {
  return total > umbral ? umbral + Math.pow(total - umbral, 2) : total;
}

function pfBloquesDeAlumno_(paralelos, bloquesPorParalelo) {
  var bloques = [];
  for (var i = 0; i < paralelos.length; i++) {
    var lista = bloquesPorParalelo[paralelos[i]];
    if (!lista) continue;
    for (var j = 0; j < lista.length; j++) bloques.push(lista[j]);
  }
  return bloques;
}

function pfChoques_(bloques) {
  var vistos = {}, repetidos = 0;
  for (var i = 0; i < bloques.length; i++) {
    if (vistos[bloques[i]]) repetidos++;
    else vistos[bloques[i]] = true;
  }
  return repetidos;
}

/** Las tres cifras que definen a un alumno dentro de un horario dado. */
function pfMetricasAlumno_(paralelos, bloquesPorParalelo, ventanaIdeal) {
  var bloques = pfBloquesDeAlumno_(paralelos, bloquesPorParalelo);
  return {
    ventana: pfVentana_(bloques, ventanaIdeal),
    ventanaCruda: pfVentanaCruda_(bloques),
    choques: pfChoques_(bloques)
  };
}

/**
 * Estado agregado: totales más histogramas.
 * Los histogramas son contadores, y por eso un movimiento se aplica restando
 * de una casilla y sumando en otra, sin recorrer a nadie más.
 */
function pfEstadoDesdeFotografia_(fotografia, bloquesPorParalelo, ventanaIdeal) {
  var estado = {
    totVentana: 0, totVentanaCruda: 0, totChoques: 0, conCarga: 0,
    histVentanaCruda: {}, histChoques: {}
  };
  for (var i = 0; i < fotografia.length; i++) {
    var paralelos = fotografia[i];
    if (!paralelos || !paralelos.length) continue;
    estado.conCarga++;
    var m = pfMetricasAlumno_(paralelos, bloquesPorParalelo, ventanaIdeal);
    estado.totVentana += m.ventana;
    estado.totVentanaCruda += m.ventanaCruda;
    estado.totChoques += m.choques;
    estado.histVentanaCruda[m.ventanaCruda] = (estado.histVentanaCruda[m.ventanaCruda] || 0) + 1;
    estado.histChoques[m.choques] = (estado.histChoques[m.choques] || 0) + 1;
  }
  return estado;
}

/**
 * Desbalance entre paralelos. No se descompone por alumno (sigma sobre media no es
 * aditiva), pero sí por asignatura, que es lo que permite recalcular solo las tocadas.
 */
function pfDesbalanceAsignatura_(paralelosDeAsignatura, ocupacion, cvIdeal) {
  var n = paralelosDeAsignatura.length;
  if (n <= 1) return { sigma: 0, media: 0, cv: 0, total: 0, ideal: 0, paralelos: n };
  var inscritos = [], total = 0;
  for (var i = 0; i < n; i++) {
    var v = ocupacion[paralelosDeAsignatura[i]] || 0;
    inscritos.push(v);
    total += v;
  }
  var media = total / n, varianza = 0;
  for (var j = 0; j < n; j++) varianza += Math.pow(inscritos[j] - media, 2);
  varianza = varianza / n;
  var sigma = Math.sqrt(varianza);
  return {
    sigma: sigma, media: media, total: total, paralelos: n,
    cv: media > 0 ? sigma / media : 0,
    ideal: media * cvIdeal
  };
}

/**
 * Desbalance legible: desviación estándar promedio de los inscritos entre los
 * paralelos de una misma asignatura, solo para las que tienen dos o más.
 * En alumnos simulados; dividir por las réplicas para verlo por semestre.
 */
function pfDesbalancePromedio_(catalogo, ocupacion) {
  var suma = 0, n = 0;
  for (var i = 0; i < catalogo.asignaturas.length; i++) {
    var ps = catalogo.cursoParalelos[catalogo.asignaturas[i]] || [];
    if (ps.length < 2) continue;
    suma += pfDesbalanceAsignatura_(ps, ocupacion, 0).sigma;
    n++;
  }
  return n ? suma / n : 0;
}

/** Los dos factores de la FO, para poder compararse con lo que reporta la planilla. */
function pfRazones_(catalogo, ocupacion, estado, config) {
  var cfg = config || pfConfigPorDefecto();
  var sumaReal = 0, sumaIdeal = 0;
  for (var i = 0; i < catalogo.asignaturas.length; i++) {
    var a = catalogo.asignaturas[i];
    var d = pfDesbalanceAsignatura_(catalogo.cursoParalelos[a] || [], ocupacion, cfg.cvIdeal);
    sumaReal += d.sigma;
    sumaIdeal += d.ideal;
  }
  var n = catalogo.asignaturas.length || 1;
  var desbalanceReal = sumaReal / n;
  var desbalanceIdeal = sumaIdeal / n;
  var ratioDesbalance = Math.pow(desbalanceReal / Math.max(desbalanceIdeal, 1e-6), cfg.alfa);
  var ratioVentana = estado.totVentana / Math.max(estado.conCarga * cfg.ventanaIdeal, 1e-6);
  return {
    ratioDesbalance: ratioDesbalance,
    ratioVentana: ratioVentana,
    foTotal: ratioDesbalance * ratioVentana,
    choques: estado.totChoques,
    conCarga: estado.conCarga
  };
}

/** Distribución acumulada, que es como se lee de verdad: "cuántos alumnos con 5 ventanas o menos". */
function pfDistribucion_(histograma, total) {
  var claves = [];
  for (var k in histograma) claves.push(Number(k));
  claves.sort(function (a, b) { return a - b; });
  var acumulado = 0, filas = [];
  for (var i = 0; i < claves.length; i++) {
    acumulado += histograma[claves[i]];
    filas.push({
      valor: claves[i],
      alumnos: histograma[claves[i]],
      acumulado: acumulado,
      porcentaje: total > 0 ? Math.round((acumulado / total) * 1000) / 10 : 0
    });
  }
  return filas;
}

// ======================================================================
// PF_Recursos.gs
// ======================================================================

/**
 * PF_Recursos.gs — restricción dura: el profesor.
 *
 * Son dos comprobaciones distintas y hacen falta las dos.
 *
 * 1. Que pueda venir. La disponibilidad ya está en HorariosYSalas, en las columnas
 *    que siguen a la última sala: "Disponibilidad" y "Disponibilidad Agregados"
 *    traen, por bloque, las iniciales de quienes pueden hacer clases; las dos
 *    últimas columnas mapean inicial a nombre.
 * 2. Que no esté ya ocupado. Estar disponible no es estar libre: la columna dice
 *    cuándo puede estar en la escuela, no si ese bloque ya lo tiene tomado por
 *    otro curso.
 *
 * Las salas no se revisan: se reasignan y no son una restricción para sugerir.
 * Las ayudantías tampoco atan al profesor.
 */

var PF_ACTIVIDADES_CON_PROFESOR = { "CATEDRA": true, "TALLER": true, "LABORATORIO": true };

/**
 * Profesores de una clase según su actividad. Las ayudantías no cuentan. En un
 * paralelo con taller, "A, B" es A en cátedra (y laboratorio) y B en taller; con
 * un solo nombre, es de todo. Sin taller, todos los nombres son de la cátedra.
 */
function pfProfesoresDeClase_(texto, actividad, conTaller) {
  if (!PF_ACTIVIDADES_CON_PROFESOR[actividad]) return [];
  var t = pfTexto_(texto);
  if (!t || t === "()") return [];
  var partes = t.split(",").map(pfTexto_).filter(function (x) { return x && x !== "()"; });
  if (!partes.length) return [];
  if (!conTaller) return partes;
  if (actividad === "TALLER") return [partes.length > 1 ? partes[1] : partes[0]];
  return [partes[0]];
}

/**
 * Paralelos de asignaturas con taller (para leer "A, B" como cátedra y taller). Una
 * asignatura tiene taller si alguno de sus paralelos tiene una clase de taller o si
 * MALLAS le asigna horas de taller: así vale también para un paralelo cuyo taller
 * aún no está en la grilla.
 */
function pfParalelosConTaller_(entradas, horasMallas) {
  var asig = {}, con = {};
  (entradas || []).forEach(function (e) { if (e.actividad === "TALLER" && !e.replica) asig[pfCursoDesdeParalelo_(e.paralelo)] = true; });
  (entradas || []).forEach(function (e) {
    var c = pfCursoDesdeParalelo_(e.paralelo);
    if (asig[c] || ((horasMallas || {})[c] || {}).TALLER > 0) con[e.paralelo] = true;
  });
  return con;
}

/** "María  GónzaléZ " -> "MARIA GONZALEZ". Conserva la Ñ. */
function pfNombreComparable_(nombre) {
  var t = pfTexto_(nombre).toUpperCase().replace(/\s+/g, " ").replace(/Ñ/g, "\u0000");
  t = t.normalize ? t.normalize("NFD").replace(/[\u0300-\u036f]/g, "") : t;
  return t.replace(/\u0000/g, "Ñ");
}

function pfBuscarColumna_(encabezado, texto) {
  for (var c = 0; c < encabezado.length; c++) {
    if (pfTexto_(encabezado[c]).toUpperCase() === texto.toUpperCase()) return c;
  }
  return -1;
}

function pfSepararIniciales_(celda) {
  var partes = pfTexto_(celda).split(",");
  var salida = [];
  for (var i = 0; i < partes.length; i++) {
    var v = pfTexto_(partes[i]);
    if (v) salida.push(v.toUpperCase());
  }
  return salida;
}

/**
 * Índices de recursos: quién puede, quién ya está ocupado y qué sala está tomada.
 * Se construye una vez, junto al catálogo.
 */
function pfRecursos_(datosHorario, catalogo, horasMallas) {
  var encabezado = datosHorario[1] || [];
  var colDisp = pfBuscarColumna_(encabezado, "Disponibilidad");
  var colDispAgr = pfBuscarColumna_(encabezado, "Disponibilidad Agregados");
  var colSigla = pfBuscarColumna_(encabezado, "sigla");
  var colProfesor = pfBuscarColumna_(encabezado, "profesor");

  // Diccionario de siglas (columnas "sigla" y "profesor", DW y DX en la planilla):
  // el nombre que aparece en la grilla se traduce a la sigla que usan las
  // columnas de disponibilidad.
  var siglaPorNombre = {}, nombrePorSigla = {};
  if (colSigla >= 0 && colProfesor >= 0) {
    // Desde la fila 3: la 2 es la de los encabezados ("sigla", "profesor").
    for (var i = 2; i < datosHorario.length; i++) {
      var sigla = pfTexto_((datosHorario[i] || [])[colSigla]).toUpperCase();
      var nombre = pfTexto_((datosHorario[i] || [])[colProfesor]).toUpperCase();
      if (sigla && nombre) {
        siglaPorNombre[pfNombreComparable_(nombre)] = sigla;
        nombrePorSigla[sigla] = nombre;
      }
    }
  }

  var disponibilidad = {};
  for (var f = 1; f < datosHorario.length; f++) {
    var fila = datosHorario[f] || [];
    var dia = pfNormalizarDia_(fila[0]);
    var bloqueTexto = pfTexto_(fila[2]);
    if (!(dia in PF_DIAS) || !(bloqueTexto in PF_BLOQUES)) continue;
    var idBloque = PF_DIAS[dia] * PF_BLOQUES_POR_DIA + PF_BLOQUES[bloqueTexto];
    if (!disponibilidad[idBloque]) disponibilidad[idBloque] = {};
    var listas = [];
    if (colDisp >= 0) listas = listas.concat(pfSepararIniciales_(fila[colDisp]));
    if (colDispAgr >= 0) listas = listas.concat(pfSepararIniciales_(fila[colDispAgr]));
    for (var j = 0; j < listas.length; j++) disponibilidad[idBloque][listas[j]] = true;
  }

  var profesorEnBloque = {}, entradasPorParalelo = {};
  var entradas = catalogo.entradas || [];
  var conTaller = pfParalelosConTaller_(entradas, horasMallas || ((PF_MEMO.config || {}).horasMallas));
  for (var e = 0; e < entradas.length; e++) {
    var it = entradas[e];
    if (!entradasPorParalelo[it.paralelo]) entradasPorParalelo[it.paralelo] = [];
    entradasPorParalelo[it.paralelo].push(it);
    if (it.replica) continue;
    // Cada profesor de la clase (las ayudantías no cuentan; en cursos con taller, el segundo nombre es el del taller).
    it.profesores = pfProfesoresDeClase_(it.profesor, it.actividad, conTaller[it.paralelo]);
    for (var q = 0; q < it.profesores.length; q++) {
      var clave = it.bloque + "|" + it.profesores[q].toUpperCase();
      if (!profesorEnBloque[clave]) profesorEnBloque[clave] = [];
      if (profesorEnBloque[clave].indexOf(it.paralelo) === -1) profesorEnBloque[clave].push(it.paralelo);
    }
  }

  return {
    disponibilidad: disponibilidad,
    siglaPorNombre: siglaPorNombre,
    nombrePorSigla: nombrePorSigla,
    profesorEnBloque: profesorEnBloque,
    entradasPorParalelo: entradasPorParalelo,
    conTaller: conTaller,
    tieneDisponibilidad: colDisp >= 0 || colDispAgr >= 0
  };
}

/**
 * Quién dicta el paralelo, según sus entradas de cátedra, taller o laboratorio.
 * sinProfesor=true significa que al menos una de esas entradas tiene la celda
 * vacía: en ese caso pfConflictos_ no tiene contra qué validar y la sugerencia
 * sale sin restricción de profesor. El panel debe decirlo, no callarlo.
 */
function pfProfesorDelParalelo_(recursos, paralelo) {
  var entradas = (recursos && recursos.entradasPorParalelo[paralelo]) || [];
  var profesores = [], sinProfesor = false, conActividad = false, porActividad = {};
  var conTaller = (recursos && recursos.conTaller) || pfParalelosConTaller_(entradas);
  for (var i = 0; i < entradas.length; i++) {
    var it = entradas[i];
    if (!PF_ACTIVIDADES_CON_PROFESOR[it.actividad] || it.replica) continue;
    conActividad = true;
    var ps = it.profesores || pfProfesoresDeClase_(it.profesor, it.actividad, conTaller[paralelo]);
    if (!ps.length) { sinProfesor = true; continue; }
    ps.forEach(function (p) {
      if (profesores.indexOf(p) === -1) profesores.push(p);
      var l = porActividad[it.actividad] || (porActividad[it.actividad] = []);
      if (l.indexOf(p) === -1) l.push(p);
    });
  }
  return { profesores: profesores, sinProfesor: conActividad && sinProfesor, porActividad: porActividad };
}

function pfOtrosEn_(mapa, clave, paralelo) {
  var lista = mapa[clave] || [];
  var otros = [];
  for (var i = 0; i < lista.length; i++) {
    if (lista[i] !== paralelo && otros.indexOf(lista[i]) === -1) otros.push(lista[i]);
  }
  return otros;
}

/**
 * Qué se rompe si este paralelo se mueve al bloque destino.
 * Devuelve textos listos para mostrar; vacío significa que nadie tiene que estar
 * en dos partes a la vez.
 */
function pfConflictos_(recursos, paralelo, bloqueDesde, bloqueHasta, profesorSupuesto) {
  var conflictos = [];
  var entradas = (recursos.entradasPorParalelo[paralelo] || []);
  var vistos = {};

  for (var i = 0; i < entradas.length; i++) {
    var it = entradas[i];
    if (it.bloque !== bloqueDesde) continue;

    if (it.replica || !PF_ACTIVIDADES_CON_PROFESOR[it.actividad]) continue;
    // Los profesores de esta clase; sin profesor en la hoja, el supuesto (elegido en el panel).
    var deClase = it.profesores || pfProfesoresDeClase_(it.profesor, it.actividad, (recursos.conTaller || {})[paralelo]);
    if (!deClase.length && profesorSupuesto) deClase = pfProfesoresDeClase_(profesorSupuesto, it.actividad, (recursos.conTaller || {})[paralelo]);
    for (var pc = 0; pc < deClase.length; pc++) {
      var profesor = deClase[pc];
      var nombre = profesor.toUpperCase();
      var sigla = pfSiglaDeProfesor_(recursos, nombre);
      var disp = recursos.disponibilidad[bloqueHasta] || {};

      if (recursos.tieneDisponibilidad && sigla && !disp[sigla]) {
        var m1 = profesor + " no está disponible en ese bloque";
        if (!vistos[m1]) { vistos[m1] = true; conflictos.push(m1); }
      }
      var ocupado = pfOtrosEn_(recursos.profesorEnBloque, bloqueHasta + "|" + nombre, paralelo);
      if (ocupado.length) {
        var m2 = profesor + " ya hace clases ahí (" + ocupado.join(", ") + ")";
        if (!vistos[m2]) { vistos[m2] = true; conflictos.push(m2); }
      }
    }
  }
  return conflictos;
}

/** Sigla de un profesor por su nombre, o el texto mismo si ya es una sigla de la tabla. */
function pfSiglaDeProfesor_(recursos, nombre) {
  var n = pfTexto_(nombre).toUpperCase();
  return recursos.siglaPorNombre[pfNombreComparable_(n)] || (recursos.nombrePorSigla[n] ? n : "");
}

/**
 * ¿Puede el profesor en ese bloque? Un profesor sin sigla en el diccionario se
 * considera disponible en todos los bloques. null solo si la grilla no tiene
 * columnas de disponibilidad.
 */
function pfPuedeEnBloque_(recursos, nombre, idBloque) {
  if (!recursos.tieneDisponibilidad) return null;
  var sigla = pfSiglaDeProfesor_(recursos, nombre);
  if (!sigla) return true;
  return !!(recursos.disponibilidad[idBloque] || {})[sigla];
}

/** Profesores de la tabla sigla/profesor de la grilla, por nombre. */
function pfListaProfesores_(recursos) {
  var lista = [];
  for (var s in recursos.nombrePorSigla) lista.push({ sigla: s, nombre: recursos.nombrePorSigla[s] });
  lista.sort(function (a, b) { return a.nombre < b.nombre ? -1 : (a.nombre > b.nombre ? 1 : 0); });
  return lista;
}

// ======================================================================
// PF_Delta.gs
// ======================================================================

/**
 * PF_Delta.gs — evaluación incremental de un movimiento.
 *
 * La idea: mover un paralelo de bloque solo cambia las cifras de los alumnos
 * inscritos en él. Todos los demás conservan sus bloques, así que su aporte a
 * ventanas y choques es el mismo de antes y no hay nada que volver a sumar.
 */

/** paralelo -> índices de los alumnos que lo tomaron. Se construye una vez. */
function pfIndiceInverso_(fotografia) {
  var indice = {};
  for (var i = 0; i < fotografia.length; i++) {
    var paralelos = fotografia[i] || [];
    for (var j = 0; j < paralelos.length; j++) {
      if (!indice[paralelos[j]]) indice[paralelos[j]] = [];
      indice[paralelos[j]].push(i);
    }
  }
  return indice;
}

function pfClonarEstado_(estado) {
  var copia = {
    totVentana: estado.totVentana,
    totVentanaCruda: estado.totVentanaCruda,
    totChoques: estado.totChoques,
    conCarga: estado.conCarga,
    histVentanaCruda: {},
    histChoques: {}
  };
  for (var k in estado.histVentanaCruda) copia.histVentanaCruda[k] = estado.histVentanaCruda[k];
  for (var c in estado.histChoques) copia.histChoques[c] = estado.histChoques[c];
  return copia;
}

function pfMoverEnHistograma_(hist, desde, hacia) {
  hist[desde] = (hist[desde] || 0) - 1;
  if (hist[desde] <= 0) delete hist[desde];
  hist[hacia] = (hist[hacia] || 0) + 1;
}

/** Copia superficial del mapa de bloques con un paralelo cambiado de sitio. */
function pfBloquesConMovimiento_(bloquesPorParalelo, paralelo, bloqueDesde, bloqueHasta) {
  var nuevos = {};
  for (var p in bloquesPorParalelo) nuevos[p] = bloquesPorParalelo[p];
  var lista = bloquesPorParalelo[paralelo] || [];
  var resultado = [], yaEsta = false;
  for (var i = 0; i < lista.length; i++) {
    if (lista[i] === bloqueDesde) continue;
    if (lista[i] === bloqueHasta) yaEsta = true;
    resultado.push(lista[i]);
  }
  if (!yaEsta) resultado.push(bloqueHasta);
  resultado.sort(function (a, b) { return a - b; });
  nuevos[paralelo] = resultado;
  return nuevos;
}

/**
 * Lo que no cambia entre destinos, calculado una sola vez por (paralelo, bloque
 * de origen): para cada inscrito, cuántas clases tiene en cada bloque, sus
 * ventanas por día y sus cifras actuales. Con eso, evaluar un destino es
 * restar un bloque y sumar otro, y recalcular solo los días tocados.
 */
function pfPrepararMovimiento_(contexto, paralelo, bloqueDesde) {
  var bpp = contexto.bloquesPorParalelo;
  var umbral = pfUmbralVentana_(contexto.config.ventanaIdeal);
  var afectados = contexto.indice[paralelo] || [];
  var alumnos = new Array(afectados.length);
  for (var i = 0; i < afectados.length; i++) {
    var paralelos = contexto.fotografia[afectados[i]] || [];
    var conteos = pfCeros_(PF_TOTAL_BLOQUES), fuera = 0;
    for (var j = 0; j < paralelos.length; j++) {
      var lista = bpp[paralelos[j]];
      if (!lista) continue;
      for (var k = 0; k < lista.length; k++) {
        var b = lista[k];
        if (b >= 0 && b < PF_TOTAL_BLOQUES) conteos[b]++; else fuera++;
      }
    }
    var choques = 0;
    for (var q = 0; q < PF_TOTAL_BLOQUES; q++) if (conteos[q] > 1) choques += conteos[q] - 1;
    var dias = [], cruda = 0;
    for (var d = 0; d < PF_TOTAL_DIAS; d++) {
      dias.push(pfVentanaDia_(conteos, d * PF_BLOQUES_POR_DIA));
      cruda += dias[d];
    }
    alumnos[i] = {
      conteos: conteos, dias: dias,
      antes: { choques: choques, ventanaCruda: cruda, ventana: pfPenalizarVentana_(cruda, umbral) }
    };
  }
  var actuales = bpp[paralelo] || [];
  return {
    paralelo: paralelo, desde: bloqueDesde, umbral: umbral, alumnos: alumnos,
    quitar: actuales.indexOf(bloqueDesde) !== -1, bloquesActuales: actuales
  };
}

/** Cifras de un inscrito si su paralelo pasa de `desde` a `hasta`, sin rearmar su horario. */
function pfMetricasTrasMover_(al, prep, hasta) {
  var desde = prep.desde, c = al.conteos;
  // Como pfBloquesConMovimiento_: primero se quita el origen, y el destino se
  // agrega si no queda ya (moverlo a su mismo bloque no cambia nada).
  var agregar = (hasta === desde || prep.bloquesActuales.indexOf(hasta) === -1) &&
    hasta >= 0 && hasta < PF_TOTAL_BLOQUES;
  var quitar = prep.quitar && desde >= 0 && desde < PF_TOTAL_BLOQUES;
  var choques = al.antes.choques;
  if (quitar) { if (c[desde] > 1) choques--; c[desde]--; }
  if (agregar) { if (c[hasta] >= 1) choques++; c[hasta]++; }

  var cruda = al.antes.ventanaCruda;
  var dDesde = quitar ? Math.floor(desde / PF_BLOQUES_POR_DIA) : -1;
  var dHasta = agregar ? Math.floor(hasta / PF_BLOQUES_POR_DIA) : -1;
  if (dDesde >= 0) cruda += pfVentanaDia_(c, dDesde * PF_BLOQUES_POR_DIA) - al.dias[dDesde];
  if (dHasta >= 0 && dHasta !== dDesde) cruda += pfVentanaDia_(c, dHasta * PF_BLOQUES_POR_DIA) - al.dias[dHasta];

  // Se deja todo como estaba para el destino siguiente.
  if (agregar) c[hasta]--;
  if (quitar) c[desde]++;
  return { choques: choques, ventanaCruda: cruda, ventana: pfPenalizarVentana_(cruda, prep.umbral) };
}

/**
 * Aplica un movimiento tocando solo a los afectados.
 * Devuelve el estado nuevo, cuántos alumnos cambiaron y el detalle para mostrar.
 */
function pfAplicarMovimiento_(estado, contexto, paralelo, bloqueDesde, bloqueHasta, opciones) {
  var reubicar = !!(opciones && opciones.reubicar);
  var fotografia = contexto.fotografia;
  var indice = contexto.indice;
  var cfg = contexto.config;
  var ventanaIdeal = cfg.ventanaIdeal;
  var bloquesViejos = contexto.bloquesPorParalelo;
  var bloquesNuevos = pfBloquesConMovimiento_(bloquesViejos, paralelo, bloqueDesde, bloqueHasta);

  var nuevo = pfClonarEstado_(estado);
  var afectados = indice[paralelo] || [];
  var prep = (opciones && opciones.prep && opciones.prep.paralelo === paralelo && opciones.prep.desde === bloqueDesde)
    ? opciones.prep : pfPrepararMovimiento_(contexto, paralelo, bloqueDesde);
  var cambiaron = 0, nuevosChoques = 0, peorVentana = 0;
  var dChoquesFijo = 0, dVentanaFijo = 0;
  // Lo que más importa: cuántos alumnos quedan con al menos un choque.
  var dAlumnosChoque = 0, dAlumnosChoqueFijo = 0;
  var reubicaciones = [], salen = 0;

  // Sin tope de alumnos por sala, que uno cambie de paralelo no altera los
  // choques ni las ventanas de nadie más: por eso sigue siendo exacto tocar
  // solo a los afectados. La ocupación se usa como desempate, igual que al
  // armar la fotografía, y se copia para no ensuciar el contexto.
  var ocupacion = null, rnd = null, cursoParalelos = null;
  if (reubicar) {
    var base = contexto.ocupacion || pfOcupacionDesdeFotografia_(fotografia);
    ocupacion = {};
    for (var p in base) ocupacion[p] = base[p];
    rnd = pfRandom_(cfg.semilla);
    cursoParalelos = contexto.catalogo.cursoParalelos;
  }
  // Muchos alumnos simulados tienen la misma combinación de asignaturas: la
  // nueva elección de paralelos se calcula una vez por combinación.
  var memo = {};

  for (var i = 0; i < afectados.length; i++) {
    var idx = afectados[i];
    var paralelos = fotografia[idx];
    var antes = prep.alumnos[i].antes;
    var despues = pfMetricasTrasMover_(prep.alumnos[i], prep, bloqueHasta);
    dChoquesFijo += despues.choques - antes.choques;
    dVentanaFijo += despues.ventanaCruda - antes.ventanaCruda;
    dAlumnosChoqueFijo += (despues.choques > 0 ? 1 : 0) - (antes.choques > 0 ? 1 : 0);

    var final = despues;
    // Solo vuelve a elegir quien quedó peor, y solo se queda con lo nuevo si le conviene.
    if (reubicar && (despues.choques > antes.choques || despues.ventana > antes.ventana)) {
      var cursos = [];
      for (var c = 0; c < paralelos.length; c++) cursos.push(pfCursoDesdeParalelo_(paralelos[c]));
      pfCambiarOcupacion_(ocupacion, paralelos, -1);
      var firma = cursos.slice().sort().join(",");
      var guardado = memo[firma];
      var otra, m;
      if (guardado) {
        otra = guardado.otra;
        m = guardado.m;
        pfCambiarOcupacion_(ocupacion, otra, 1);
      } else {
        otra = pfAsignarAlumno_(cursos, cursoParalelos, bloquesNuevos, ocupacion, cfg, rnd);
        m = pfMetricasAlumno_(otra, bloquesNuevos, ventanaIdeal);
        memo[firma] = { otra: otra, m: m };
      }
      if (m.choques < despues.choques || (m.choques === despues.choques && m.ventana < despues.ventana)) {
        final = m;
        reubicaciones.push({ alumno: idx, paralelos: otra });
        if (otra.indexOf(paralelo) === -1) salen++;
      } else {
        pfCambiarOcupacion_(ocupacion, otra, -1);
        pfCambiarOcupacion_(ocupacion, paralelos, 1);
      }
    }

    dAlumnosChoque += (final.choques > 0 ? 1 : 0) - (antes.choques > 0 ? 1 : 0);
    if (antes.ventana === final.ventana &&
        antes.ventanaCruda === final.ventanaCruda &&
        antes.choques === final.choques) continue;

    pfMoverEnHistograma_(nuevo.histVentanaCruda, antes.ventanaCruda, final.ventanaCruda);
    pfMoverEnHistograma_(nuevo.histChoques, antes.choques, final.choques);
    nuevo.totVentana += final.ventana - antes.ventana;
    nuevo.totVentanaCruda += final.ventanaCruda - antes.ventanaCruda;
    nuevo.totChoques += final.choques - antes.choques;
    if (final.choques > antes.choques) nuevosChoques += final.choques - antes.choques;
    if (final.ventanaCruda - antes.ventanaCruda > peorVentana) {
      peorVentana = final.ventanaCruda - antes.ventanaCruda;
    }
    cambiaron++;
  }

  return {
    estado: nuevo,
    bloquesPorParalelo: bloquesNuevos,
    reubicaciones: reubicaciones,
    resumen: {
      paralelo: paralelo,
      desde: pfEtiquetaBloque_(bloqueDesde),
      hacia: pfEtiquetaBloque_(bloqueHasta),
      idDesde: bloqueDesde,
      idHasta: bloqueHasta,
      alumnosEnParalelo: afectados.length,
      alumnosQueCambian: cambiaron,
      deltaChoques: nuevo.totChoques - estado.totChoques,
      deltaVentanaCruda: nuevo.totVentanaCruda - estado.totVentanaCruda,
      deltaAlumnosConChoque: dAlumnosChoque,
      deltaAlumnosConChoqueSinReubicar: dAlumnosChoqueFijo,
      deltaChoquesSinReubicar: dChoquesFijo,
      deltaVentanaCrudaSinReubicar: dVentanaFijo,
      reubicados: reubicaciones.length,
      salenDelParalelo: salen,
      choquesNuevos: nuevosChoques,
      peorEmpeoramientoVentana: peorVentana
    }
  };
}

/**
 * Para un paralelo, evalúa todos los bloques de destino posibles y los ordena.
 * Cada candidato cuesta lo que cuesta recalcular a los alumnos del paralelo,
 * así que 35 candidatos siguen siendo baratos.
 */
function pfSugerencias_(estado, contexto, paralelo, bloqueDesde, limite, opciones) {
  var sugerencias = [];
  var op = { reubicar: !!(opciones && opciones.reubicar), prep: pfPrepararMovimiento_(contexto, paralelo, bloqueDesde),
             profesorSupuesto: opciones && opciones.profesorSupuesto };
  var protegidos = pfIdsBloques_((contexto.config || {}).bloquesProtegidos);
  for (var destino = 0; destino < PF_TOTAL_BLOQUES; destino++) {
    if (destino === bloqueDesde) continue;
    var actuales = contexto.bloquesPorParalelo[paralelo] || [];
    var repetido = false;
    for (var i = 0; i < actuales.length; i++) if (actuales[i] === destino) repetido = true;
    if (repetido) continue;

    var r = pfAplicarMovimiento_(estado, contexto, paralelo, bloqueDesde, destino, op);
    r.resumen.conflictos = contexto.recursos
      ? pfConflictos_(contexto.recursos, paralelo, bloqueDesde, destino, opciones && opciones.profesorSupuesto)
      : [];
    if (protegidos[destino]) r.resumen.conflictos.push(pfEtiquetaBloque_(destino) + " es clave protegida de la Escuela");
    sugerencias.push(r.resumen);
  }
  // Lo imposible va al final por mucho que mejore la función objetivo: una
  // sugerencia que el profesor no puede tomar no es una sugerencia.
  sugerencias.sort(pfCompararSugerencias_);
  return sugerencias.slice(0, limite || 10);
}

/**
 * Orden de las sugerencias: primero las posibles (sin conflicto de profesor);
 * dentro de cada grupo, de menos a más choques (contados como alumnos con
 * choque: tres choques de un mismo alumno son un problema, no tres) y luego de
 * menos a más ventanas. La cantidad bruta de choques solo desempata al final.
 */
function pfCompararSugerencias_(a, b) {
  var ka = (a.conflictos || []).length ? 1 : 0, kb = (b.conflictos || []).length ? 1 : 0;
  if (ka !== kb) return ka - kb;
  if (a.deltaAlumnosConChoque !== b.deltaAlumnosConChoque) return a.deltaAlumnosConChoque - b.deltaAlumnosConChoque;
  if (a.deltaVentanaCruda !== b.deltaVentanaCruda) return a.deltaVentanaCruda - b.deltaVentanaCruda;
  return a.deltaChoques - b.deltaChoques;
}

/** Una sugerencia mejora el horario si deja menos alumnos con choque, o los mismos con menos choques. */
function pfSugerenciaMejora_(s) {
  return s.deltaAlumnosConChoque < 0 || (s.deltaAlumnosConChoque === 0 && s.deltaChoques < 0);
}

/**
 * Mejor destino para un paralelo, mirando cada uno de sus bloques como origen.
 * pfSugerencias_ mueve un solo bloque; un paralelo con cátedra el lunes y taller
 * el jueves tiene dos movimientos posibles y hay que probar ambos. Devuelve null
 * si ninguno mejora (pfSugerenciaMejora_) sin conflicto de profesor, o si el paralelo es externo.
 */
function pfMejorDestino_(estado, contexto, paralelo, opciones) {
  if (pfEsExterno_(paralelo)) return null;
  var bloques = contexto.bloquesPorParalelo[paralelo] || [];
  var mejor = null;
  for (var i = 0; i < bloques.length; i++) {
    var s = pfSugerencias_(estado, contexto, paralelo, bloques[i], 1, opciones);
    if (!s.length || s[0].conflictos.length || !pfSugerenciaMejora_(s[0])) continue;
    if (!mejor || pfCompararSugerencias_(s[0], mejor) < 0) mejor = s[0];
  }
  return mejor;
}

/**
 * Choques que ocurren en los bloques que ocupa este paralelo, entre sus propios
 * inscritos. Es la cifra que dice si vale la pena moverlo: 600 inscritos y cero
 * choques es un curso tranquilo; 48 inscritos y 47 choques es un incendio.
 */
function pfChoquesDelParalelo_(contexto, paralelo) {
  var bloquesP = contexto.bloquesPorParalelo[paralelo] || [];
  var esDelParalelo = {};
  for (var i = 0; i < bloquesP.length; i++) esDelParalelo[bloquesP[i]] = true;

  var afectados = contexto.indice[paralelo] || [];
  var choques = 0, alumnos = 0;

  for (var a = 0; a < afectados.length; a++) {
    var bloques = pfBloquesDeAlumno_(contexto.fotografia[afectados[a]], contexto.bloquesPorParalelo);
    var conteo = {};
    for (var b = 0; b < bloques.length; b++) conteo[bloques[b]] = (conteo[bloques[b]] || 0) + 1;
    var suyos = 0;
    for (var k in conteo) {
      if (esDelParalelo[k] && conteo[k] > 1) suyos += conteo[k] - 1;
    }
    if (suyos > 0) { choques += suyos; alumnos++; }
  }
  return { choques: choques, alumnos: alumnos };
}

/**
 * Con qué choca este paralelo: pares (otro paralelo, bloque) ordenados por
 * cuántos de sus inscritos los tienen a la vez. La suma de todos los pares es
 * exactamente pfChoquesDelParalelo_().choques: un alumno con tres cursos en el
 * mismo bloque aporta dos choques y dos pares.
 */
function pfConflictosDelParalelo_(contexto, paralelo, limite) {
  var bloquesP = contexto.bloquesPorParalelo[paralelo] || [];
  var esDelParalelo = {};
  for (var i = 0; i < bloquesP.length; i++) esDelParalelo[bloquesP[i]] = true;

  var afectados = contexto.indice[paralelo] || [];
  var pares = {}, total = 0;
  for (var a = 0; a < afectados.length; a++) {
    var suyos = contexto.fotografia[afectados[a]] || [];
    for (var j = 0; j < suyos.length; j++) {
      var otro = suyos[j];
      if (otro === paralelo) continue;
      var bo = contexto.bloquesPorParalelo[otro] || [];
      for (var k = 0; k < bo.length; k++) {
        if (!esDelParalelo[bo[k]]) continue;
        var clave = otro + "|" + bo[k];
        pares[clave] = (pares[clave] || 0) + 1;
        total++;
      }
    }
  }

  var filas = [];
  for (var c in pares) {
    var partes = c.split("|");
    filas.push({ con: partes[0], idBloque: Number(partes[1]), alumnos: pares[c] });
  }
  filas.sort(function (x, y) {
    if (y.alumnos !== x.alumnos) return y.alumnos - x.alumnos;
    return x.con < y.con ? -1 : (x.con > y.con ? 1 : x.idBloque - y.idBloque);
  });
  filas = filas.slice(0, limite || 8);
  for (var f = 0; f < filas.length; f++) {
    filas[f].bloque = pfEtiquetaBloque_(filas[f].idBloque);
    filas[f].externo = pfEsExterno_(filas[f].con);
  }
  return { filas: filas, total: total };
}

/**
 * Choques de un paralelo separados por bloque: { idBloque: { choques, alumnos } }.
 * Un alumno cuenta en cada bloque donde choca. Es lo que se muestra al pinchar
 * una celda, porque mover esa celda solo arregla (o empeora) su propio bloque.
 */
function pfChoquesPorBloque_(contexto, paralelo) {
  var bloquesP = contexto.bloquesPorParalelo[paralelo] || [];
  var salida = {};
  for (var i = 0; i < bloquesP.length; i++) salida[bloquesP[i]] = { choques: 0, alumnos: 0 };
  var afectados = contexto.indice[paralelo] || [];
  for (var a = 0; a < afectados.length; a++) {
    var bloques = pfBloquesDeAlumno_(contexto.fotografia[afectados[a]], contexto.bloquesPorParalelo);
    var conteo = {};
    for (var b = 0; b < bloques.length; b++) conteo[bloques[b]] = (conteo[bloques[b]] || 0) + 1;
    for (var k = 0; k < bloquesP.length; k++) {
      var n = conteo[bloquesP[k]] || 0;
      if (n > 1) { salida[bloquesP[k]].choques += n - 1; salida[bloquesP[k]].alumnos++; }
    }
  }
  return salida;
}

/**
 * Tabla de choques de UN bloque del paralelo. Cada fila dice además si ese mismo
 * curso choca también en otros bloques del paralelo: en ese caso, mover solo
 * este bloque no resuelve el choque con ese ramo.
 */
function pfConflictosDelBloque_(contexto, paralelo, idBloque, limite) {
  var todos = pfConflictosDelParalelo_(contexto, paralelo, 100000);
  var otros = {};
  for (var i = 0; i < todos.filas.length; i++) {
    var f = todos.filas[i];
    if (f.idBloque === idBloque) continue;
    if (!otros[f.con]) otros[f.con] = [];
    otros[f.con].push({ bloque: f.bloque, idBloque: f.idBloque, alumnos: f.alumnos });
  }
  var filas = [], total = 0;
  for (var j = 0; j < todos.filas.length; j++) {
    var g = todos.filas[j];
    if (g.idBloque !== idBloque) continue;
    total += g.alumnos;
    filas.push({ con: g.con, bloque: g.bloque, idBloque: g.idBloque, alumnos: g.alumnos,
                 externo: g.externo, tambienEn: otros[g.con] || [] });
  }
  return { filas: filas.slice(0, limite || 8), total: total };
}

/**
 * Todos los bloques de un paralelo, en orden de día y hora: actividad, salas y
 * cuántos alumnos chocan en cada uno. Un bloque en dos salas (laboratorio
 * dividido) va en una sola fila con las dos salas.
 */
var PF_NOMBRE_ACTIVIDAD = { CATEDRA: "Cátedra", AYUDANTIA: "Ayudantía", TALLER: "Taller", LABORATORIO: "Laboratorio" };

function pfBloquesDelParalelo_(contexto, paralelo, bloqueActual, porBloque) {
  var entradas = (contexto.catalogo && contexto.catalogo.entradas) || [];
  var porId = {};
  for (var i = 0; i < entradas.length; i++) {
    var it = entradas[i];
    if (it.paralelo !== paralelo || it.replica) continue;
    var b = porId[it.bloque];
    if (!b) {
      b = porId[it.bloque] = { idBloque: it.bloque, bloque: pfEtiquetaBloque_(it.bloque), actividades: [], salas: [],
                               actual: it.bloque === bloqueActual,
                               alumnosConChoque: ((porBloque || {})[it.bloque] || {}).alumnos || 0 };
    }
    var act = PF_NOMBRE_ACTIVIDAD[it.actividad] || (it.actividad ? it.actividad.charAt(0) + it.actividad.slice(1).toLowerCase() : "");
    if (act && b.actividades.indexOf(act) === -1) b.actividades.push(act);
    if (it.sala && b.salas.indexOf(it.sala) === -1) b.salas.push(it.sala);
  }
  var lista = [];
  for (var k in porId) lista.push(porId[k]);
  lista.sort(function (x, y) { return x.idBloque - y.idBloque; });
  return lista;
}

/**
 * Por qué los alumnos de una asignatura se reparten como se reparten entre sus
 * paralelos. La simulación pone a cada alumno en el paralelo donde choca menos:
 * para cada paralelo se cuenta cuántos de TODOS los alumnos de la asignatura
 * tendrían choque si estuvieran ahí, con sus otros ramos como están, y con qué.
 * null si la asignatura tiene un solo paralelo.
 */
function pfPorQueReparto_(contexto, curso) {
  var paralelos = ((contexto.catalogo.cursoParalelos || {})[curso] || []).slice().sort();
  if (paralelos.length < 2) return null;
  var bpp = contexto.bloquesPorParalelo, vistos = {}, alumnos = [];
  for (var i = 0; i < paralelos.length; i++) {
    var l = contexto.indice[paralelos[i]] || [];
    for (var j = 0; j < l.length; j++) if (!vistos[l[j]]) { vistos[l[j]] = true; alumnos.push(l[j]); }
  }
  var filas = paralelos.map(function (q) {
    return { paralelo: q, numero: q.slice(-2).replace(/^0/, ""), alumnos: (contexto.indice[q] || []).length,
             chocarian: 0, leConviene: 0, sumaVentanas: 0, causas: {} };
  });
  var relacionados = {};
  paralelos.forEach(function (q) { relacionados[q] = true; });
  for (var a = 0; a < alumnos.length; a++) {
    // Los otros ramos del alumno, por bloque.
    var otros = {}, bloquesOtros = [], suyos = contexto.fotografia[alumnos[a]] || [];
    for (var k = 0; k < suyos.length; k++) {
      if (pfCursoDesdeParalelo_(suyos[k]) === curso) continue;
      relacionados[suyos[k]] = true;
      var bl = bpp[suyos[k]] || [];
      for (var m = 0; m < bl.length; m++) { (otros[bl[m]] = otros[bl[m]] || []).push(suyos[k]); bloquesOtros.push(bl[m]); }
    }
    var choques = [], ventanas = [];
    for (var f = 0; f < filas.length; f++) {
      var bq = bpp[filas[f].paralelo] || [], nChoques = 0, conQuien = {};
      for (var n = 0; n < bq.length; n++) {
        var ahi = otros[bq[n]];
        if (!ahi) continue;
        nChoques += ahi.length;
        for (var o = 0; o < ahi.length; o++) (conQuien[ahi[o]] = conQuien[ahi[o]] || {})[bq[n]] = true;
      }
      if (nChoques) filas[f].chocarian++;
      // Cada alumno cuenta una vez por curso con el que chocaría, aunque sea en varios bloques.
      for (var otro in conQuien) {
        var c = filas[f].causas[otro] || (filas[f].causas[otro] = { alumnos: 0, bloques: {} });
        c.alumnos++;
        for (var b in conQuien[otro]) c.bloques[b] = true;
      }
      var v = pfVentanaCruda_(bloquesOtros.concat(bq));
      choques.push(nChoques); ventanas.push(v);
      filas[f].sumaVentanas += v;
    }
    // Como la simulación: primero menos choques; entre esos, menos ventanas. Un empate se reparte.
    var minC = Math.min.apply(null, choques), minV = Infinity, empatados = [];
    for (var g = 0; g < filas.length; g++) if (choques[g] === minC && ventanas[g] < minV) minV = ventanas[g];
    for (var h = 0; h < filas.length; h++) if (choques[h] === minC && ventanas[h] === minV) empatados.push(h);
    for (var e = 0; e < empatados.length; e++) filas[empatados[e]].leConviene += 1 / empatados.length;
  }
  filas.forEach(function (fl) {
    var lista = [];
    for (var otro in fl.causas) {
      var bs = Object.keys(fl.causas[otro].bloques).map(Number).sort(function (x, y) { return x - y; });
      lista.push({ con: otro, alumnos: fl.causas[otro].alumnos, bloques: bs.map(pfEtiquetaBloque_) });
    }
    lista.sort(function (x, y) { return y.alumnos - x.alumnos || (x.con < y.con ? -1 : 1); });
    fl.causas = lista.slice(0, 3);
    fl.ventanas = alumnos.length ? fl.sumaVentanas / alumnos.length : 0;
    delete fl.sumaVentanas;
  });
  var porc = filas.map(function (fl) { return alumnos.length ? 100 * fl.chocarian / alumnos.length : 0; });
  // Qué de lo que influye en este reparto cambió de bloque desde la fotografía.
  var todos = pfCambiosDesdeFoto_(contexto.bloquesFoto, bpp);
  var cambios = todos === null ? null : todos.filter(function (c) { return relacionados[c.paralelo]; });
  return {
    curso: curso, total: alumnos.length, filas: filas, cambiosDesdeFoto: cambios,
    // Si chocarían más o menos lo mismo en todos, los choques no explican el reparto.
    explicaChoques: Math.max.apply(null, porc) - Math.min.apply(null, porc) >= 5
  };
}

/**
 * Paralelos cuyo horario cambió desde que se generó la fotografía (los alumnos
 * esperados todavía reflejan el horario de entonces). null si la fotografía no
 * guarda con qué horario se generó (versiones anteriores).
 */
function pfCambiosDesdeFoto_(bloquesFoto, bloquesAhora) {
  if (!bloquesFoto) return null;
  var cambios = [];
  for (var p in bloquesAhora) {
    var antes = (bloquesFoto[p] || []).slice().sort(function (a, b) { return a - b; });
    var ahora = (bloquesAhora[p] || []).slice().sort(function (a, b) { return a - b; });
    if (antes.join(",") === ahora.join(",")) continue;
    // Solo lo que cambió: los bloques que dejó y los que tomó.
    var dejo = antes.filter(function (b) { return ahora.indexOf(b) === -1; });
    var tomo = ahora.filter(function (b) { return antes.indexOf(b) === -1; });
    cambios.push({ paralelo: p, antes: dejo.map(pfEtiquetaBloque_), ahora: tomo.map(pfEtiquetaBloque_) });
  }
  cambios.sort(function (a, b) { return a.paralelo < b.paralelo ? -1 : 1; });
  return cambios;
}

/**
 * Una frase que explica el reparto de un paralelo dentro de su asignatura: si
 * tiene pocos o muchos alumnos y por qué (choques, ventanas o un horario que
 * cambió desde la fotografía). R = réplicas, para las cifras por semestre.
 */
function pfDiagnosticoReparto_(rep, paralelo, R, busquedaLocal) {
  if (!rep || !rep.filas.length) return "";
  R = R || 1;
  var f = rep.filas.filter(function (x) { return x.paralelo === paralelo; })[0];
  if (!f) return "";
  var total = rep.total || 1, promedio = total / rep.filas.length;
  var pct = function (x) { return Math.round(100 * x.chocarian / total); };
  var minPct = Math.min.apply(null, rep.filas.map(pct));
  var lleno = rep.filas.slice().sort(function (a, b) { return b.alumnos - a.alumnos; })[0];
  var causas = function (x) {
    return x.causas.slice(0, 2).map(function (c) { return c.con + " (" + c.bloques.join(", ") + ")"; }).join(" y ");
  };
  var nombre = "-" + f.numero, base = "los alumnos de " + rep.curso;
  var cambios = (rep.cambiosDesdeFoto || []).length;
  if (f.alumnos < 0.8 * promedio) {
    var inicio = nombre + " tiene pocos alumnos (" + pfFmt_(f.alumnos / R) + "; el promedio de la asignatura es " + pfFmt_(promedio / R) + "). ";
    // Por choques solo si choca claramente más que el paralelo que se llenó: si el lleno choca
    // igual o más, los choques no explican que este quede vacío.
    if (lleno !== f && pct(f) >= pct(lleno) + 5) {
      return inicio + "Es por choques: le chocaría al " + pct(f) + "% de " + base +
        (f.causas.length ? ", sobre todo con " + causas(f) : "") + "; a -" + lleno.numero + ", el más lleno, solo al " + pct(lleno) + "%.";
    }
    if (busquedaLocal) {
      var noChoques = "No es por choques: le chocaría al " + pct(f) + "% de " + base + ", y a -" + lleno.numero + ", el más lleno, al " + pct(lleno) + "%. ";
      if (f.ventanas > lleno.ventanas + 0.05) {
        return inicio + noChoques + "Con la mejora local, cada alumno va al paralelo que le deja menos ventanas: aquí tendrían " +
          pfFmt_(f.ventanas) + " en promedio; en -" + lleno.numero + ", " + pfFmt_(lleno.ventanas) + ".";
      }
      return inicio + noChoques + "Tampoco lo explican las ventanas (" + pfFmt_(f.ventanas) + " aquí, " + pfFmt_(lleno.ventanas) +
        " en -" + lleno.numero + "): la mejora local cambia a los alumnos de a uno y, una vez concentrados en -" + lleno.numero +
        ", ninguno gana moviéndose solo. Sin mejora local los paralelos quedan parejos.";
    }
    return inicio + "No lo explican los choques ni las ventanas: " +
      (cambios ? "el horario cambió desde que se generó la fotografía (" + cambios + (cambios === 1 ? " paralelo movido" : " paralelos movidos") + "). Regénerala para recalcular el reparto."
               : "sin mejora local los alumnos se reparten parejo, así que probablemente el horario cambió desde la fotografía. Regénerala para recalcular el reparto.");
  }
  if (f.alumnos > 1.2 * promedio) {
    var inicio2 = nombre + " tiene más alumnos que el promedio (" + pfFmt_(f.alumnos / R) + " contra " + pfFmt_(promedio / R) + "). ";
    var otros = rep.filas.filter(function (x) { return x !== f; });
    var otrosPct = Math.min.apply(null, otros.map(pct));
    if (otrosPct >= pct(f) + 5) {
      return inicio2 + "Es por choques: en los otros paralelos chocarían más (al menos el " + otrosPct + "% de " + base +
        ", contra el " + pct(f) + "% aquí).";
    }
    if (busquedaLocal) {
      return inicio2 + "Con la mejora local, los alumnos lo prefieren porque les deja menos ventanas: " + pfFmt_(f.ventanas) + " en promedio.";
    }
    return inicio2 + (cambios ? "El horario cambió desde que se generó la fotografía: regénerala para recalcular el reparto." : "");
  }
  return nombre + " tiene un reparto parejo con los demás paralelos de " + rep.curso + ".";
}

/**
 * ¿Se pueden tomar juntas estas asignaturas? Recorre las combinaciones de un
 * paralelo por asignatura (con poda) y cuenta las que no tienen choques, guarda
 * las mejores (menos choques, luego menos ventanas), y si no hay ninguna sin
 * choques dice lo mínimo posible, qué pares chocan siempre y sin qué asignatura
 * sí se podría. Pura: solo usa los bloques del catálogo.
 *
 * opciones: { mejores: 5, limiteNodos: 2e6 }
 */
function pfCombinaciones_(catalogo, asignaturas, opciones) {
  opciones = opciones || {};
  var K = opciones.mejores || 5, LIMITE = opciones.limiteNodos || 2000000;
  var bpp = catalogo.bloquesPorParalelo;
  var lista = asignaturas.filter(function (a) { return (catalogo.cursoParalelos[a] || []).length; })
    .map(function (a) { return { a: a, ps: catalogo.cursoParalelos[a].slice().sort() }; })
    .sort(function (x, y) { return x.ps.length - y.ps.length || (x.a < y.a ? -1 : 1); });
  var sinParalelos = asignaturas.filter(function (a) { return !(catalogo.cursoParalelos[a] || []).length; });
  var total = 1;
  lista.forEach(function (x) { total *= x.ps.length; });

  // Búsqueda: con tope de choques (0 = solo sin choques). Devuelve cuántas hojas cumplen y las mejores.
  function buscar(items, tope, contarHasta) {
    var conteo = pfCeros_(PF_TOTAL_BLOQUES), elegidos = [], mejores = [], n = 0, nodos = 0, cortado = false, minimo = Infinity;
    function agregarMejor(choques) {
      var bloques = [];
      for (var b = 0; b < PF_TOTAL_BLOQUES; b++) for (var r = 0; r < conteo[b]; r++) bloques.push(b);
      var cand = { paralelos: elegidos.slice(), choques: choques, ventanas: pfVentanaCruda_(bloques) };
      mejores.push(cand);
      mejores.sort(function (x, y) { return x.choques - y.choques || x.ventanas - y.ventanas; });
      if (mejores.length > K) mejores.pop();
    }
    function rec(i, choques) {
      if (cortado) return;
      if (++nodos > LIMITE) { cortado = true; return; }
      if (i === items.length) {
        if (choques < minimo) minimo = choques;
        if (choques <= tope) { n++; agregarMejor(choques); }
        return;
      }
      var ps = items[i].ps;
      for (var j = 0; j < ps.length; j++) {
        var bl = bpp[ps[j]] || [], nuevos = 0;
        for (var k = 0; k < bl.length; k++) { if (conteo[bl[k]] > 0) nuevos++; conteo[bl[k]]++; }
        if (choques + nuevos <= tope) {
          elegidos.push(ps[j]);
          rec(i + 1, choques + nuevos);
          elegidos.pop();
        }
        for (var m = 0; m < bl.length; m++) conteo[bl[m]]--;
        if (contarHasta && n >= contarHasta) return;
      }
    }
    rec(0, 0);
    return { cuantas: n, mejores: mejores, cortado: cortado, minimo: minimo };
  }

  var r = { asignaturas: lista.map(function (x) { return x.a; }), sinParalelos: sinParalelos, total: total };
  if (lista.length < 2) { r.sinChoque = total; r.mejores = []; r.minChoques = 0; return r; }

  var libre = buscar(lista, 0, 0);
  r.sinChoque = libre.cuantas;
  r.cortado = libre.cortado;
  if (libre.cuantas > 0) { r.minChoques = 0; r.mejores = libre.mejores; return r; }

  // Ninguna sin choques: lo mínimo posible, subiendo el tope de a uno.
  var tope = 1, otra = null;
  while (tope <= 20) {
    otra = buscar(lista, tope, 0);
    if (otra.cuantas > 0 || otra.cortado) break;
    tope++;
  }
  r.minChoques = otra && otra.cuantas ? tope : null;
  r.conMinimo = otra ? otra.cuantas : 0;
  r.mejores = otra ? otra.mejores : [];
  r.cortado = r.cortado || (otra && otra.cortado);

  // Pares que chocan con cualquier paralelo.
  r.siempreChocan = [];
  for (var i = 0; i < lista.length; i++) {
    for (var j = i + 1; j < lista.length; j++) {
      var siempre = true;
      for (var a = 0; a < lista[i].ps.length && siempre; a++) {
        for (var b = 0; b < lista[j].ps.length && siempre; b++) {
          var ba = bpp[lista[i].ps[a]] || [], bb = bpp[lista[j].ps[b]] || [], cruza = false;
          for (var x = 0; x < ba.length && !cruza; x++) if (bb.indexOf(ba[x]) !== -1) cruza = true;
          if (!cruza) siempre = false;
        }
      }
      if (siempre) r.siempreChocan.push({ a: lista[i].a, b: lista[j].a });
    }
  }
  // Sin qué asignatura sí se podría.
  r.sinEstaSePuede = [];
  for (var q = 0; q < lista.length; q++) {
    var resto = lista.filter(function (_, k) { return k !== q; });
    var s = buscar(resto, 0, 1);
    if (s.cuantas > 0) r.sinEstaSePuede.push(lista[q].a);
  }
  return r;
}

/**
 * Horas que tiene cada paralelo en la grilla (por tipo de clase, 2 horas por
 * bloque; un bloque en dos salas o con su réplica cuenta una vez) contra las que
 * pide MALLAS. Incluye los paralelos de la hoja de cursos que no tienen ninguna
 * clase. Devuelve solo los que no calzan, ordenados.
 *   [{ paralelo, curso, sinHorario, tipos: [{ tipo, tiene, debe }], faltan, sobran, impar, otras }]
 */
var PF_TIPOS_HORAS = ["CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"];

function pfHorasDelParalelo_(catalogo, paralelo) {
  var porTipo = {};
  catalogo.entradas.forEach(function (e) {
    if (e.paralelo !== paralelo || e.replica) return;
    var t = e.actividad || "(sin actividad)";
    (porTipo[t] = porTipo[t] || {})[e.bloque] = true;
  });
  var horas = {};
  for (var t in porTipo) horas[t] = 2 * Object.keys(porTipo[t]).length;
  return horas;
}

function pfComparaHoras_(tiene, debe) {
  var tipos = [], faltan = 0, sobran = 0, otras = [];
  PF_TIPOS_HORAS.forEach(function (t) {
    var a = tiene[t] || 0, b = (debe || {})[t] || 0;
    if (a || b) tipos.push({ tipo: t, tiene: a, debe: b });
    if (a < b) faltan += b - a;
    if (a > b) sobran += a - b;
  });
  for (var t in tiene) if (PF_TIPOS_HORAS.indexOf(t) === -1) { otras.push(t); sobran += tiene[t]; }
  // Horas impares (1 h de ayudantía + 1 h de taller): no se reparten en bloques de 2; si el total calza, solo se avisa.
  var totalTiene = 0, totalDebe = 0, impar = false;
  for (var x in tiene) totalTiene += tiene[x];
  PF_TIPOS_HORAS.forEach(function (t) { var b = (debe || {})[t] || 0; totalDebe += b; if (b % 2) impar = true; });
  return { tipos: tipos, faltan: faltan, sobran: sobran, otras: otras, impar: impar && totalTiene === totalDebe };
}

function pfRevisarHoras_(catalogo, horasMallas, paralelosCursos) {
  var salida = [];
  var revisar = catalogo.paralelos.slice();
  (paralelosCursos || []).forEach(function (p) {
    if (catalogo.bloquesPorParalelo[p] || revisar.indexOf(p) !== -1) return;
    if ((catalogo.setAsignaturas || {})[pfCursoDesdeParalelo_(p)]) revisar.push(p);
  });
  revisar.forEach(function (p) {
    var curso = pfCursoDesdeParalelo_(p), debe = horasMallas[curso];
    if (!debe) return;
    var c = pfComparaHoras_(pfHorasDelParalelo_(catalogo, p), debe);
    if (!c.faltan && !c.sobran) return;
    c.paralelo = p; c.curso = curso; c.sinHorario = !catalogo.bloquesPorParalelo[p];
    salida.push(c);
  });
  salida.sort(function (a, b) { return (a.impar - b.impar) || (b.faltan + b.sobran) - (a.faltan + a.sobran) || (a.paralelo < b.paralelo ? -1 : 1); });
  return salida;
}

/** "cátedra 4/4 · ayudantía 0/2": horas que tiene / que pide la malla. */
function pfTextoHoras_(c) {
  return c.tipos.map(function (t) { return t.tipo.toLowerCase().replace("catedra", "cátedra").replace("ayudantia", "ayudantía") + " " + t.tiene + "/" + t.debe; })
    .concat(c.otras.map(function (o) { return o.toLowerCase() + " (no está en la malla)"; })).join(" · ");
}

/** Contexto que usan todas las funciones de arriba. Se arma una vez por sesión. */
function pfContexto_(catalogo, fotografia, config, recursos) {
  return {
    catalogo: catalogo,
    fotografia: fotografia,
    indice: pfIndiceInverso_(fotografia),
    ocupacion: pfOcupacionDesdeFotografia_(fotografia),
    bloquesPorParalelo: catalogo.bloquesPorParalelo,
    recursos: recursos || null,
    config: config || pfConfigPorDefecto()
  };
}

// ======================================================================
// PF_Marcas.gs
// ======================================================================

/**
 * PF_Marcas.gs — pinta en HorariosYSalas los paralelos con choques.
 *
 * Es reversible de verdad: antes de pintar guarda los colores y las notas que
 * había en una hoja oculta, y "Quitar marcas" los devuelve exactos. No toca el
 * contenido de ninguna celda, solo formato y notas.
 *
 * La severidad se mide por proporción de alumnos afectados, no por choques
 * absolutos. Si no, los cursos de servicio se llevarían siempre todo el rojo por
 * el solo hecho de ser gigantes.
 */

var PF_HOJA_MARCAS = "_MarcasPrevias";
var PF_COLOR_ALTO = "#f4a9a9";
var PF_COLOR_MEDIO = "#f8d7a3";
var PF_COLOR_BAJO = "#fbf1c7";

function pfColorPorSeveridad_(alumnosConChoque, inscritos) {
  if (!inscritos || !alumnosConChoque) return null;
  var proporcion = alumnosConChoque / inscritos;
  if (proporcion >= 0.5) return PF_COLOR_ALTO;
  if (proporcion >= 0.2) return PF_COLOR_MEDIO;
  return PF_COLOR_BAJO;
}

function pfRangoGrilla_(hoja, datosHorario) {
  return hoja.getRange(1, 1, datosHorario.length, (datosHorario[1] || []).length);
}

/** Recorta o rellena una matriz a filas x columnas. Rellena con `relleno`. */
function pfAjustarMatriz_(matriz, filas, columnas, relleno) {
  var salida = [];
  for (var i = 0; i < filas; i++) {
    var fila = matriz[i] || [];
    var nueva = [];
    for (var j = 0; j < columnas; j++) nueva.push(j < fila.length ? fila[j] : relleno);
    salida.push(nueva);
  }
  return salida;
}

/** Sugerir cuesta caro: solo para las marcas serias, y nunca pasado este tiempo. */
var PF_SEGUNDOS_MAX_SUGERENCIAS = 240;

function pfGuardarFormatoPrevio_(colores, notas) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var hoja = ss.getSheetByName(PF_HOJA_MARCAS);
  if (!hoja) {
    hoja = ss.insertSheet(PF_HOJA_MARCAS);
    hoja.hideSheet();
  }
  pfOlvidarHojas_();
  hoja.clear();
  var filas = [];
  for (var i = 0; i < colores.length; i++) {
    filas.push([JSON.stringify(colores[i]), JSON.stringify(notas[i])]);
  }
  hoja.getRange(1, 1, filas.length, 2).setValues(filas);
  return filas.length;
}

function pfLeerFormatoPrevio_() {
  var hoja = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(PF_HOJA_MARCAS);
  if (!hoja || hoja.getLastRow() < 1) return null;
  var valores = hoja.getRange(1, 1, hoja.getLastRow(), 2).getValues();
  var colores = [], notas = [];
  for (var i = 0; i < valores.length; i++) {
    colores.push(JSON.parse(valores[i][0]));
    notas.push(JSON.parse(valores[i][1]));
  }
  return { colores: colores, notas: notas };
}

/**
 * Marca cada paralelo que tenga choques en sus bloques, con el detalle en la nota
 * y el mejor destino posible que encontró el ranking.
 */
function pfMarcarChoques() {
  pfEmpezar_();
  PF_MEMO.listasFrescas = true;
  // Si la fotografía quedó vieja se regenera aquí, preguntando las réplicas.
  var cfg0 = pfLeerConfig_();
  var datos0 = pfHoja_(cfg0.hojaHorarios).getDataRange().getValues();
  var catalogo0 = pfConstruirCatalogo_(datos0, cfg0);
  var revision0 = pfRevisarFotografia_(cfg0, catalogo0, false);
  var opcionesCtx = { catalogo: catalogo0, revisado: revision0.alDia };
  if (!revision0.alDia) {
    var eleccion0 = pfPreguntarRegeneracionUi_(cfg0, revision0.motivo);
    if (eleccion0 === null) return;
    cfg0 = pfFijarMejoraLocal_(cfg0, eleccion0.busquedaLocal);
    opcionesCtx.autoRegenerar = true;
    opcionesCtx.replicas = eleccion0.replicas;
  }
  var ctx = pfContextoDesdeHorario_(cfg0, datos0, opcionesCtx);
  var cfg = ctx.config;
  var R = ctx.replicas || 1;
  var hoja = pfHoja_(cfg.hojaHorarios);
  var datosHorario = hoja.getDataRange().getValues();
  var rango = pfRangoGrilla_(hoja, datosHorario);

  var colores = rango.getBackgrounds();
  var notas = rango.getNotes();

  if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(PF_HOJA_MARCAS)) {
    pfGuardarFormatoPrevio_(colores, notas);
  }

  // Cada celda es un bloque: se colorea según los choques de ESE bloque, y su
  // mejor destino es para mover ese bloque.
  var porParalelo = {}, porCelda = {};
  var marcadas = {}, celdas = 0, sinSugerir = 0, sinProfesor = {};
  var entradas = ctx.catalogo.entradas || [];
  var inicio = new Date().getTime();
  var opMejor = { reubicar: !!cfg.reubicarAfectados };

  for (var e = 0; e < entradas.length; e++) {
    var it = entradas[e];
    if (!porParalelo[it.paralelo]) {
      porParalelo[it.paralelo] = {
        bloques: pfChoquesPorBloque_(ctx, it.paralelo),
        inscritos: (ctx.indice[it.paralelo] || []).length,
        prof: pfProfesorDelParalelo_(ctx.recursos, it.paralelo),
        externo: pfEsExterno_(it.paralelo)
      };
    }
    var p = porParalelo[it.paralelo];
    var clave = it.paralelo + "|" + it.bloque;
    if (!porCelda[clave]) {
      var propios = p.bloques[it.bloque] || { choques: 0, alumnos: 0 };
      var color = pfColorPorSeveridad_(propios.alumnos, p.inscritos);
      var mejor = null, agotado = false, principal = null;
      if (propios.choques > 0) {
        marcadas[it.paralelo] = true;
        if (p.prof.sinProfesor) sinProfesor[it.paralelo] = true;
        principal = pfConflictosDelBloque_(ctx, it.paralelo, it.bloque, 1).filas[0] || null;
        // El ranking de destinos se reserva para las marcas que piden acción y
        // se corta si el reloj apremia.
        var serio = color === PF_COLOR_ALTO || color === PF_COLOR_MEDIO;
        var quedaTiempo = (new Date().getTime() - inicio) / 1000 < PF_SEGUNDOS_MAX_SUGERENCIAS;
        if (serio && quedaTiempo && !p.externo) {
          var s = pfSugerencias_(ctx.estado, ctx, it.paralelo, it.bloque, 1, opMejor);
          if (s.length && !s[0].conflictos.length && pfSugerenciaMejora_(s[0])) mejor = s[0];
        } else if (serio && !p.externo) {
          agotado = true; sinSugerir++;
        }
      }
      porCelda[clave] = { propios: propios, color: color, mejor: mejor, agotado: agotado, principal: principal };
    }
    var r = porCelda[clave];
    if (!r.color) continue;

    colores[it.fila][it.columna] = r.color;
    var nota = it.paralelo + ", " + pfEtiquetaBloque_(it.bloque) + ": " + pfFmt_(r.propios.alumnos / R) + " de " +
      pfFmt_(p.inscritos / R) + " alumnos con choque en este bloque (" + pfFmt_(r.propios.choques / R) +
      " choques), por semestre.";
    if (r.principal) {
      nota += "\nChoca sobre todo con " + r.principal.con + " (" + pfFmt_(r.principal.alumnos / R) + " alumnos).";
      if (r.principal.tambienEn.length) {
        nota += "\nOjo: " + r.principal.con + " también choca en " +
          r.principal.tambienEn.map(function (t) { return t.bloque; }).join(", ") +
          ", así que mover solo este bloque no resuelve ese choque.";
      }
    }
    if (p.externo) {
      nota += "\nCurso de servicio: su bloque lo fija otra unidad, no se sugiere moverlo.";
    } else if (r.mejor) {
      nota += "\nMejor destino para este bloque: " + r.mejor.hacia +
        " (" + pfFmt_(r.mejor.deltaAlumnosConChoque / R) + " alumnos con choque, " +
        pfFmt_(r.mejor.deltaVentanaCruda / R) + " ventanas por semestre" +
        (r.mejor.reubicados ? ", reubicando a " + pfFmt_(r.mejor.reubicados / R) + " alumnos" : "") + ").";
      if (p.prof.sinProfesor) nota += "\nSin profesor asignado: no se validó su disponibilidad.";
    } else if (r.agotado) {
      nota += "\nNo alcanzó el tiempo para buscar destino; usa el panel sobre esta celda.";
    }
    notas[it.fila][it.columna] = nota;
    celdas++;
  }
  var marcados = Object.keys(marcadas).length;
  var nSinProfesor = Object.keys(sinProfesor).length;

  rango.setBackgrounds(colores);
  rango.setNotes(notas);

  var mensaje = "Marcados " + marcados + " paralelos con choques, en " + celdas + " celdas " +
    "(cada celda según los choques de su propio bloque).\n\n" +
    "Rojo: la mitad o más de sus alumnos con choque.\n" +
    "Naranjo: entre un quinto y la mitad.\n" +
    "Amarillo: menos de un quinto.\n\n" +
    "Las cifras de las notas son por semestre (promedio de " + R + " réplicas). " +
    "Pasa el cursor por una celda para ver el detalle. " +
    "Para dejar todo como estaba: Panel de horario > Quitar marcas.";
  if (nSinProfesor) {
    mensaje += "\n\nAtención: " + nSinProfesor + " de esos paralelos no tienen profesor en la hoja, " +
      "así que sus destinos sugeridos no consideran disponibilidad.";
  }
  if (sinSugerir) {
    mensaje += "\n\n" + sinSugerir + " paralelos quedaron sin destino sugerido por tiempo.";
  }
  SpreadsheetApp.getUi().alert(mensaje);
}

function pfQuitarMarcas() {
  pfEmpezar_();
  var previo = pfLeerFormatoPrevio_();
  if (!previo) {
    SpreadsheetApp.getUi().alert("No hay formato guardado: nada que restaurar.");
    return;
  }
  var cfg = pfLeerConfig_();
  var hoja = pfHoja_(cfg.hojaHorarios);
  var filas = previo.colores.length;
  var columnas = previo.colores[0].length;
  // Si entre marcar y quitar cambió la forma de la hoja, se restaura lo que
  // coincide y se avisa, en vez de fallar con un rango fuera de la grilla.
  var filasHoja = hoja.getMaxRows(), columnasHoja = hoja.getMaxColumns();
  var f = Math.min(filas, filasHoja), c = Math.min(columnas, columnasHoja);
  var recortado = f !== filas || c !== columnas;
  var rango = hoja.getRange(1, 1, f, c);
  rango.setBackgrounds(pfAjustarMatriz_(previo.colores, f, c, null));
  rango.setNotes(pfAjustarMatriz_(previo.notas, f, c, ""));

  var ss = SpreadsheetApp.getActiveSpreadsheet();
  ss.deleteSheet(ss.getSheetByName(PF_HOJA_MARCAS));
  pfOlvidarHojas_();
  SpreadsheetApp.getUi().alert(recortado
    ? "Restaurado, pero la hoja cambió de tamaño desde que se marcó (" + filas + "x" + columnas +
      " guardado, " + filasHoja + "x" + columnasHoja + " ahora). Revisa las celdas nuevas."
    : "Listo, la hoja quedó como estaba.");
}

// ======================================================================
// PF_Io.gs
// ======================================================================

/**
 * PF_Io.gs — la única capa que toca SpreadsheetApp.
 *
 * IMPORTANTE: este archivo NO define onOpen. El proyecto ya tiene uno en menu.gs,
 * y dos funciones con el mismo nombre en un proyecto de Apps Script se pisan sin
 * avisar. Para enganchar el menú, agrega esta línea al final del onOpen existente:
 *
 *     pfAgregarMenu();
 *
 * Nada de aquí escribe en HorariosYSalas. La fotografía va a su propia hoja.
 */

/**
 * Instala el menú sin tocar menu.gs.
 * Un proyecto solo admite un onOpen simple, y ese lugar ya está ocupado. Pero los
 * disparadores instalables conviven con él: este crea uno que llama a pfAgregarMenu
 * al abrir la planilla. Ejecuta pfInstalar una vez y olvídate.
 */
function pfInstalar() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var existentes = ScriptApp.getUserTriggers(ss);
  for (var i = 0; i < existentes.length; i++) {
    if (existentes[i].getHandlerFunction() === "pfAgregarMenu") {
      ScriptApp.deleteTrigger(existentes[i]);
    }
  }
  ScriptApp.newTrigger("pfAgregarMenu").forSpreadsheet(ss).onOpen().create();
  pfAgregarMenu();
  SpreadsheetApp.getUi().alert(
    "Listo. El menú 'Panel de horario' queda disponible ahora y en cada apertura.\n\n" +
    "Siguiente paso: Panel de horario > Regenerar fotografía del semestre.");
}

function pfAgregarMenu() {
  SpreadsheetApp.getUi()
    .createMenu("Panel de horario")
    .addItem("Abrir panel de sugerencias", "pfAbrirPanel")
    .addItem("Abrir panel en ventana ancha", "pfAbrirPanelAncho")
    .addItem("Abrir app de horarios", "pfAbrirApp")
    .addSeparator()
    .addItem("Actualizar ResumenHorarios", "pfActualizarResumenHorarios")
    .addSeparator()
    .addItem("Marcar cursos con choques", "pfMarcarChoques")
    .addItem("Quitar marcas", "pfQuitarMarcas")
    .addSeparator()
    .addItem("Regenerar fotografía del semestre", "pfRegenerarFotografia")
    .addItem("Resumen de la fotografía", "pfVerResumen")
    .addItem("Restaurar estimación original", "pfRestaurarEstimacion")
    .addToUi();
}

/**
 * Memoria de una sola ejecución. Cada llamada del panel o del menú es una
 * ejecución nueva de Apps Script, así que esto nunca sirve datos de una llamada
 * anterior; evita leer lo mismo varias veces dentro de la misma (cada lectura
 * a un servicio de Google cuesta decenas o cientos de milisegundos).
 * Cada función pública parte con pfEmpezar_().
 */
var PF_MEMO = {};

function pfEmpezar_() {
  PF_MEMO = {};
}

function pfLibro_() {
  if (!PF_MEMO.libro) PF_MEMO.libro = SpreadsheetApp.getActiveSpreadsheet();
  return PF_MEMO.libro;
}

/** Hoja por nombre, o null. Se busca una vez por ejecución. */
function pfHojaOpcional_(nombre) {
  if (!PF_MEMO.hojas) PF_MEMO.hojas = {};
  if (!(nombre in PF_MEMO.hojas)) PF_MEMO.hojas[nombre] = pfLibro_().getSheetByName(nombre);
  return PF_MEMO.hojas[nombre];
}

/** Tras crear o borrar hojas. */
function pfOlvidarHojas_() {
  PF_MEMO.hojas = {};
}

/** Nombre de la hoja de asignaturas del semestre, o "" si no hay. */
function pfNombreHojaAsignaturas_(cfg) {
  if (cfg.hojaAsignaturas && cfg.hojaAsignaturas !== "auto") return cfg.hojaAsignaturas;
  var hojas = [];
  try { hojas = pfLibro_().getSheets(); } catch (e) { return ""; }
  var mejor = "";
  for (var i = 0; i < hojas.length; i++) {
    var n = hojas[i].getName();
    if (/^Asignaturas\s*\d{4}-\d$/.test(n) && n.replace(/\s/g, "") > mejor.replace(/\s/g, "")) mejor = n;
  }
  return mejor;
}

/** Paralelos de la columna configurada de la hoja de cursos, normalizados y ordenados. */
function pfLeerParalelosCursos_(cfg) {
  var hoja = pfHojaOpcional_(cfg.hojaCursos);
  if (!hoja) return null;
  var col = pfNumeroColumna_(cfg.columnaParaleloCursos);
  var ultima = hoja.getLastRow();
  if (!col || ultima < 2) return [];
  var vistos = {}, lista = [];
  var valores = hoja.getRange(2, col, ultima - 1, 1).getValues();
  for (var i = 0; i < valores.length; i++) {
    var p = pfNormalizarParalelo_(valores[i][0]);
    if (p && !vistos[p]) { vistos[p] = true; lista.push(p); }
  }
  return lista.sort();
}

/**
 * Las dos listas que filtran la simulación. Consultarlas en cada clic del panel
 * serían 4 lecturas más: se guardan 5 minutos en el caché. Regenerar y el botón
 * Actualizar las leen siempre de la hoja (PF_MEMO.listasFrescas).
 */
var PF_SEGUNDOS_LISTAS = 300;

function pfListasSemestre_(cfg) {
  var clave = "PF_LISTAS|" + cfg.hojaAsignaturas + "|" + cfg.hojaCursos + "|" + cfg.columnaParaleloCursos;
  var cache = pfCache_();
  if (!PF_MEMO.listasFrescas) {
    var guardado = pfCacheGet_(cache, clave);
    if (guardado) { try { return JSON.parse(guardado); } catch (e) { /* se vuelve a leer */ } }
  }
  var semestre = pfLeerAsignaturasSemestre_(cfg);
  // Cursos de CursosYProfes que no están en la hoja de asignaturas (por ejemplo, los que
  // dictamos para otras escuelas): también cuentan, con los datos de su propia fila.
  if (semestre) pfSumarCursosFueraDeLista_(cfg, semestre);
  var listas = {
    hoja: semestre ? semestre.hoja : "",
    asignaturas: semestre ? semestre.claves : [],
    nombres: semestre ? semestre.nombres : {},
    semestres: semestre ? semestre.semestres : {},
    carreras: semestre ? (semestre.carreras || {}) : {},
    tipos: semestre ? (semestre.tipos || {}) : {},
    audiencias: semestre ? (semestre.audiencias || {}) : {},
    horas: pfLeerHorasMallas_(cfg),
    paralelos: pfLeerParalelosCursos_(cfg) || []
  };
  pfCachePut_(cache, clave, JSON.stringify(listas), PF_SEGUNDOS_LISTAS);
  return listas;
}

/**
 * Suma a las listas del semestre las asignaturas que están en la hoja de cursos pero no en
 * la de asignaturas: nombre, carrera y semestre de su fila (por encabezado), tipo
 * "OTRAS ESCUELAS". No tienen alumnos en PREDICCION, pero ocupan salas y profesores.
 */
function pfSumarCursosFueraDeLista_(cfg, semestre) {
  try {
    var hoja = pfHojaOpcional_(cfg.hojaCursos);
    if (!hoja || hoja.getLastRow() < 2) return;
    var datos = hoja.getRange(1, 1, hoja.getLastRow(), hoja.getLastColumn()).getValues();
    var enc = datos[0].map(function (t) { return pfTexto_(t).toUpperCase(); });
    var col = function (re, porDefecto) { var i = enc.findIndex(function (t) { return re.test(t); }); return i >= 0 ? i : porDefecto; };
    var iClave = pfNumeroColumna_(cfg.columnaClaveCursos) - 1, iPar = pfNumeroColumna_(cfg.columnaParaleloCursos) - 1;
    var iNom = col(/NOMBRE/, -1), iCar = col(/^CARRERA/, -1), iSem = col(/^SEM/, -1);
    var ya = {};
    semestre.claves.forEach(function (k) { ya[k] = true; });
    for (var r = 1; r < datos.length; r++) {
      var p = pfNormalizarParalelo_(datos[r][iPar]);
      var k = p ? pfCursoDesdeParalelo_(p) : pfTexto_(datos[r][iClave]).toUpperCase();
      if (!k || ya[k]) continue;
      ya[k] = true;
      semestre.claves.push(k);
      if (iNom >= 0) semestre.nombres[k] = pfTexto_(datos[r][iNom]);
      if (iSem >= 0 && pfTexto_(datos[r][iSem])) semestre.semestres[k] = pfTexto_(datos[r][iSem]);
      if (iCar >= 0) (semestre.carreras = semestre.carreras || {})[k] = pfTexto_(datos[r][iCar]).split(",").map(pfTexto_).filter(function (x) { return x; });
      (semestre.tipos = semestre.tipos || {})[k] = "OTRAS ESCUELAS";
    }
    semestre.claves.sort();
  } catch (e) { /* si no se puede leer, se sigue solo con la hoja de asignaturas */ }
}

/** Claves de la hoja de asignaturas del semestre, ordenadas; null si no se pudo leer. */
/**
 * Horas por tipo de clase de cada asignatura, de las columnas CÁTEDRA, AYUDANTIA,
 * TALLER y LABORATORIO de MALLAS (encontradas por su encabezado). Si una clave se
 * repite (en varias carreras), vale la primera fila. {} si no hay hoja.
 */
function pfLeerHorasMallas_(cfg) {
  // Si algo falla con esta hoja, el resto sigue: solo no se revisan las horas.
  try {
    var hoja = pfHojaOpcional_(cfg.hojaMallas);
    if (!hoja || hoja.getLastRow() < 2) return {};
    var datos = hoja.getRange(1, 1, hoja.getLastRow(), hoja.getLastColumn()).getValues();
    return pfHorasDeMallas_(datos);
  } catch (e) {
    return {};
  }
}

/** Pura: de la matriz de MALLAS a { clave: { CATEDRA, AYUDANTIA, TALLER, LABORATORIO } } en horas. */
function pfHorasDeMallas_(datos) {
  var enc = (datos[0] || []).map(function (t) {
    return pfTexto_(t).toUpperCase().normalize ? pfTexto_(t).toUpperCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "") : pfTexto_(t).toUpperCase();
  });
  var col = { CATEDRA: enc.indexOf("CATEDRA"), AYUDANTIA: enc.indexOf("AYUDANTIA"), TALLER: enc.indexOf("TALLER"), LABORATORIO: enc.indexOf("LABORATORIO") };
  var colClave = enc.indexOf("CLAVE") >= 0 ? enc.indexOf("CLAVE") : 0;
  if (col.CATEDRA < 0 && col.AYUDANTIA < 0 && col.TALLER < 0 && col.LABORATORIO < 0) return {};
  var horas = {};
  for (var i = 1; i < datos.length; i++) {
    var clave = pfTexto_((datos[i] || [])[colClave]);
    if (!clave || horas[clave]) continue;
    var h = {};
    for (var t in col) h[t] = col[t] >= 0 ? (Number(datos[i][col[t]]) || 0) : 0;
    horas[clave] = h;
  }
  return horas;
}

function pfLeerAsignaturasSemestre_(cfg) {
  var nombre = pfNombreHojaAsignaturas_(cfg);
  if (!nombre) return null;
  var hoja = pfHojaOpcional_(nombre);
  if (!hoja) return null;
  var col = pfNumeroColumna_(cfg.columnaClaveAsignaturas) || 1;
  var colN = pfNumeroColumna_(cfg.columnaNombreAsignaturas), colS = pfNumeroColumna_(cfg.columnaSemestreAsignaturas);
  var colC = pfNumeroColumna_(cfg.columnaCarreraAsignaturas), colT = pfNumeroColumna_(cfg.columnaTipoAsignaturas);
  var colA = pfNumeroColumna_(cfg.columnaAudienciaAsignaturas);
  var ultima = hoja.getLastRow();
  if (ultima < 2) return { hoja: nombre, claves: [], nombres: {}, semestres: {}, carreras: {}, tipos: {}, audiencias: {} };
  var hasta = Math.max(col, colN || 0, colS || 0, colC || 0, colT || 0, colA || 0), desde = Math.min(col, colN || col, colS || col, colC || col, colT || col, colA || col);
  var valores = hoja.getRange(2, desde, ultima - 1, hasta - desde + 1).getValues();
  var vistos = {}, claves = [], nombres = {}, semestres = {}, carreras = {}, tipos = {}, audiencias = {};
  for (var i = 0; i < valores.length; i++) {
    var k = pfTexto_(valores[i][col - desde]);
    if (!k || vistos[k]) continue;
    vistos[k] = true; claves.push(k);
    if (colN) nombres[k] = pfTexto_(valores[i][colN - desde]);
    if (colS) semestres[k] = pfTexto_(valores[i][colS - desde]);
    // "ICD, ICI, INF": la lista de carreras de la asignatura.
    if (colC) carreras[k] = pfTexto_(valores[i][colC - desde]).split(",").map(pfTexto_).filter(function (x) { return x; });
    if (colT) tipos[k] = pfTexto_(valores[i][colT - desde]).toUpperCase();     // NORMAL, PRESTACION…
    if (colA) audiencias[k] = pfTexto_(valores[i][colA - desde]).split(",").map(pfTexto_).filter(function (x) { return x; });
  }
  claves.sort();
  return { hoja: nombre, claves: claves, nombres: nombres, semestres: semestres, carreras: carreras, tipos: tipos, audiencias: audiencias };
}

function pfLeerConfig_() {
  if (PF_MEMO.config) {
    var copia = {};
    for (var c in PF_MEMO.config) copia[c] = PF_MEMO.config[c];
    return copia;
  }
  var cfg = pfConfigPorDefecto();
  var guardado = PropertiesService.getDocumentProperties().getProperty("PF_CONFIG_JSON");
  if (guardado) {
    try {
      var obj = JSON.parse(guardado);
      for (var k in obj) if (k in cfg) cfg[k] = obj[k];
    } catch (e) {
      console.warn("PF: configuración guardada ilegible, se usan los valores por defecto");
    }
  }
  // Las listas del semestre (asignaturas y paralelos que se dictan) viajan con
  // la configuración: así todo catálogo de esta ejecución usa el mismo filtro,
  // y cambiarlas cambia las claves de caché.
  try {
    var listas = pfListasSemestre_(cfg);
    if (listas.asignaturas && listas.asignaturas.length) {
      cfg.asignaturasSemestre = listas.asignaturas;
      cfg.hojaAsignaturasUsada = listas.hoja;
    }
    if (listas.paralelos && listas.paralelos.length) cfg.paralelosCursos = listas.paralelos;
    cfg.nombresAsignaturas = listas.nombres || {};
    cfg.semestresAsignaturas = listas.semestres || {};
    cfg.carrerasAsignaturas = listas.carreras || {};
    cfg.horasMallas = listas.horas || {};
    cfg.tiposAsignaturas = listas.tipos || {};
    cfg.audienciasAsignaturas = listas.audiencias || {};
  } catch (eSem) { /* sin listas: se usa todo el horario, como antes */ }
  PF_MEMO.config = cfg;
  return pfLeerConfig_();
}

function pfGuardarConfig(parcial) {
  var cfg = pfLeerConfig_();
  for (var k in (parcial || {})) if (k in cfg) cfg[k] = parcial[k];
  var guardar = {};
  var noGuardar = { asignaturasSemestre: 1, hojaAsignaturasUsada: 1, paralelosCursos: 1, nombresAsignaturas: 1, semestresAsignaturas: 1,
                    carrerasAsignaturas: 1, horasMallas: 1, tiposAsignaturas: 1, audienciasAsignaturas: 1 };
  for (var g in cfg) if (!noGuardar[g]) guardar[g] = cfg[g];
  PropertiesService.getDocumentProperties().setProperty("PF_CONFIG_JSON", JSON.stringify(guardar));
  PF_MEMO.config = null;
  return cfg;
}

function pfHoja_(nombre) {
  var hoja = pfHojaOpcional_(nombre);
  if (!hoja) throw new Error("No encontré la hoja '" + nombre + "'.");
  return hoja;
}

/**
 * La fotografía y PREDICCION.
 *
 * PREDICCION dice qué asignaturas toma cada alumno simulado, pero no en qué
 * paralelo: eso lo decide la simulación (backtracking + búsqueda local), que es
 * lo caro y no puede correr en cada clic. Por eso se guarda en _Fotografia.
 *
 * Lo que sí se evita es tener que acordarse de regenerarla. La fotografía guarda
 * la huella de lo que la originó, y antes de usarla se compara con lo actual:
 *   - el contenido de PREDICCION (columnas A:B),
 *   - qué paralelos tiene cada asignatura en HorariosYSalas,
 *   - la configuración de la simulación.
 * Si algo cambió, se regenera sola.
 *
 * A propósito NO entra en la huella el bloque de cada paralelo. Mover un curso
 * de bloque con la fotografía fija es justamente lo que mide el panel ("si lo
 * muevo, estos alumnos chocan"); si cada movimiento reasignara a todos, el
 * antes y el después dejarían de ser comparables. Agregar o quitar un paralelo
 * sí obliga a regenerar, porque hay alumnos que repartir o que quedaron colgando.
 */

/** Hash de 64 bits (djb2 y sdbm en paralelo) acumulado celda a celda, sin armar un texto gigante. */
function pfHashFilas_(filas) {
  var h1 = 5381, h2 = 0, largo = 0;
  for (var i = 0; i < filas.length; i++) {
    var fila = filas[i] || [];
    for (var j = 0; j <= fila.length; j++) {
      var t = j < fila.length ? String(fila[j]) + "\u0001" : "\n";
      for (var k = 0; k < t.length; k++) {
        var c = t.charCodeAt(k);
        h1 = ((h1 << 5) + h1 + c) | 0;
        h2 = (c + (h2 << 6) + (h2 << 16) - h2) | 0;
      }
      largo += t.length;
    }
  }
  return (h1 >>> 0).toString(36) + "." + (h2 >>> 0).toString(36) + "." + largo.toString(36);
}

/** Qué paralelos tiene cada asignatura, sin importar dónde están. */
function pfHuellaParalelos_(catalogo) {
  var cursos = Object.keys(catalogo.cursoParalelos).sort();
  var filas = [];
  for (var i = 0; i < cursos.length; i++) {
    filas.push([cursos[i]].concat(catalogo.cursoParalelos[cursos[i]].slice().sort()));
  }
  return pfHashFilas_(filas);
}

/** Lo de la configuración que cambia el resultado de la simulación. */
function pfHuellaConfigFoto_(cfg) {
  return pfHashFilas_([[cfg.semilla, cfg.corregirSiglasConGuion, cfg.usarBusquedaLocal,
                        cfg.ventanaIdeal, cfg.hojaMatriculas]]);
}

/**
 * Huella de PREDICCION. Leerla son 25.700 x 2 celdas, así que se recuerda por
 * diez minutos: un cambio en PREDICCION se detecta a lo más diez minutos
 * después, o de inmediato con el botón Actualizar.
 */
var PF_SEGUNDOS_REVISION_PREDICCION = 600;

function pfClaveHuellaPrediccion_(cfg) {
  return "PF_HUELLA_PRED|" + cfg.hojaMatriculas;
}

function pfLeerPrediccion_(cfg) {
  var hojaM = pfHoja_(cfg.hojaMatriculas);
  // Solo id y asignaturas: PREDICCION tiene 140 columnas y leerlas todas son
  // 3,6 millones de celdas que no usamos.
  return hojaM.getRange(1, 1, Math.max(hojaM.getLastRow(), 1), 2).getValues();
}

function pfHuellaPrediccion_(cfg, forzar) {
  var cache = pfCache_();
  var clave = pfClaveHuellaPrediccion_(cfg);
  if (!forzar) {
    var guardada = pfCacheGet_(cache, clave);
    if (guardada) return guardada;
  }
  var huella = pfHashFilas_(pfLeerPrediccion_(cfg));
  pfCachePut_(cache, clave, huella, PF_SEGUNDOS_REVISION_PREDICCION);
  return huella;
}

/** Texto con lo que cambió entre dos orígenes; vacío si son el mismo. */
function pfCompararOrigen_(guardado, actual) {
  var motivos = [];
  if (guardado.pred !== actual.pred) motivos.push("cambió PREDICCION");
  if (guardado.paralelos !== actual.paralelos) motivos.push("se agregaron o quitaron paralelos");
  if (guardado.config !== actual.config) motivos.push("cambió la configuración de la simulación");
  return motivos.join("; ");
}

/**
 * B1 lleva la marca legible; C1, el origen en JSON. `sello` identifica una
 * generación concreta y es lo que usan las claves de caché.
 */
function pfLeerMetaFotografia_(cfg) {
  if (!PF_MEMO.meta) PF_MEMO.meta = {};
  if (cfg.hojaFotografia in PF_MEMO.meta) return PF_MEMO.meta[cfg.hojaFotografia];
  var hoja = pfHojaOpcional_(cfg.hojaFotografia);
  var leida = null;
  if (hoja) {
    var v = hoja.getRange(1, 2, 1, 2).getValues()[0];
    var meta = null;
    try { meta = v[1] ? JSON.parse(v[1]) : null; } catch (e) { meta = null; }
    leida = pfTexto_(v[0]) ? { marca: pfTexto_(v[0]), meta: meta, sello: pfTexto_(v[0]) + "|" + ((meta && meta.generada) || "") } : null;
  }
  PF_MEMO.meta[cfg.hojaFotografia] = leida;
  return leida;
}

/** Tras escribir la cabecera de la fotografía. */
function pfOlvidarMeta_() {
  PF_MEMO.meta = {};
}

/** ¿Sirve la fotografía guardada para el horario y la PREDICCION de ahora? */
function pfRevisarFotografia_(cfg, catalogo, forzar) {
  var leida = pfLeerMetaFotografia_(cfg);
  if (!leida || !leida.marca) return { alDia: false, motivo: "todavía no hay fotografía del semestre" };
  if (!leida.meta || !leida.meta.pred) {
    return { alDia: false, motivo: "la fotografía es de una versión anterior del panel y no registra su origen" };
  }
  var actual = {
    pred: pfHuellaPrediccion_(cfg, forzar),
    paralelos: pfHuellaParalelos_(catalogo),
    config: pfHuellaConfigFoto_(cfg)
  };
  var motivo = pfCompararOrigen_(leida.meta, actual);
  return { alDia: !motivo, motivo: motivo, marca: leida.marca, sello: leida.sello, meta: leida.meta };
}

/**
 * Lo que se le muestra a quien regenera: el número propuesto (el último que se
 * usó, o el valor por defecto si nunca se eligió) y cuántos alumnos por
 * semestre resultan con él, para juzgar si tiene sentido.
 */
function pfSugerenciaReplicas_(cfg) {
  var hojaM = pfHojaOpcional_(cfg.hojaMatriculas);
  var filasPred = hojaM ? Math.max(hojaM.getLastRow() - 1, 0) : 0;
  var leida = pfLeerMetaFotografia_(cfg);
  var anterior = (leida && leida.meta && leida.meta.replicas) || null;
  var sugerido = anterior || PF_REPLICAS_POR_DEFECTO;

  var texto = cfg.hojaMatriculas + " tiene " + pfMiles_(filasPred) + " filas";
  if (filasPred) {
    texto += ": con " + sugerido + " réplicas son " + pfFmt_(filasPred / sugerido) + " alumnos por semestre";
  }
  texto += ".";
  texto += anterior ? " La última vez se usaron " + anterior + "." :
    " No hay una fotografía anterior; se propone " + PF_REPLICAS_POR_DEFECTO + ".";

  return { sugerido: sugerido, anterior: anterior, filasPrediccion: filasPred, texto: texto };
}

/** Texto que explica la mejora local, para el menú y el panel. */
var PF_TEXTO_MEJORA_LOCAL = "La mejora local cambia a cada alumno al paralelo que le deja menos ventanas, " +
  "sin agregar choques. Reduce las ventanas, pero no mira cuántos hay en cada paralelo y puede desbalancearlos " +
  "mucho, y con ellos la estimación de alumnos por paralelo.";

/**
 * Menú: pregunta lo necesario para regenerar (réplicas y si usar la mejora
 * local). Devuelve { replicas, busquedaLocal } o null si se canceló.
 */
function pfPreguntarRegeneracionUi_(cfg, motivo) {
  var replicas = pfPreguntarReplicasUi_(cfg, motivo);
  if (replicas === null) return null;
  var ui = SpreadsheetApp.getUi();
  var actual = cfg.usarBusquedaLocal ? "con" : "sin";
  var b = ui.alert("Mejora local de ventanas",
    "¿Generar la fotografía CON mejora local de ventanas?\n\n" + PF_TEXTO_MEJORA_LOCAL +
    "\n\nSí = con mejora local · No = sin mejora local (paralelos más parejos).\nLa última vez fue " + actual + ".",
    ui.ButtonSet.YES_NO_CANCEL);
  if (b === ui.Button.YES) return { replicas: replicas, busquedaLocal: true };
  if (b === ui.Button.NO) return { replicas: replicas, busquedaLocal: false };
  return null;
}

/** Deja guardado el modo elegido y devuelve la configuración ya actualizada. */
function pfFijarMejoraLocal_(cfg, busquedaLocal) {
  if (typeof busquedaLocal !== "boolean" || busquedaLocal === !!cfg.usarBusquedaLocal) return cfg;
  pfGuardarConfig({ usarBusquedaLocal: busquedaLocal });
  return pfLeerConfig_();
}

/**
 * Los choques más conflictivos de todo el horario: pares de paralelos que caen
 * en el mismo bloque, ordenados por cuántos alumnos los tienen a la vez. Un
 * alumno con tres cursos en un bloque aporta a los tres pares. Cada par trae
 * los bloques donde choca; `alumnos` es el mayor de ellos. Se omiten los pares
 * en que los dos cursos son de servicio.
 * [{ a, b, bloques: [{ idBloque, bloque, alumnos }], alumnos, servicio }] en alumnos simulados.
 */
function pfChoquesPrincipales_(fotografia, bloquesPorParalelo, limite) {
  var pares = {};
  for (var i = 0; i < fotografia.length; i++) {
    var ps = fotografia[i] || [];
    if (ps.length < 2) continue;
    var enBloque = {};
    for (var j = 0; j < ps.length; j++) {
      var bl = bloquesPorParalelo[ps[j]] || [];
      for (var k = 0; k < bl.length; k++) (enBloque[bl[k]] = enBloque[bl[k]] || []).push(ps[j]);
    }
    for (var b in enBloque) {
      var l = enBloque[b];
      if (l.length < 2) continue;
      l.sort();
      for (var x = 0; x < l.length; x++) {
        for (var y = x + 1; y < l.length; y++) {
          if (l[x] === l[y]) continue;
          var clave = l[x] + "|" + l[y] + "|" + b;
          pares[clave] = (pares[clave] || 0) + 1;
        }
      }
    }
  }
  // Un mismo par que choca en varios bloques va en una sola fila: mover uno
  // solo de esos bloques no resuelve el choque.
  var grupos = {};
  for (var c in pares) {
    var t = c.split("|"), k = t[0] + "|" + t[1];
    if (!grupos[k]) grupos[k] = { a: t[0], b: t[1], bloques: [], alumnos: 0 };
    grupos[k].bloques.push({ idBloque: Number(t[2]), alumnos: pares[c] });
    if (pares[c] > grupos[k].alumnos) grupos[k].alumnos = pares[c];
  }
  var lista = [];
  for (var g in grupos) {
    // Dos cursos de servicio: sus bloques los fija otra unidad, no hay nada que mover desde aquí.
    if (pfEsExterno_(grupos[g].a) && pfEsExterno_(grupos[g].b)) continue;
    grupos[g].bloques.sort(function (x, y) { return x.idBloque - y.idBloque; });
    grupos[g].bloques.forEach(function (x) { x.bloque = pfEtiquetaBloque_(x.idBloque); });
    grupos[g].servicio = false;
    lista.push(grupos[g]);
  }
  lista.sort(function (p, q) {
    return q.alumnos - p.alumnos || q.bloques.length - p.bloques.length || (p.a < q.a ? -1 : p.a > q.a ? 1 : (p.b < q.b ? -1 : 1));
  });
  return lista.slice(0, limite || 10);
}

/**
 * Resumen de una fotografía, en cifras por semestre: lo que muestra la tabla
 * del menú y del panel, más las asignaturas con mayor desbalance entre sus
 * paralelos (solo las que tienen dos o más).
 */
function pfArmarResumen_(catalogo, ocupacion, estado, replicas, busquedaLocal, limite, fotografia) {
  var R = replicas || 1;
  var conChoque = estado.conCarga - (estado.histChoques[0] || 0);
  var peores = [], varios = 0;
  for (var i = 0; i < catalogo.asignaturas.length; i++) {
    var a = catalogo.asignaturas[i];
    var ps = (catalogo.cursoParalelos[a] || []).slice().sort();
    if (ps.length < 2) continue;
    varios++;
    var d = pfDesbalanceAsignatura_(ps, ocupacion, 0);
    peores.push({
      curso: a, desviacion: d.sigma / R, promedio: d.media / R,
      paralelos: ps.map(function (p) {
        return { paralelo: p, numero: p.slice(-2).replace(/^0/, ""), alumnos: (ocupacion[p] || 0) / R };
      })
    });
  }
  peores.sort(function (x, y) { return y.desviacion - x.desviacion || (x.curso < y.curso ? -1 : 1); });
  return {
    busquedaLocal: !!busquedaLocal,
    replicas: R,
    alumnos: estado.conCarga / R,
    alumnosConChoque: conChoque / R,
    porcentajeConChoque: estado.conCarga ? 100 * conChoque / estado.conCarga : 0,
    choques: estado.totChoques / R,
    ventanasPorAlumno: estado.conCarga ? estado.totVentanaCruda / estado.conCarga : 0,
    desbalance: pfDesbalancePromedio_(catalogo, ocupacion) / R,
    asignaturasConVarios: varios,
    peores: peores.slice(0, limite || 8),
    choquesTop: fotografia ? pfChoquesPrincipales_(fotografia, catalogo.bloquesPorParalelo, 10).map(function (p) {
      return { a: p.a, b: p.b, alumnos: p.alumnos / R, servicio: p.servicio,
               bloques: p.bloques.map(function (x) { return { idBloque: x.idBloque, bloque: x.bloque, alumnos: x.alumnos / R }; }) };
    }) : []
  };
}

/** Filas de la tabla del resumen: [rótulo, valor]. Las usan el texto, el diálogo y el panel. */
function pfFilasResumen_(res) {
  return [
    ["Mejora local de ventanas", res.busquedaLocal ? "sí" : "no"],
    ["Alumnos con carga", pfFmt_(res.alumnos)],
    ["Alumnos con choque", pfFmt_(res.alumnosConChoque) + " (" + pfFmt_(res.porcentajeConChoque) + "%)"],
    ["Choques", pfFmt_(res.choques)],
    ["Ventanas por alumno", pfFmt_(res.ventanasPorAlumno)],
    ["Desbalance entre paralelos", pfFmt_(res.desbalance) + " alumnos"]
  ];
}

function pfDistribucionTexto_(p) {
  return p.paralelos.map(function (x) { return pfFmt_(x.alumnos); }).join(" · ");
}

function pfBloquesTexto_(p) {
  return p.bloques.map(function (x) { return x.bloque; }).join(", ");
}

/** El resumen como texto, para cuando no se puede abrir la ventana. */
function pfTextoResumen_(res) {
  var t = pfFilasResumen_(res).map(function (f) { return f[0] + ": " + f[1]; }).join("\n");
  t += "\n(cifras por semestre; desbalance = desviación promedio entre los paralelos de una asignatura, " +
    res.asignaturasConVarios + " asignaturas con 2 o más)";
  if (res.choquesTop && res.choquesTop.length) {
    t += "\n\nChoques más conflictivos:\n" + res.choquesTop.map(function (p) {
      return "  " + p.a + " con " + p.b + " (" + pfBloquesTexto_(p) + "): " + pfFmt_(p.alumnos) + " alumnos" +
        (p.servicio ? " · ambos de servicio" : "");
    }).join("\n");
  }
  if (res.peores.length) {
    t += "\n\nMás desbalanceadas:\n" + res.peores.map(function (p) {
      return "  " + p.curso + ": " + pfDistribucionTexto_(p) + " (desv. " + pfFmt_(p.desviacion) + ")";
    }).join("\n");
  }
  return t;
}

function pfEscaparHtml_(t) {
  return String(t === null || t === undefined ? "" : t)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

/** Página del resumen para el diálogo del menú. */
function pfHtmlResumen_(res, titulo, notas) {
  var e = pfEscaparHtml_;
  var filas = pfFilasResumen_(res).map(function (f) {
    return "<tr><td>" + e(f[0]) + "</td><td class='num'>" + e(f[1]) + "</td></tr>";
  }).join("");
  var max = 0;
  res.peores.forEach(function (p) { p.paralelos.forEach(function (x) { if (x.alumnos > max) max = x.alumnos; }); });
  var peores = res.peores.map(function (p) {
    var barras = p.paralelos.map(function (x) {
      var h = max ? Math.max(2, Math.round(28 * x.alumnos / max)) : 2;
      return "<span class='par' title='" + e(x.paralelo) + ": " + e(pfFmt_(x.alumnos)) + " alumnos'>" +
        "<span class='barra' style='height:" + h + "px'></span><span class='n'>" + e(pfFmt_(x.alumnos)) + "</span>" +
        "<span class='id'>-" + e(x.numero) + "</span></span>";
    }).join("");
    return "<tr><td><b>" + e(p.curso) + "</b></td><td>" + barras + "</td><td class='num'>" + e(pfFmt_(p.desviacion)) + "</td></tr>";
  }).join("");
  return "<!DOCTYPE html><html><head><base target='_top'><style>" +
    "body{font-family:Arial,Helvetica,sans-serif;font-size:13px;color:#222;margin:12px 16px}" +
    "h2{font-size:16px;margin:0 0 10px}h3{font-size:13px;color:#555;text-transform:uppercase;margin:18px 0 6px}" +
    "table{border-collapse:collapse;width:100%}td,th{padding:5px 6px;border-bottom:1px solid #eee;text-align:left;vertical-align:bottom}" +
    "th{color:#777;font-weight:normal;font-size:11px;text-transform:uppercase}td.num{text-align:right;font-variant-numeric:tabular-nums}" +
    ".par{display:inline-flex;flex-direction:column;align-items:center;justify-content:flex-end;height:58px;" +
    "vertical-align:bottom;margin-right:6px;min-width:26px}" +
    ".barra{display:block;width:14px;background:#6a8fd8;border-radius:2px}.n{font-size:11px}.id{font-size:10px;color:#999}" +
    ".tag{color:#777;font-size:10px;border:1px solid #ccc;border-radius:3px;padding:0 3px;margin-left:3px}" +
    ".sub{color:#777;font-size:11px;margin-top:6px}.nota{background:#f6f8fc;padding:8px 10px;margin-top:10px;font-size:12px;white-space:pre-wrap}" +
    "</style></head><body>" +
    "<h2>" + e(titulo) + "</h2>" +
    "<table>" + filas + "</table>" +
    "<div class='sub'>Cifras por semestre (promedio de " + e(res.replicas) + " réplicas). Desbalance: desviación promedio " +
    "de los inscritos entre los paralelos de una misma asignatura (" + e(res.asignaturasConVarios) + " asignaturas con 2 o más).</div>" +
    "<div class='sub'>Choques más conflictivos: pares de paralelos que coinciden en un bloque, por cuántos alumnos los toman " +
    "a la vez. Si coinciden en varios bloques, mover uno solo no basta. Se omiten los pares entre dos cursos de servicio, " +
    "cuyos bloques fija otra unidad. " +
    "Desde el panel se puede ir a cada uno.</div>" +
    (res.choquesTop && res.choquesTop.length ? "<h3>Choques más conflictivos</h3><table><tr><th>Paralelos</th>" +
      "<th>Bloques</th><th class='num'>Alumnos</th></tr>" + res.choquesTop.map(function (p) {
        return "<tr><td><b>" + e(p.a) + "</b> con <b>" + e(p.b) + "</b>" +
          (p.servicio ? " <span class='tag'>ambos de servicio</span>" : "") + "</td><td>" + e(pfBloquesTexto_(p)) +
          (p.bloques.length > 1 ? " <span class='tag'>" + p.bloques.length + " bloques</span>" : "") +
          "</td><td class='num'>" + e(pfFmt_(p.alumnos)) + "</td></tr>";
      }).join("") + "</table>" : "") +
    (peores ? "<h3>Asignaturas con mayor desbalance</h3><table><tr><th>Asignatura</th><th>Alumnos por paralelo</th>" +
      "<th class='num'>Desv.</th></tr>" + peores + "</table>" : "") +
    (notas || []).filter(function (n) { return n; }).map(function (n) { return "<div class='nota'>" + e(n) + "</div>"; }).join("") +
    "</body></html>";
}

/** Muestra el resumen en una ventana; si no se puede, como aviso de texto. */
function pfMostrarResumenUi_(res, titulo, notas, textoPrevio) {
  try {
    var html = HtmlService.createHtmlOutput(pfHtmlResumen_(res, titulo, notas)).setWidth(640).setHeight(680);
    SpreadsheetApp.getUi().showModalDialog(html, titulo);
  } catch (e) {
    SpreadsheetApp.getUi().alert((textoPrevio ? textoPrevio + "\n\n" : "") + pfTextoResumen_(res) +
      (notas || []).filter(function (n) { return n; }).map(function (n) { return "\n\n" + n; }).join(""));
  }
}

/** Menú: resumen de la fotografía guardada. */
function pfVerResumen() {
  pfEmpezar_();
  var r = pfResumenFotografia();
  if (r.error) { SpreadsheetApp.getUi().alert(r.error); return; }
  pfMostrarResumenUi_(r.resumen, "Resumen de la fotografía", [r.marca]);
}

/**
 * Resumen de la fotografía de un contexto, guardado en el caché junto al estado:
 * se calcula una vez por fotografía (y horario) y lo reusan todos los análisis.
 */
function pfResumenDeContexto_(ctx) {
  var clave = "PF_RESUMEN|" + (ctx.claveEstado || "") + "|" + ctx.replicas + "|" + (ctx.busquedaLocal ? "L" : "S");
  var cache = pfCache_();
  var guardado = ctx.claveEstado ? pfCacheGet_(cache, clave) : null;
  if (guardado) { try { return JSON.parse(guardado); } catch (e) { /* se recalcula */ } }
  var res = pfArmarResumen_(ctx.catalogo, pfOcupacionCompleta_(ctx.catalogo, ctx.fotografia), ctx.estado,
                            ctx.replicas, ctx.busquedaLocal, 8, ctx.fotografia);
  if (ctx.claveEstado) pfCachePut_(cache, clave, JSON.stringify(res));
  return res;
}

/**
 * Cómo quedaría el resumen si se aplicara un movimiento (con o sin reubicar a
 * los afectados), sin tocar la hoja ni la fotografía.
 */
function pfResumenTrasMovimiento_(ctx, paralelo, desde, hasta, reubicar) {
  var mov = pfAplicarMovimiento_(ctx.estado, ctx, paralelo, desde, hasta, { reubicar: !!reubicar });
  var fotoDespues = ctx.fotografia.slice();
  for (var i = 0; i < mov.reubicaciones.length; i++) fotoDespues[mov.reubicaciones[i].alumno] = mov.reubicaciones[i].paralelos;
  var catDespues = {};
  for (var k in ctx.catalogo) catDespues[k] = ctx.catalogo[k];
  catDespues.bloquesPorParalelo = mov.bloquesPorParalelo;
  return {
    resumen: pfArmarResumen_(catDespues, pfOcupacionCompleta_(ctx.catalogo, fotoDespues), mov.estado,
                             ctx.replicas, ctx.busquedaLocal, 8, fotoDespues),
    reubicados: mov.reubicaciones.length / (ctx.replicas || 1)
  };
}

/**
 * Panel: vista previa de un movimiento, antes de confirmarlo.
 * p = { paralelo, fila, columna, destino }; opciones.reubicar como en el análisis.
 */
function pfVistaPrevia(p, opciones) {
  pfEmpezar_();
  try {
    var cfg = pfLeerConfig_();
    var datos = pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
    PF_MEMO.datosHorario = datos;
    var v = pfValidarOrigen_(datos, p);
    if (v.error) return v;
    var ctx = pfContextoDesdeHorario_(cfg, datos, {});
    var tras = pfResumenTrasMovimiento_(ctx, p.paralelo, v.desde, Number(p.destino), opciones && opciones.reubicar);
    return { antes: pfResumenDeContexto_(ctx), despues: tras.resumen, reubicados: tras.reubicados,
             destino: pfEtiquetaBloque_(Number(p.destino)) };
  } catch (e) {
    return { error: (e && e.message) ? e.message : String(e) };
  }
}

/** Panel y menú: resumen de la fotografía guardada, o { error }. */
function pfResumenFotografia() {
  pfEmpezar_();
  try {
    var ctx = pfContextoVivo_();
    var leida = pfLeerMetaFotografia_(ctx.config) || {};
    return { resumen: pfResumenDeContexto_(ctx), marca: leida.marca || "" };
  } catch (e) {
    return { error: (e && e.message) ? e.message : String(e) };
  }
}

/** Líneas del aviso de regeneración sobre el modo y sus efectos. */
function pfTextoModo_(info) {
  var R = info.replicas || 1;
  return "Mejora local de ventanas: " + (info.busquedaLocal ? "sí" : "no") + "\n" +
    "Ventanas por alumno: " + pfFmt_(info.ventanasPorAlumno) + "\n" +
    "Desbalance entre paralelos de una asignatura: " + pfFmt_(info.desbalance / R) + " alumnos (desviación promedio)";
}

/**
 * Menú: pregunta las réplicas. Devuelve el número, o null si se canceló.
 * Vuelve a preguntar si la respuesta no es un número.
 */
function pfPreguntarReplicasUi_(cfg, motivo) {
  var ui = SpreadsheetApp.getUi();
  var s = pfSugerenciaReplicas_(cfg);
  var mensaje = (motivo ? "Hay que regenerar la fotografía: " + motivo + ".\n\n" : "") +
    "¿Cuántas réplicas del semestre trae " + cfg.hojaMatriculas + "?\n\n" + s.texto +
    "\n\nDeja vacío para usar " + s.sugerido + ".";
  for (var intento = 0; intento < 3; intento++) {
    var r = ui.prompt("Réplicas del semestre", mensaje, ui.ButtonSet.OK_CANCEL);
    if (r.getSelectedButton() !== ui.Button.OK) return null;
    var n = pfLeerReplicas_(r.getResponseText(), s.sugerido);
    if (n !== null) return n;
    mensaje = "Tiene que ser un número entero entre 1 y 1000.\n\n" + mensaje;
  }
  return null;
}

/**
 * Regenera la fotografía desde PREDICCION y la guarda con su origen.
 * Con forzar=false no hace nada si la guardada ya está al día, que es lo que
 * evita trabajo doble cuando dos personas con el panel abierto detectan el
 * mismo cambio: la segunda espera el candado y encuentra todo listo.
 */
function pfRegenerarFotografia_(cfg, datosHorario, forzar, replicas, fotografiaDada, bloquesFotoDados) {
  var candado = null;
  try { candado = LockService.getDocumentLock(); } catch (e) { candado = null; }
  if (candado && !candado.tryLock(300000)) {
    throw new Error("Alguien más está regenerando la fotografía. Intenta de nuevo en un momento.");
  }
  try {
    var inicio = new Date().getTime();
    var horario = datosHorario || pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
    var datosMatricula = pfLeerPrediccion_(cfg);
    var catalogo = pfConstruirCatalogo_(horario, cfg);
    var origen = {
      pred: pfHashFilas_(datosMatricula),
      paralelos: pfHuellaParalelos_(catalogo),
      config: pfHuellaConfigFoto_(cfg)
    };
    pfCachePut_(pfCache_(), pfClaveHuellaPrediccion_(cfg), origen.pred, PF_SEGUNDOS_REVISION_PREDICCION);

    if (!forzar) {
      var previa = pfLeerMetaFotografia_(cfg);
      if (previa && previa.meta && previa.meta.pred && !pfCompararOrigen_(previa.meta, origen)) {
        var nPrevia = Number(replicas);
        if (isFinite(nPrevia) && nPrevia >= 1) pfFijarReplicas_(cfg, Math.round(nPrevia));
        return { omitida: true, replicas: (isFinite(nPrevia) && nPrevia >= 1) ? Math.round(nPrevia) :
          (previa.meta.replicas || PF_REPLICAS_POR_DEFECTO) };
      }
    }

    var resultado;
    if (fotografiaDada) {
      // Calculada en la app con el mismo motor: se revisa que calce con la hoja y se guarda tal cual.
      if (fotografiaDada.length !== datosMatricula.length - 1) {
        throw new Error("La fotografía de la app tiene " + fotografiaDada.length + " alumnos y " + cfg.hojaMatriculas +
          " tiene " + (datosMatricula.length - 1) + ": vuelve a cargar la app.");
      }
      for (var fa = 0; fa < fotografiaDada.length; fa++) {
        for (var fb = 0; fb < (fotografiaDada[fa] || []).length; fb++) {
          if (!catalogo.bloquesPorParalelo[fotografiaDada[fa][fb]]) {
            throw new Error(fotografiaDada[fa][fb] + " no está en el horario actual: vuelve a cargar la app.");
          }
        }
      }
      resultado = { fotografia: fotografiaDada, ocupacion: pfOcupacionCompleta_(catalogo, fotografiaDada) };
    } else {
      var cursos = pfCursosPorAlumno_(datosMatricula, catalogo, cfg);
      resultado = pfConstruirFotografia_(cursos, catalogo, cfg);
    }
    var estado = pfEstadoDesdeFotografia_(resultado.fotografia, catalogo.bloquesPorParalelo, cfg.ventanaIdeal);
    var razones = pfRazones_(catalogo, resultado.ocupacion, estado, cfg);

    // Las réplicas las elige quien regenera; sin elección, las de la fotografía
    // anterior o el valor por defecto.
    var filasPred = datosMatricula.length - 1;
    var n = Number(replicas);
    if (!(isFinite(n) && n >= 1)) {
      var anterior = pfLeerMetaFotografia_(cfg);
      n = (anterior && anterior.meta && anterior.meta.replicas) || PF_REPLICAS_POR_DEFECTO;
    }
    var rep = { replicas: Math.round(n) };
    origen.busquedaLocal = !!cfg.usarBusquedaLocal;
    // El horario con que se generó: para avisar después qué cambió desde entonces.
    origen.bloques = bloquesFotoDados || catalogo.bloquesPorParalelo;
    origen.replicas = rep.replicas;
    pfEscribirFotografia_(resultado.fotografia, cfg, origen);
    var textoEstimacion = "";
    try {
      textoEstimacion = pfEscribirEstimacion_(cfg, resultado.ocupacion, rep.replicas);
    } catch (eEst) {
      textoEstimacion = "No pude escribir la estimación: " + eEst.message;
    }
    var textoFiltro = "";
    try {
      pfPintarExcluidas_(cfg, horario, catalogo.excluidas || []);
      textoFiltro = pfTextoFiltroAsignaturas_(cfg, catalogo, pfDemandaSinParalelo_(datosMatricula, catalogo, cfg), rep.replicas);
    } catch (eFil) {
      textoFiltro = "No pude marcar las asignaturas fuera de la lista: " + eFil.message;
    }

    return {
      omitida: false,
      busquedaLocal: !!cfg.usarBusquedaLocal,
      resumen: pfArmarResumen_(catalogo, resultado.ocupacion, estado, rep.replicas, !!cfg.usarBusquedaLocal, 8, resultado.fotografia),
      ventanasPorAlumno: estado.conCarga ? estado.totVentanaCruda / estado.conCarga : 0,
      desbalance: pfDesbalancePromedio_(catalogo, resultado.ocupacion),
      segundos: Math.round((new Date().getTime() - inicio) / 100) / 10,
      conCarga: estado.conCarga,
      choques: estado.totChoques,
      fo: razones.foTotal,
      semilla: cfg.semilla,
      replicas: rep.replicas,
      estimacion: textoEstimacion,
      filtro: textoFiltro
    };
  } finally {
    if (candado) candado.releaseLock();
  }
}

/**
 * Celdas de HorariosYSalas cuyo curso no está en la lista del semestre: se
 * pintan de este color con una nota. Lo que se pintó queda anotado en una hoja
 * oculta con el fondo y la nota que había, para devolverlos cuando la
 * asignatura se agregue a la lista (o se regenere sin lista).
 */
var PF_COLOR_EXCLUIDA = "#d9d2e9";          // lila: la asignatura no está en la lista del semestre
var PF_COLOR_PARALELO_DUDOSO = "#c9daf8";   // azul: el paralelo no está en la hoja de cursos
var PF_HOJA_EXCLUIDAS = "_Excluidas";

function pfPintarExcluidas_(cfg, datosHorario, excluidas) {
  var hoja = pfHoja_(cfg.hojaHorarios);
  var rango = pfRangoGrilla_(hoja, datosHorario);
  var colores = rango.getBackgrounds(), notas = rango.getNotes();
  var previoMarcas = pfLeerFormatoPrevio_();
  var cambio = false;
  var fijar = function (f, c, color, nota) {
    if (!colores[f] || c >= colores[f].length) return;
    colores[f][c] = color; notas[f][c] = nota; cambio = true;
    // Si hay marcas de choques puestas, su copia guardada también: así "Quitar marcas" no borra esto.
    if (previoMarcas && previoMarcas.colores[f] && c < previoMarcas.colores[f].length) {
      previoMarcas.colores[f][c] = color; previoMarcas.notas[f][c] = nota;
    }
  };

  // 1. Devolver lo pintado la vez anterior (si nadie le cambió el color entre medio).
  var reg = pfHojaOpcional_(PF_HOJA_EXCLUIDAS);
  if (reg && reg.getLastRow() >= 2) {
    var anteriores = reg.getRange(2, 1, reg.getLastRow() - 1, 4).getValues();
    for (var a = 0; a < anteriores.length; a++) {
      var f0 = Number(anteriores[a][0]), c0 = Number(anteriores[a][1]);
      var actual = colores[f0] && colores[f0][c0];
      if (actual === PF_COLOR_EXCLUIDA || actual === PF_COLOR_PARALELO_DUDOSO) {
        fijar(f0, c0, anteriores[a][2] || "#ffffff", pfTexto_(anteriores[a][3]));
      }
    }
  }

  // 2. Pintar las de ahora, anotando lo que había.
  var registro = [["fila", "columna", "fondo", "nota"]];
  var nombre = cfg.hojaAsignaturasUsada || "la lista de asignaturas";
  for (var i = 0; i < excluidas.length; i++) {
    var ex = excluidas[i];
    registro.push([ex.fila, ex.columna, colores[ex.fila][ex.columna], notas[ex.fila][ex.columna]]);
    fijar(ex.fila, ex.columna, ex.motivo === "paralelo" ? PF_COLOR_PARALELO_DUDOSO : PF_COLOR_EXCLUIDA, pfNotaExcluida_(cfg, ex));
  }
  if (cambio) {
    rango.setBackgrounds(colores);
    rango.setNotes(notas);
    if (previoMarcas) pfGuardarFormatoPrevio_(previoMarcas.colores, previoMarcas.notas);
  }
  if (!reg) {
    reg = pfLibro_().insertSheet(PF_HOJA_EXCLUIDAS);
    reg.hideSheet();
    pfOlvidarHojas_();
  }
  reg.clear();
  reg.getRange(1, 1, registro.length, 4).setValues(registro);
}

/** Nota para una celda que quedó fuera de la simulación, según el motivo. */
function pfNotaExcluida_(cfg, ex) {
  if (ex.motivo === "paralelo") {
    var nombre = ((cfg.nombresAsignaturas || {})[ex.curso]) || "";
    return ex.texto + (nombre ? " (" + nombre + ")" : "") + " no está en " + cfg.hojaCursos + " (columna " + cfg.columnaParaleloCursos +
      "): quizás no se dicte. No se considera en la simulación de choques.";
  }
  return ex.texto + " no está en " + (cfg.hojaAsignaturasUsada || "la lista de asignaturas") +
    ": no se considera en la simulación de choques.";
}

/**
 * Cuántos alumnos simulados piden asignaturas de la lista que no tienen ningún
 * paralelo en el horario: no hay dónde ubicarlos. [{ curso, pedidos }]
 */
function pfDemandaSinParalelo_(datosMatricula, catalogo, cfg) {
  if (!cfg.asignaturasSemestre || !cfg.asignaturasSemestre.length) return [];
  var lista = {};
  for (var i = 0; i < cfg.asignaturasSemestre.length; i++) lista[cfg.asignaturasSemestre[i]] = true;
  var pedidos = {};
  for (var r = 1; r < datosMatricula.length; r++) {
    var materias = pfTexto_((datosMatricula[r] || [])[1]).split(","), vistos = {};
    for (var j = 0; j < materias.length; j++) {
      var curso = pfNormalizarCurso_(materias[j], lista, cfg.corregirSiglasConGuion);
      if (!curso || vistos[curso] || !lista[curso] || catalogo.setAsignaturas[curso]) continue;
      vistos[curso] = true;
      pedidos[curso] = (pedidos[curso] || 0) + 1;
    }
  }
  var descartados = {};
  (catalogo.excluidas || []).forEach(function (e) {
    if (e.motivo !== "paralelo") return;
    if (!descartados[e.curso]) descartados[e.curso] = {};
    descartados[e.curso][e.paralelo] = true;
  });
  var salida = [];
  for (var k in lista) {
    if (catalogo.setAsignaturas[k]) continue;
    salida.push({ curso: k, pedidos: pedidos[k] || 0,
                  paralelosFuera: descartados[k] ? Object.keys(descartados[k]).sort() : [] });
  }
  salida.sort(function (x, y) { return y.pedidos - x.pedidos || (x.curso < y.curso ? -1 : 1); });
  return salida;
}

/** Texto del aviso de regeneración sobre el filtro de asignaturas. */
function pfTextoFiltroAsignaturas_(cfg, catalogo, sinParalelo, replicas) {
  if (!cfg.asignaturasSemestre || !cfg.asignaturasSemestre.length) {
    return "No encontré la hoja de asignaturas del semestre: se simuló con todo lo que hay en " + cfg.hojaHorarios + ".";
  }
  var R = replicas || 1;
  var fuera = {}, dudosos = {};
  (catalogo.excluidas || []).forEach(function (e) {
    if (e.motivo === "paralelo") {
      if (!dudosos[e.curso]) dudosos[e.curso] = {};
      dudosos[e.curso][e.paralelo.slice(-2).replace(/^0/, "")] = true;
    } else {
      fuera[e.texto.replace(/-[^-]*$/, "")] = true;
    }
  });
  var nombresFuera = Object.keys(fuera).sort();
  var cursosDudosos = Object.keys(dudosos).sort();
  var t = "Simulación con las asignaturas de " + cfg.hojaAsignaturasUsada + " (" + catalogo.asignaturas.length +
    " con paralelos en el horario).";
  if (nombresFuera.length) {
    t += "\nNo están en " + cfg.hojaAsignaturasUsada + ", pintadas en lila (" + nombresFuera.length + "): " +
      nombresFuera.slice(0, 8).join(", ") + (nombresFuera.length > 8 ? "…" : "") + ".";
  }
  if (cursosDudosos.length) {
    var nDudosos = 0;
    cursosDudosos.forEach(function (k) { nDudosos += Object.keys(dudosos[k]).length; });
    t += "\nParalelos que no están en " + cfg.hojaCursos + " (quizás no se dicten), pintados en azul (" + nDudosos + "): " +
      cursosDudosos.slice(0, 10).map(function (k) { return k + " [" + Object.keys(dudosos[k]).sort().join(",") + "]"; }).join(", ") +
      (cursosDudosos.length > 10 ? "…" : "") + ".";
  }
  if (sinParalelo.length) {
    var conFuera = sinParalelo.filter(function (s) { return s.paralelosFuera.length; });
    var sinNada = sinParalelo.filter(function (s) { return !s.paralelosFuera.length; });
    var lista = function (l) {
      return l.slice(0, 8).map(function (s) { return s.curso + (s.pedidos ? " (" + pfFmt_(s.pedidos / R) + " alumnos)" : ""); }).join(", ") +
        (l.length > 8 ? "…" : "");
    };
    if (conFuera.length) {
      t += "\n⚠ Quedaron sin ningún paralelo en la simulación porque los del horario no están en " + cfg.hojaCursos +
        " (" + conFuera.length + "): " + lista(conFuera) + ". Sus choques no se están contando.";
    }
    if (sinNada.length) {
      t += "\nEn " + cfg.hojaAsignaturasUsada + " sin paralelo en el horario (" + sinNada.length + "): " + lista(sinNada) + ".";
    }
  }
  return t;
}

/** "R" -> 18. */
function pfNumeroColumna_(letras) {
  var t = pfTexto_(letras).toUpperCase(), n = 0;
  if (!/^[A-Z]{1,3}$/.test(t)) return 0;
  for (var i = 0; i < t.length; i++) n = n * 26 + (t.charCodeAt(i) - 64);
  return n;
}

/**
 * Valores para la columna de estimación: uno por fila de la hoja de cursos
 * (sin el encabezado); "" donde la fotografía no conoce el paralelo. Pura,
 * para poder probarla. Devuelve también los paralelos del horario que no están
 * en la hoja.
 */
function pfEstimacionesPorFila_(paralelosEnHoja, ocupacion, replicas) {
  var R = replicas || 1, usados = {}, valores = [], conDato = 0;
  for (var i = 0; i < paralelosEnHoja.length; i++) {
    var id = pfNormalizarParalelo_(paralelosEnHoja[i]);
    if (id && ocupacion.hasOwnProperty(id)) {
      valores.push([Math.round(ocupacion[id] / R)]);
      usados[id] = true;
      conDato++;
    } else {
      valores.push([""]);
    }
  }
  var fuera = [];
  for (var p in ocupacion) if (!usados[p] && ocupacion[p] > 0) fuera.push(p);
  return { valores: valores, conDato: conDato, fuera: fuera.sort() };
}

/**
 * Tramos de filas consecutivas que cumplen `incluir` y comparten `clave`:
 * [{ desde, largo, clave }]. Sirve para escribir con pocas llamadas en vez de
 * celda por celda.
 */
function pfTramos_(n, incluir, clave) {
  var tramos = [], actual = null;
  for (var i = 0; i < n; i++) {
    if (!incluir(i)) { actual = null; continue; }
    var k = clave ? clave(i) : "";
    if (actual && actual.clave === k && actual.desde + actual.largo === i) actual.largo++;
    else { actual = { desde: i, largo: 1, clave: k }; tramos.push(actual); }
  }
  return tramos;
}

var PF_HOJA_RESPALDO_ESTIMACION = "_EstimacionOriginal";

/**
 * Respaldo de las fórmulas originales de la columna de estimación, por
 * paralelo, en notación R1C1 (no depende de la fila). Se crea la primera vez
 * que se escribe y no se vuelve a tocar: es lo que usa "Restaurar".
 */
function pfLeerRespaldoEstimacion_() {
  var hoja = pfHojaOpcional_(PF_HOJA_RESPALDO_ESTIMACION);
  if (!hoja || hoja.getLastRow() < 2) return null;
  var filas = hoja.getRange(2, 1, hoja.getLastRow() - 1, 2).getValues();
  var porParalelo = {}, frecuencia = {}, plantilla = "", mayor = 0;
  for (var i = 0; i < filas.length; i++) {
    var p = pfTexto_(filas[i][0]), f = pfTexto_(filas[i][1]);
    if (!f) continue;
    if (p) porParalelo[p] = f;
    frecuencia[f] = (frecuencia[f] || 0) + 1;
    if (frecuencia[f] > mayor) { mayor = frecuencia[f]; plantilla = f; }
  }
  return { porParalelo: porParalelo, plantilla: plantilla };
}

function pfGuardarRespaldoEstimacion_(paralelos, formulasR1C1) {
  var filas = [["paralelo", "fórmula original (R1C1)"]];
  for (var i = 0; i < paralelos.length; i++) {
    if (formulasR1C1[i]) filas.push([pfTexto_(paralelos[i]), formulasR1C1[i]]);
  }
  if (filas.length < 2) return false;
  var ss = pfLibro_();
  var hoja = ss.insertSheet(PF_HOJA_RESPALDO_ESTIMACION);
  hoja.hideSheet();
  pfOlvidarHojas_();
  // Como texto: con un apóstrofo la hoja no intenta evaluar las fórmulas.
  hoja.getRange(1, 1, filas.length, 2).setValues(filas.map(function (f, k) {
    return k === 0 ? f : [f[0], "'" + f[1]];
  }));
  return true;
}

function pfFormulaOriginal_(respaldo, paralelo) {
  if (!respaldo) return "";
  return respaldo.porParalelo[pfTexto_(paralelo)] || respaldo.plantilla || "";
}

/**
 * Escribe la estimación en la hoja de cursos. Devuelve un texto para el aviso.
 * - Solo si el encabezado de la columna es el configurado (o está vacío).
 * - Antes de reemplazar fórmulas por primera vez, las respalda.
 * - Solo escribe donde la fotografía tiene el paralelo; en las demás filas deja
 *   (o devuelve) la fórmula original.
 */
function pfEscribirEstimacion_(cfg, ocupacion, replicas) {
  var hoja = pfHojaOpcional_(cfg.hojaCursos);
  if (!hoja) return "No escribí la estimación: no encontré la hoja " + cfg.hojaCursos + ".";
  var colP = pfNumeroColumna_(cfg.columnaParaleloCursos), colE = pfNumeroColumna_(cfg.columnaEstimacion);
  if (!colP || !colE) return "No escribí la estimación: revisa las columnas configuradas.";
  var ultima = hoja.getLastRow();
  if (ultima < 2) return "No escribí la estimación: " + cfg.hojaCursos + " no tiene paralelos.";

  var encabezado = pfTexto_(hoja.getRange(1, colE).getValue());
  if (encabezado && encabezado !== cfg.encabezadoEstimacion) {
    return "No escribí la estimación: la columna " + cfg.columnaEstimacion + " de " + cfg.hojaCursos +
      " tiene \"" + encabezado + "\", no \"" + cfg.encabezadoEstimacion + "\".";
  }
  var n = ultima - 1;
  var paralelos = hoja.getRange(2, colP, n, 1).getValues().map(function (r) { return r[0]; });
  var formulas = hoja.getRange(2, colE, n, 1).getFormulasR1C1().map(function (r) { return r[0]; });

  var respaldo = pfLeerRespaldoEstimacion_();
  var respaldada = false;
  if (!respaldo && pfGuardarRespaldoEstimacion_(paralelos, formulas)) {
    respaldo = pfLeerRespaldoEstimacion_();
    respaldada = true;
  }

  var est = pfEstimacionesPorFila_(paralelos, ocupacion, replicas);
  var tieneDato = function (i) { return est.valores[i][0] !== ""; };

  var tramosValor = pfTramos_(n, tieneDato);
  for (var t = 0; t < tramosValor.length; t++) {
    var tr = tramosValor[t];
    hoja.getRange(2 + tr.desde, colE, tr.largo, 1).setValues(est.valores.slice(tr.desde, tr.desde + tr.largo));
  }
  // Filas sin estimación simulada que ya no tienen su fórmula: se les devuelve.
  var devolver = function (i) { return !tieneDato(i) && !formulas[i] && !!pfFormulaOriginal_(respaldo, paralelos[i]); };
  var tramosFormula = pfTramos_(n, devolver, function (i) { return pfFormulaOriginal_(respaldo, paralelos[i]); });
  for (var u = 0; u < tramosFormula.length; u++) {
    var tf = tramosFormula[u];
    hoja.getRange(2 + tf.desde, colE, tf.largo, 1).setFormulaR1C1(tf.clave);
  }
  if (!encabezado) hoja.getRange(1, colE).setValue(cfg.encabezadoEstimacion);

  var sinDato = n - est.conDato;
  return "Estimación escrita en " + cfg.hojaCursos + "!" + cfg.columnaEstimacion + " para " + est.conDato +
    " paralelos" + (sinDato ? "; " + sinDato + " filas sin datos en la fotografía conservan su fórmula" : "") + "." +
    (respaldada ? " Las fórmulas originales quedaron respaldadas (Panel de horario > Restaurar estimación original)." : "") +
    (est.fuera.length ? " " + est.fuera.length + " paralelos del horario no están en " + cfg.hojaCursos +
      " (" + est.fuera.slice(0, 5).join(", ") + (est.fuera.length > 5 ? "…" : "") + ")." : "");
}

/** Frase corta para el mensaje de mover, a partir del texto de pfEscribirEstimacion_. */
function pfResumenEstimacion_(cfg, texto) {
  if (!texto) return "";
  if (texto.indexOf("Estimación escrita") === 0) return " Estimación actualizada en " + cfg.hojaCursos + "!" + cfg.columnaEstimacion + ".";
  return " " + texto;
}

/** Menú: devuelve a la columna de estimación sus fórmulas originales. */
function pfRestaurarEstimacion() {
  pfEmpezar_();
  var cfg = pfLeerConfig_();
  var ui = SpreadsheetApp.getUi();
  var respaldo = pfLeerRespaldoEstimacion_();
  if (!respaldo) { ui.alert("No hay respaldo de la estimación original: nunca se escribió encima."); return; }
  var hoja = pfHoja_(cfg.hojaCursos);
  var colP = pfNumeroColumna_(cfg.columnaParaleloCursos), colE = pfNumeroColumna_(cfg.columnaEstimacion);
  var n = hoja.getLastRow() - 1;
  if (n < 1) return;
  var paralelos = hoja.getRange(2, colP, n, 1).getValues().map(function (r) { return r[0]; });
  var tramos = pfTramos_(n, function (i) { return !!pfFormulaOriginal_(respaldo, paralelos[i]); },
                            function (i) { return pfFormulaOriginal_(respaldo, paralelos[i]); });
  for (var t = 0; t < tramos.length; t++) {
    hoja.getRange(2 + tramos[t].desde, colE, tramos[t].largo, 1).setFormulaR1C1(tramos[t].clave);
  }
  ui.alert("Listo: la columna " + cfg.columnaEstimacion + " de " + cfg.hojaCursos +
    " volvió a sus fórmulas originales. La próxima regeneración la vuelve a llenar con la estimación simulada.");
}

/** Menú: pregunta las réplicas y regenera siempre, aunque esté al día. */
function pfRegenerarFotografia() {
  pfEmpezar_();
  PF_MEMO.listasFrescas = true;
  var cfg = pfLeerConfig_();
  var eleccion = pfPreguntarRegeneracionUi_(cfg, "");
  if (eleccion === null) return null;
  cfg = pfFijarMejoraLocal_(cfg, eleccion.busquedaLocal);
  var info = pfRegenerarFotografia_(cfg, null, true, eleccion.replicas);
  var R = info.replicas || 1;
  var cabecera = "Fotografía regenerada en " + info.segundos + " s · " + R + " réplicas · semilla " + cfg.semilla +
    " · FO " + (Math.round(info.fo * 1000) / 1000) + " (" + info.conCarga + " alumnos y " + info.choques + " choques simulados)";
  pfMostrarResumenUi_(info.resumen, "Fotografía regenerada", [cabecera, info.filtro, info.estimacion],
    "Fotografía regenerada en " + info.segundos + " s.\n\n" +
    "Réplicas del semestre: " + R + "\n" +
    "Alumnos con carga: " + pfFmt_(info.conCarga / R) + " por semestre (" + info.conCarga + " simulados)\n" +
    "Choques: " + pfFmt_(info.choques / R) + " por semestre (" + info.choques + " simulados)\n" +
    pfTextoModo_(info) + "\n" +
    "FO: " + (Math.round(info.fo * 1000) / 1000) + "\n" +
    "Semilla: " + cfg.semilla);
  return info;
}

/**
 * Cambia las réplicas de la fotografía guardada sin regenerarla: solo afectan
 * cómo se muestran las cifras. El aviso se recalcula con las filas de la propia
 * fotografía, que son las de PREDICCION cuando se generó.
 */
function pfFijarReplicas_(cfg, n) {
  var hoja = pfHoja_(cfg.hojaFotografia);
  var meta = {};
  try { meta = JSON.parse(pfTexto_(hoja.getRange(1, 3).getValue())) || {}; } catch (e) { meta = {}; }
  meta.replicas = n;
  delete meta.avisoReplicas; // lo dejaban versiones anteriores
  hoja.getRange(1, 3).setValue(JSON.stringify(meta));
  pfOlvidarMeta_();
  return meta;
}

/** Panel: lo que el formulario de regenerar necesita cuando se abre a mano. */
function pfDatosRegenerar() {
  pfEmpezar_();
  var cfg = pfLeerConfig_();
  return { replicas: pfSugerenciaReplicas_(cfg), busquedaLocal: !!cfg.usarBusquedaLocal };
}

/** Panel: profesores para el selector "¿Quién dicta este paralelo?". */
function pfListaProfesores() {
  pfEmpezar_();
  var cfg = pfLeerConfig_();
  var datos = pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
  return pfListaProfesores_(pfRecursos_(datos, pfConstruirCatalogo_(datos, cfg), cfg.horasMallas));
}

/**
 * Fila de la hoja de cursos para un paralelo (1-based), cruzando por la columna
 * del paralelo. 0 si no está.
 */
function pfFilaDeCurso_(valoresParalelos, paralelo) {
  for (var i = 0; i < valoresParalelos.length; i++) {
    if (pfNormalizarParalelo_(valoresParalelos[i][0]) === paralelo) return i + 2;
  }
  return 0;
}

/**
 * Panel: guarda el profesor de un paralelo en la columna Profesores de la hoja
 * de cursos (H en CursosYProfes), que es de donde la grilla lo toma.
 * p = { paralelo, nombre, reemplazar }
 */
function pfAsignarProfesor(p) {
  pfEmpezar_();
  var candado = null;
  try { candado = LockService.getDocumentLock(); } catch (e) { candado = null; }
  if (candado && !candado.tryLock(30000)) return { error: "Otra persona está modificando la planilla. Intenta de nuevo." };
  try {
    var cfg = pfLeerConfig_();
    var hoja = pfHojaOpcional_(cfg.hojaCursos);
    if (!hoja) return { error: "No encontré la hoja " + cfg.hojaCursos + "." };
    var colP = pfNumeroColumna_(cfg.columnaParaleloCursos), colH = pfNumeroColumna_(cfg.columnaProfesorCursos);
    var ultima = hoja.getLastRow();
    if (ultima < 2) return { error: cfg.hojaCursos + " no tiene paralelos." };
    var fila = pfFilaDeCurso_(hoja.getRange(2, colP, ultima - 1, 1).getValues(), p.paralelo);
    if (!fila) {
      return { error: p.paralelo + " no está en " + cfg.hojaCursos + " (columna " + cfg.columnaParaleloCursos +
        "): agrégalo ahí primero." };
    }
    var celda = hoja.getRange(fila, colH);
    if (celda.getFormula()) return { error: "La celda " + cfg.columnaProfesorCursos + fila + " tiene una fórmula: no la sobrescribo." };
    var actual = pfTexto_(celda.getValue());
    var nombre = pfTexto_(p.nombre).toUpperCase();
    if (actual && actual.toUpperCase() !== nombre && !p.reemplazar) {
      return { confirmar: true, actual: actual,
               error: p.paralelo + " ya tiene a " + actual + " en " + cfg.hojaCursos + "." };
    }
    celda.setValue(nombre);
    // La grilla lo toma por fórmula: que se recalcule antes de volver a leerla. Si esto
    // fallara, el valor ya quedó guardado, así que no se informa como error.
    try { SpreadsheetApp.flush(); } catch (eFlush) { /* nada */ }
    return { ok: true, mensaje: nombre + " quedó como profesor de " + p.paralelo + " en " + cfg.hojaCursos + "!" +
      cfg.columnaProfesorCursos + fila + "." };
  } finally {
    if (candado) candado.releaseLock();
  }
}

/** Panel: el texto de ayuda de réplicas, solo cuando se abre "Cambiar". */
function pfTextoReplicas() {
  pfEmpezar_();
  return pfSugerenciaReplicas_(pfLeerConfig_()).texto;
}

/** Panel: corrige las réplicas sin regenerar. */
function pfCambiarReplicas(valor) {
  pfEmpezar_();
  var n = pfLeerReplicas_(valor, null);
  if (n === null) return { error: "Las réplicas tienen que ser un número entero entre 1 y 1000." };
  var cfg = pfLeerConfig_();
  var leida = pfLeerMetaFotografia_(cfg);
  if (!leida || !leida.marca) return { error: "Todavía no hay fotografía del semestre." };
  var meta = pfFijarReplicas_(cfg, n);
  return { ok: true, replicas: n };
}

/** Panel: regenera con las réplicas que se escribieron en el panel, solo si hace falta. */
function pfRegenerarDesdePanel(replicas, busquedaLocal, forzar) {
  pfEmpezar_();
  PF_MEMO.listasFrescas = true;
  var n = pfLeerReplicas_(replicas, null);
  if (n === null) return { error: "Las réplicas tienen que ser un número entero entre 1 y 1000." };
  var cfg = pfFijarMejoraLocal_(pfLeerConfig_(), busquedaLocal);
  var info = pfRegenerarFotografia_(cfg, null, !!forzar, n);
  // En una línea: el panel no puede recibir saltos de línea en su código.
  if (!info.omitida) info.textoModo = pfTextoModo_(info).split("\n").join(" · ");
  return info;
}

function pfEscribirFotografia_(fotografia, cfg, origen) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var hoja = ss.getSheetByName(cfg.hojaFotografia);
  if (!hoja) {
    hoja = ss.insertSheet(cfg.hojaFotografia);
    hoja.hideSheet();
  }
  hoja.clear();
  var meta = {};
  for (var k in (origen || {})) meta[k] = origen[k];
  // Sello en milisegundos: la marca de B1 solo tiene segundos, y las claves de
  // caché no deben confundir dos fotografías generadas en el mismo segundo.
  meta.generada = new Date().getTime();
  var filas = [["paralelos"]];
  for (var i = 0; i < fotografia.length; i++) filas.push([fotografia[i].join(",")]);
  hoja.getRange(1, 1, filas.length, 1).setValues(filas);
  hoja.getRange(1, 2, 1, 2).setValues([[
    "Generada el " + new Date() + " con semilla " + cfg.semilla,
    JSON.stringify(meta)
  ]]);
  pfOlvidarHojas_();
  pfOlvidarMeta_();
  var nueva = pfLeerMetaFotografia_(cfg);
  if (nueva) pfGuardarFotoCache_(pfCache_(), nueva.sello, fotografia);
}

/**
 * La fotografía son 25.700 filas: leerlas de la hoja es lo más caro de cambiar
 * de curso. Se guarda también en el caché, comprimida (cada paralelo pasa a un
 * código de 2 caracteres, ~300 KB) y repartida en trozos de menos de 100 KB,
 * bajo el sello de la fotografía: si esta cambia, las claves cambian solas.
 */
var PF_FOTO_TROZO = 90000;
var PF_FOTO_MAX_TROZOS = 16;

function pfClavesFoto_(sello) {
  var base = "PF_FOTO|" + pfHash_(pfTexto_(sello)) + pfTexto_(sello).length.toString(36) + "|";
  var claves = [base + "n"];
  for (var i = 0; i < PF_FOTO_MAX_TROZOS; i++) claves.push(base + i);
  return claves;
}

function pfCodificarFotografia_(fotografia) {
  var ids = {}, lista = [];
  for (var i = 0; i < fotografia.length; i++) {
    for (var j = 0; j < fotografia[i].length; j++) {
      var p = fotografia[i][j];
      if (!(p in ids)) { ids[p] = lista.length; lista.push(p); }
    }
  }
  var ancho = lista.length <= 1296 ? 2 : 3;
  var relleno = ancho === 2 ? "00" : "000";
  var filas = new Array(fotografia.length);
  for (var r = 0; r < fotografia.length; r++) {
    var t = "";
    for (var k = 0; k < fotografia[r].length; k++) {
      var cod = ids[fotografia[r][k]].toString(36);
      t += relleno.slice(cod.length) + cod;
    }
    filas[r] = t;
  }
  return "PF1;" + ancho + ";" + fotografia.length + ";" + lista.join(",") + "\n" + filas.join(",");
}

function pfDecodificarFotografia_(texto) {
  if (!texto || texto.slice(0, 4) !== "PF1;") return null;
  var salto = texto.indexOf("\n");
  var cab = texto.slice(4, salto).split(";");
  var ancho = Number(cab[0]), n = Number(cab[1]);
  var lista = cab.slice(2).join(";").split(",");
  var filas = texto.slice(salto + 1).split(",");
  if (filas.length !== n) return null;
  var fotografia = new Array(n);
  for (var i = 0; i < n; i++) {
    var f = filas[i], l = [];
    for (var j = 0; j < f.length; j += ancho) {
      var p = lista[parseInt(f.substr(j, ancho), 36)];
      if (p === undefined) return null;
      l.push(p);
    }
    fotografia[i] = l;
  }
  return fotografia;
}

function pfGuardarFotoCache_(cache, sello, fotografia) {
  if (!cache || !sello) return;
  var texto = pfCodificarFotografia_(fotografia);
  var trozos = Math.ceil(texto.length / PF_FOTO_TROZO);
  if (trozos > PF_FOTO_MAX_TROZOS) return;
  var claves = pfClavesFoto_(sello), valores = {};
  valores[claves[0]] = String(trozos);
  for (var i = 0; i < trozos; i++) valores[claves[i + 1]] = texto.slice(i * PF_FOTO_TROZO, (i + 1) * PF_FOTO_TROZO);
  try {
    if (typeof cache.putAll === "function") cache.putAll(valores, 21600);
    else for (var k in valores) cache.put(k, valores[k], 21600);
  } catch (e) { /* sin caché, se seguirá leyendo de la hoja */ }
  if (PF_MEMO.cacheLocal) for (var k2 in valores) PF_MEMO.cacheLocal[k2] = valores[k2];
}

function pfLeerFotoCache_(cache, sello) {
  if (!cache || !sello) return null;
  var claves = pfClavesFoto_(sello);
  pfCachePrecargar_(cache, claves);
  var n = Number(pfCacheGet_(cache, claves[0]));
  if (!(n >= 1)) return null;
  var partes = [];
  for (var i = 0; i < n; i++) {
    var t = pfCacheGet_(cache, claves[i + 1]);
    if (t === null || t === undefined) return null;
    partes.push(t);
  }
  return pfDecodificarFotografia_(partes.join(""));
}

function pfLeerFotografia_(cfg) {
  var leida = pfLeerMetaFotografia_(cfg);
  var cache = pfCache_();
  if (leida && leida.sello) {
    var enCache = pfLeerFotoCache_(cache, leida.sello);
    if (enCache) return enCache;
  }
  var hoja = pfHojaOpcional_(cfg.hojaFotografia);
  if (!hoja) return null;
  var ultima = hoja.getLastRow();
  if (ultima < 2) return null;
  var valores = hoja.getRange(2, 1, ultima - 1, 1).getValues();
  var fotografia = [];
  for (var i = 0; i < valores.length; i++) {
    var texto = pfTexto_(valores[i][0]);
    fotografia.push(texto ? texto.split(",") : []);
  }
  if (leida && leida.sello) pfGuardarFotoCache_(cache, leida.sello, fotografia);
  return fotografia;
}

/** djb2 sobre un texto. Solo para armar claves de caché, no es criptográfico. */
function pfHash_(texto) {
  var h = 5381;
  for (var i = 0; i < texto.length; i++) h = ((h << 5) + h + texto.charCodeAt(i)) | 0;
  return (h >>> 0).toString(36);
}

/**
 * Huella de lo que determina el estado agregado: qué bloques ocupa cada paralelo,
 * qué fotografía está cargada y con qué ventana ideal se mide. Si algo de eso
 * cambia, la clave cambia y el caché viejo simplemente deja de encontrarse.
 */
function pfHuellaEstado_(catalogo, marcaFotografia, cfg) {
  return "PF_ESTADO|" + pfHash_(JSON.stringify(catalogo.bloquesPorParalelo) + "|" +
    pfTexto_(marcaFotografia) + "|" + cfg.ventanaIdeal);
}

function pfMarcaFotografia_(cfg) {
  var leida = pfLeerMetaFotografia_(cfg);
  return leida ? leida.sello : "";
}

/** CacheService del documento, o null si no hay (p. ej. ejecutado fuera de la planilla). */
function pfCache_() {
  try { return CacheService.getDocumentCache(); } catch (e) { return null; }
}

function pfCacheGet_(cache, clave) {
  if (PF_MEMO.cacheLocal && clave in PF_MEMO.cacheLocal) return PF_MEMO.cacheLocal[clave];
  if (!cache) return null;
  try { return cache.get(clave); } catch (e) { return null; }
}

/**
 * Trae varias claves del caché en una sola llamada y las deja a mano para los
 * pfCacheGet_ siguientes de esta ejecución (las que no están quedan como null).
 */
function pfCachePrecargar_(cache, claves) {
  if (!cache) return;
  if (!PF_MEMO.cacheLocal) PF_MEMO.cacheLocal = {};
  var faltan = [];
  for (var i = 0; i < claves.length; i++) if (!(claves[i] in PF_MEMO.cacheLocal)) faltan.push(claves[i]);
  if (!faltan.length) return;
  var encontrados = {};
  try {
    if (typeof cache.getAll === "function") {
      encontrados = cache.getAll(faltan) || {};
    } else {
      for (var j = 0; j < faltan.length; j++) {
        var v = cache.get(faltan[j]);
        if (v !== null && v !== undefined) encontrados[faltan[j]] = v;
      }
    }
  } catch (e) {
    return;
  }
  for (var k = 0; k < faltan.length; k++) {
    PF_MEMO.cacheLocal[faltan[k]] = (faltan[k] in encontrados) ? encontrados[faltan[k]] : null;
  }
}

/** Por defecto seis horas, el máximo. Las claves llevan huella, así que nunca sirven algo viejo. */
function pfCachePut_(cache, clave, texto, segundos) {
  if (PF_MEMO.cacheLocal) PF_MEMO.cacheLocal[clave] = texto;
  if (!cache) return;
  try { cache.put(clave, texto, segundos || 21600); } catch (e) { /* valor muy grande o caché lleno: se sigue sin él */ }
}

/**
 * Arma el contexto para una llamada del panel o del menú.
 * Con autoRegenerar, una fotografía vieja se regenera aquí mismo; sin él, se
 * lanza un error (el panel no llega a este caso: pregunta antes).
 */
function pfContextoVivo_(opciones) {
  var cfg = pfLeerConfig_();
  var datosHorario = pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
  return pfContextoDesdeHorario_(cfg, datosHorario, opciones);
}

/**
 * Lo mismo que pfContextoVivo_, para quien ya leyó la grilla.
 *
 * El estado agregado (totales e histogramas sobre los ~23.000 alumnos
 * simulados) se guarda en CacheService bajo una huella del horario y la
 * fotografía. La fotografía en sí no cabe en el caché (100 KB por clave) y se
 * relee de la hoja, que es una sola lectura de rango.
 */
function pfContextoDesdeHorario_(cfg, datosHorario, opciones) {
  var op = opciones || {};
  var catalogo = op.catalogo || pfConstruirCatalogo_(datosHorario, cfg);
  if (!op.revisado) {
    var revision = pfRevisarFotografia_(cfg, catalogo, false);
    if (!revision.alDia) {
      if (!op.autoRegenerar) {
        throw new Error("La fotografía no está al día (" + revision.motivo + "). " +
          "Usa Panel de horario > Regenerar fotografía del semestre.");
      }
      pfRegenerarFotografia_(cfg, datosHorario, false, op.replicas);
    }
  }
  var recursos = pfRecursos_(datosHorario, catalogo, cfg.horasMallas);
  var fotografia = pfLeerFotografia_(cfg);
  if (!fotografia) {
    throw new Error("Todavía no hay fotografía del semestre. " +
      "Usa Panel de horario > Regenerar fotografía del semestre.");
  }
  var leida = pfLeerMetaFotografia_(cfg) || { marca: "", meta: null, sello: "" };
  var meta = leida.meta || {};

  var ctx = pfContexto_(catalogo, fotografia, cfg, recursos);
  ctx.avisosForma = pfValidarColumnas_(datosHorario);
  ctx.replicas = meta.replicas || PF_REPLICAS_POR_DEFECTO;
  ctx.busquedaLocal = (typeof meta.busquedaLocal === "boolean") ? meta.busquedaLocal : !!cfg.usarBusquedaLocal;
  ctx.bloquesFoto = meta.bloques || null;

  var clave = pfHuellaEstado_(catalogo, leida.sello, cfg);
  ctx.claveEstado = clave;
  var cache = pfCache_();
  var guardado = pfCacheGet_(cache, clave);
  if (guardado) {
    try { ctx.estado = JSON.parse(guardado); ctx.estadoDesdeCache = true; } catch (e2) { ctx.estado = null; }
  }
  if (!ctx.estado) {
    ctx.estado = pfEstadoDesdeFotografia_(fotografia, catalogo.bloquesPorParalelo, cfg.ventanaIdeal);
    ctx.estadoDesdeCache = false;
    pfCachePut_(cache, clave, JSON.stringify(ctx.estado));
  }
  return ctx;
}

/** Sirve el panel esté embebido en este archivo o en un PF_Panel.html aparte. */
function pfPanelHtml_() {
  if (typeof PF_PANEL_HTML !== "undefined") {
    return HtmlService.createHtmlOutput(PF_PANEL_HTML);
  }
  return HtmlService.createHtmlOutputFromFile("PF_Panel");
}

function pfAbrirPanel() {
  SpreadsheetApp.getUi().showSidebar(pfPanelHtml_().setTitle("Sugerencias de horario"));
}

/**
 * La barra lateral de Google mide 300 px fijos. Para más espacio, el mismo
 * panel se abre como ventana flotante: no bloquea la hoja, así que se puede
 * seguir seleccionando celdas mientras está abierta.
 */
var PF_VENTANA_ANCHO = 640;
var PF_VENTANA_ALTO = 760;

function pfAbrirPanelAncho() {
  var html = pfPanelHtml_().setWidth(PF_VENTANA_ANCHO).setHeight(PF_VENTANA_ALTO);
  SpreadsheetApp.getUi().showModelessDialog(html, "Sugerencias de horario");
}

/**
 * Celda activa, sin leer nada más de la hoja. Es lo que el panel consulta en
 * cada sondeo, así que tiene que ser lo más barato posible.
 */
function pfCeldaActiva_() {
  var celda = null;
  try { celda = SpreadsheetApp.getCurrentCell(); } catch (e) { celda = null; }
  if (!celda) {
    var rango = SpreadsheetApp.getActiveRange();
    if (!rango) return null;
    celda = rango.getCell(1, 1);
  }
  return {
    hoja: celda.getSheet().getName(),
    fila: celda.getRow(),
    columna: celda.getColumn(),
    valor: pfTexto_(celda.getValue())
  };
}

function pfEsHojaVista_(nombre, cfg) {
  var lista = (cfg && cfg.hojasVista) || pfConfigPorDefecto().hojasVista || [];
  return lista.indexOf(nombre) !== -1;
}

/**
 * Identifica una selección. Incluye el valor para que editar la celda cuente
 * como cambio, salvo en las vistas: ahí las celdas son fórmulas que cambian
 * solas al mover un curso, y eso no debe contar como seleccionar otra cosa.
 */
function pfClaveCelda_(celda) {
  if (!celda) return "";
  // En la hoja de cursos cuenta la fila: moverse por sus columnas (o escribir en ellas) no es cambiar de paralelo.
  if (celda.hoja === pfConfigPorDefecto().hojaCursos) return celda.hoja + "|" + celda.fila;
  if (pfEsHojaVista_(celda.hoja)) return celda.hoja + "|" + celda.fila + "|" + celda.columna;
  return celda.hoja + "|" + celda.fila + "|" + celda.columna + "|" + celda.valor;
}

/**
 * En una grilla de vista, qué bloque es una celda: busca hacia la izquierda, en
 * la misma fila, la etiqueta del bloque ("1-2", "3-4"…); el día es cuántas
 * columnas a la derecha de ella está la celda (lunes = 1). -1 si no calza.
 * `valores` es el tramo de la fila que termina en la celda.
 */
function pfBloqueDeVista_(valores) {
  var n = valores.length;
  for (var k = n - 2; k >= 0; k--) {
    var t = pfTexto_(valores[k]).replace(/\s+/g, "");
    var m = /^(\d{1,2})-(\d{1,2})$/.exec(t);
    if (!m) continue;
    var etiqueta = m[1] + "-" + m[2];
    if (!(etiqueta in PF_BLOQUES)) return -1;
    var dia = n - 1 - k - 1;
    if (dia < 0 || dia >= PF_TOTAL_DIAS) return -1;
    return dia * PF_BLOQUES_POR_DIA + PF_BLOQUES[etiqueta];
  }
  return -1;
}

/** Cursos de una celda de DEBUGHORARIO: líneas como "ICD1342-1(C)". [{ texto, tipo }] */
function pfParsearVista_(texto) {
  var lineas = pfTexto_(texto).split(/\r?\n/), salida = [], vistos = {};
  for (var i = 0; i < lineas.length; i++) {
    var m = /^(.+?)\(([A-Za-z]?)\)\s*$/.exec(pfTexto_(lineas[i]));
    if (!m) continue;
    var t = pfTexto_(m[1]);
    if (vistos[t]) continue;
    vistos[t] = true;
    salida.push({ texto: t, tipo: m[2].toUpperCase() });
  }
  return salida;
}

var PF_TIPOS_ACTIVIDAD = { C: "cátedra", A: "ayudantía", T: "taller", L: "laboratorio" };

/**
 * Una celda de vista: cuál es el bloque y qué cursos tiene, cada uno con su
 * celda en HorariosYSalas. Con un solo curso se analiza directo; con varios,
 * el panel pregunta cuál.
 */
function pfResolverVista_(celda, cfg, forzar, opciones) {
  var hoja = pfHojaOpcional_(celda.hoja);
  if (!hoja) return { error: "No encontré la hoja " + celda.hoja + ".", suave: true };
  var desde = Math.max(1, celda.columna - 7);
  var tramo = hoja.getRange(celda.fila, desde, 1, celda.columna - desde + 1).getValues()[0];
  var idBloque = pfBloqueDeVista_(tramo);
  if (idBloque < 0) {
    return { error: "Selecciona un bloque de la grilla (una celda de lunes a viernes).", suave: true };
  }
  var cursos = pfParsearVista_(tramo[tramo.length - 1]);
  var etiqueta = pfEtiquetaBloque_(idBloque);
  if (!cursos.length) return { error: etiqueta + ": no hay cursos en este bloque de la grilla.", suave: true };

  var datosHorario = PF_MEMO.datosHorario || pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
  PF_MEMO.datosHorario = datosHorario;
  var catalogo = pfConstruirCatalogo_(datosHorario, cfg);
  var salas = pfSalas_(datosHorario, catalogo.columnasDeSala), nombreSala = {};
  for (var s = 0; s < salas.length; s++) nombreSala[salas[s].columna] = salas[s].nombre;

  var opcionesVista = [];
  for (var i = 0; i < cursos.length; i++) {
    var id = pfNormalizarParalelo_(cursos[i].texto);
    var o = { texto: cursos[i].texto, tipo: PF_TIPOS_ACTIVIDAD[cursos[i].tipo] || "", paralelo: id };
    var entrada = null;
    for (var e = 0; e < catalogo.entradas.length && !entrada; e++) {
      if (catalogo.entradas[e].paralelo === id && catalogo.entradas[e].bloque === idBloque) entrada = catalogo.entradas[e];
    }
    if (entrada) {
      o.fila = entrada.fila + 1; o.columna = entrada.columna + 1; o.sala = nombreSala[entrada.columna] || "";
    } else {
      for (var x = 0; x < (catalogo.excluidas || []).length && !o.excluida; x++) {
        var ex = catalogo.excluidas[x];
        if (ex.paralelo === id && ex.bloque === idBloque) { o.excluida = pfNotaExcluida_(cfg, ex); o.sala = nombreSala[ex.columna] || ""; }
      }
      if (!o.excluida) o.excluida = "No lo encontré en " + cfg.hojaHorarios + " en " + etiqueta + ": quizás la grilla no está al día.";
    }
    opcionesVista.push(o);
  }
  var vista = { hoja: celda.hoja, bloque: etiqueta, idBloque: idBloque, opciones: opcionesVista };
  var validas = opcionesVista.filter(function (o) { return !o.excluida; });
  if (opcionesVista.length === 1 && validas.length === 1) {
    var r = pfAnalizarCelda_({ hoja: cfg.hojaHorarios, fila: validas[0].fila, columna: validas[0].columna }, forzar, opciones);
    r.vista = vista;
    return r;
  }
  return { elegir: true, vista: vista };
}

/**
 * Una fila de la hoja de cursos: el paralelo de su columna D, analizado en su
 * primer bloque de cátedra (o el primero que tenga). La selección se queda en
 * la hoja de cursos, como en las vistas.
 */
function pfResolverCurso_(celda, cfg, forzar, opciones) {
  if (celda.fila < 2) return { error: "Selecciona la fila de un paralelo en " + cfg.hojaCursos + ".", suave: true };
  var hojaC = pfHojaOpcional_(cfg.hojaCursos);
  var colD = pfNumeroColumna_(cfg.columnaParaleloCursos);
  var texto = pfTexto_(hojaC.getRange(celda.fila, colD).getValue());
  var paralelo = pfNormalizarParalelo_(texto);
  if (!paralelo) return { error: "Esa fila no tiene paralelo en la columna " + cfg.columnaParaleloCursos + ".", suave: true };

  var datosHorario = PF_MEMO.datosHorario || pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
  PF_MEMO.datosHorario = datosHorario;
  var catalogo = pfConstruirCatalogo_(datosHorario, cfg);
  var entradas = catalogo.entradas.filter(function (e) { return e.paralelo === paralelo && !e.replica; });
  if (!entradas.length) {
    var fuera = (catalogo.excluidas || []).filter(function (e) { return e.paralelo === paralelo; })[0];
    if (fuera) return { error: pfNotaExcluida_(cfg, fuera), suave: true };
    var clave = pfCursoDesdeParalelo_(paralelo);
    var hermanos = ((catalogo.cursoParalelos || {})[clave] || []).slice().sort().map(function (q) {
      var bl = pfBloquesDelParalelo_({ catalogo: catalogo }, q, -1, {});
      return { paralelo: q, bloques: bl.map(function (b) { return b.bloque + " " + b.actividades.join("/"); }) };
    });
    return { sinHorario: true, paralelo: texto, clave: clave, hermanos: hermanos,
             nombreCurso: (cfg.nombresAsignaturas || {})[clave] || "" };
  }
  entradas.sort(function (a, b) {
    var ca = a.actividad === "CATEDRA" ? 0 : 1, cb = b.actividad === "CATEDRA" ? 0 : 1;
    return ca - cb || a.bloque - b.bloque;
  });
  var e = entradas[0];
  var r = pfAnalizarCelda_({ hoja: cfg.hojaHorarios, fila: e.fila + 1, columna: e.columna + 1 }, forzar, opciones);
  if (!r.error && !r.regenerar) r.vista = { hoja: cfg.hojaCursos, bloque: pfEtiquetaBloque_(e.bloque), idBloque: e.bloque, opciones: [] };
  return r;
}

/** Sondeo del panel: solo dice qué celda está seleccionada. */
function pfCeldaSeleccionada() {
  pfEmpezar_();
  return { clave: pfClaveCelda_(pfCeldaActiva_()) };
}

/**
 * Sala a la que pertenece una columna: índice de su columna Curso, o -1.
 * Permite pinchar Actividad o Profesores y analizar igual el curso de esa sala.
 */
function pfSalaDeColumna_(columnasDeSala, indice) {
  for (var k = 0; k < columnasDeSala.length; k++) {
    if (indice >= columnasDeSala[k] && indice < columnasDeSala[k] + 5) return columnasDeSala[k];
  }
  return -1;
}

/**
 * Clave del análisis de una celda. La huella cubre la grilla completa (bloques,
 * profesores, disponibilidad), la fotografía cargada y la configuración: si
 * cualquiera cambia, la clave es otra y el análisis se recalcula.
 */
function pfClaveAnalisis_(datosHorario, marcaFotografia, cfg, paralelo, bloque) {
  var base = JSON.stringify(datosHorario) + "|" + pfTexto_(marcaFotografia) + "|" + JSON.stringify(cfg);
  return "PF_ANALISIS|" + pfHash_(base) + base.length.toString(36) + "|" + paralelo + "|" + bloque;
}

/**
 * Analiza la celda seleccionada: estado actual del paralelo y mejores destinos.
 * Con forzar=true ignora el caché del análisis (es el botón Actualizar).
 * Nunca lanza: los errores vuelven como { error } para que el panel no quede
 * reintentando la misma celda en cada sondeo.
 */
function pfAnalizarSeleccion(forzar, opciones) {
  pfEmpezar_();
  if (forzar) PF_MEMO.listasFrescas = true;
  return pfAnalizarEnCelda_(pfCeldaActiva_(), forzar, opciones);
}

/**
 * Panel: analiza una celda concreta del horario. Se usa después de mover o de
 * saltar a otro curso, en vez de leer la selección: la hoja puede
 * tardar un instante en reflejar la celda nueva, y el panel no debe depender
 * de eso.
 */
function pfAnalizarEn(fila, columna, forzar, opciones) {
  pfEmpezar_();
  if (forzar) PF_MEMO.listasFrescas = true;
  var cfg = pfLeerConfig_();
  // El valor se toma de la grilla que el análisis igual lee: una llamada menos.
  var celda = { hoja: cfg.hojaHorarios, fila: Number(fila), columna: Number(columna) };
  return pfDesdeVista_(pfAnalizarEnCelda_(celda, forzar, opciones), opciones);
}

/**
 * Cuando el panel trabaja desde una vista, la selección sigue en la vista: la
 * respuesta lleva la clave de esa celda (para que el sondeo no la tome como un
 * cambio) y, si se pidió, la lista de cursos del bloque.
 */
function pfDesdeVista_(r, opciones) {
  if (opciones && opciones.claveSeleccion) r.clave = opciones.claveSeleccion;
  if (opciones && opciones.vista && !r.error && !r.regenerar) r.vista = opciones.vista;
  return r;
}

/**
 * Panel: calcula y deja en el caché el análisis de un curso que probablemente
 * se va a abrir (los de la tabla de choques), sin tocar la selección.
 */
function pfPrecargar(p, opciones) {
  pfEmpezar_();
  try {
    var cfg = pfLeerConfig_();
    var datos = pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
    PF_MEMO.datosHorario = datos;
    var pos = pfUbicarParalelo_(datos, cfg, p || {});
    if (!pos) return { ok: false };
    var r = pfAnalizarCelda_({ hoja: cfg.hojaHorarios, fila: pos.fila, columna: pos.columna }, false, opciones || {});
    return { ok: !r.error && !r.regenerar, yaEstaba: !!r.desdeCache };
  } catch (e) {
    return { ok: false };
  }
}

/**
 * Dónde está un paralelo en la hoja (fila y columna de su celda Curso).
 * Prefiere la celda indicada si todavía lo contiene, luego la del bloque
 * pedido, luego cualquiera. null si ya no está en el horario.
 */
function pfUbicarParalelo_(datosHorario, cfg, p) {
  if (p.fila && p.columna &&
      pfNormalizarParalelo_((datosHorario[Number(p.fila) - 1] || [])[Number(p.columna) - 1]) === p.paralelo) {
    return { fila: Number(p.fila), columna: Number(p.columna) };
  }
  var entradas = pfConstruirCatalogo_(datosHorario, cfg).entradas;
  var primera = null;
  var bloque = (p.bloque === undefined || p.bloque === null || p.bloque === "") ? null : Number(p.bloque);
  for (var i = 0; i < entradas.length; i++) {
    if (entradas[i].paralelo !== p.paralelo || entradas[i].replica) continue;
    var pos = { fila: entradas[i].fila + 1, columna: entradas[i].columna + 1 };
    if (bloque !== null && entradas[i].bloque === bloque) return pos;
    if (!primera) primera = pos;
  }
  return primera;
}

/**
 * Panel: selecciona un paralelo en la hoja y devuelve su análisis.
 * p = { paralelo, bloque? , fila?, columna? }
 */
function pfIrAParalelo(p, opciones) {
  pfEmpezar_();
  var cfg = pfLeerConfig_();
  var hoja = pfHoja_(cfg.hojaHorarios);
  var datos = hoja.getDataRange().getValues();
  PF_MEMO.datosHorario = datos;
  var pos = pfUbicarParalelo_(datos, cfg, p || {});
  if (!pos) return { error: (p && p.paralelo) + " ya no está en " + cfg.hojaHorarios + "." };
  // Desde una vista no se salta a HorariosYSalas: la selección se queda donde está.
  if (!(opciones && opciones.sinSeleccionar)) {
    try { hoja.getRange(pos.fila, pos.columna).activate(); } catch (e) { /* se analiza igual */ }
  }
  var celda = { hoja: hoja.getName(), fila: pos.fila, columna: pos.columna,
                valor: pfTexto_(datos[pos.fila - 1][pos.columna - 1]) };
  return pfDesdeVista_(pfAnalizarEnCelda_(celda, false, opciones), opciones);
}

/**
 * Panel: vuelve a seleccionar una celda del horario, sin analizar nada. Se usa
 * cuando un salto viejo terminó en el servidor después del último y dejó la
 * hoja en otra celda.
 */
function pfSeleccionarCelda(fila, columna) {
  pfEmpezar_();
  var cfg = pfLeerConfig_();
  try { pfHoja_(cfg.hojaHorarios).getRange(Number(fila), Number(columna)).activate(); } catch (e) { /* nada */ }
  return true;
}

function pfAnalizarEnCelda_(celda, forzar, opciones) {
  var r;
  try {
    r = pfAnalizarCelda_(celda, !!forzar, opciones || {});
  } catch (e) {
    r = { error: (e && e.message) ? e.message : String(e) };
  }
  r.clave = pfClaveCelda_(celda);
  // Fuera del caché: las réplicas cambian sin que cambie el análisis, así que
  // se leen en cada llamada (es la cabecera de la fotografía, ya leída).
  if (!r.error && !r.regenerar) {
    try {
      var cfg = pfLeerConfig_();
      var leida = pfLeerMetaFotografia_(cfg);
      var meta = (leida && leida.meta) || {};
      r.replicas = meta.replicas || PF_REPLICAS_POR_DEFECTO;
      r.busquedaLocal = (typeof meta.busquedaLocal === "boolean") ? meta.busquedaLocal : !!cfg.usarBusquedaLocal;
    } catch (e3) {
      r.replicas = r.replicas || PF_REPLICAS_POR_DEFECTO;
    }
  }
  return r;
}

/**
 * Los errores "suaves" son selecciones que simplemente no son un paralelo
 * (otra hoja, una sala libre, una columna de disponibilidad): el panel conserva
 * el análisis anterior en vez de borrarlo.
 */
function pfAnalizarCelda_(celda, forzar, opciones) {
  var reubicar = !!(opciones && opciones.reubicar);
  var cfg = pfLeerConfig_();
  if (celda && celda.hoja === cfg.hojaCursos) return pfResolverCurso_(celda, cfg, forzar, opciones);
  if (celda && pfEsHojaVista_(celda.hoja, cfg)) return pfResolverVista_(celda, cfg, forzar, opciones);
  if (!celda || celda.hoja !== cfg.hojaHorarios) {
    return { error: "Selecciona una celda de " + cfg.hojaHorarios + ", " + cfg.hojaCursos + " o " + (cfg.hojasVista || []).join(" o ") + ".", suave: true };
  }
  var datosHorario = PF_MEMO.datosHorario || pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
  PF_MEMO.datosHorario = datosHorario;
  if (celda.valor === undefined) celda.valor = pfTexto_((datosHorario[celda.fila - 1] || [])[celda.columna - 1]);
  var fila = datosHorario[celda.fila - 1] || [];
  var dia = pfNormalizarDia_(fila[0]);
  var bloqueTexto = pfTexto_(fila[2]);
  if (!(dia in PF_DIAS) || !(bloqueTexto in PF_BLOQUES)) {
    return { error: "Esa fila no es un bloque del horario.", suave: true };
  }
  var inicioSala = pfSalaDeColumna_(pfColumnasDeSala_(datosHorario), celda.columna - 1);
  if (inicioSala < 0) return { error: "Esa columna no pertenece a una sala.", suave: true };
  var paralelo = pfNormalizarParalelo_(fila[inicioSala]);
  if (!paralelo) return { error: "Esa sala está libre en ese bloque.", suave: true };
  var bloqueActual = PF_DIAS[dia] * PF_BLOQUES_POR_DIA + PF_BLOQUES[bloqueTexto];

  // Primero, si la fotografía sigue sirviendo. Si no, el panel pide regenerarla
  // (aparte, para poder avisar que va a tardar) y vuelve a preguntar.
  var catalogo = pfConstruirCatalogo_(datosHorario, cfg);
  if (!catalogo.bloquesPorParalelo[paralelo]) {
    for (var x = 0; x < (catalogo.excluidas || []).length; x++) {
      if (catalogo.excluidas[x].paralelo === paralelo) {
        return { error: pfNotaExcluida_(cfg, catalogo.excluidas[x]), suave: true };
      }
    }
  }

  // Todo lo que se podría necesitar del caché, en una sola llamada: la huella de
  // PREDICCION, este análisis, el estado agregado y la fotografía comprimida.
  var cache = pfCache_();
  var leida = pfLeerMetaFotografia_(cfg);
  var supuesto = pfTexto_(((opciones && opciones.supuestos) || {})[paralelo]).toUpperCase();
  var claveAnalisis = null;
  if (leida && leida.sello) {
    claveAnalisis = pfClaveAnalisis_(datosHorario, leida.sello, cfg, paralelo, bloqueActual) + (reubicar ? "|R" : "|F") +
      (supuesto ? "|P:" + supuesto : "");
    pfCachePrecargar_(cache, [pfClaveHuellaPrediccion_(cfg), claveAnalisis,
      pfHuellaEstado_(catalogo, leida.sello, cfg)].concat(pfClavesFoto_(leida.sello)));
  }

  var revision = pfRevisarFotografia_(cfg, catalogo, forzar);
  if (!revision.alDia) return { regenerar: true, motivo: revision.motivo, replicas: pfSugerenciaReplicas_(cfg),
                                 busquedaLocal: !!cfg.usarBusquedaLocal };

  // El caché se consulta antes de leer la fotografía: es la lectura cara.
  var clave = claveAnalisis ||
    (pfClaveAnalisis_(datosHorario, revision.sello, cfg, paralelo, bloqueActual) + (reubicar ? "|R" : "|F") +
      (supuesto ? "|P:" + supuesto : ""));
  if (!forzar) {
    var guardado = pfCacheGet_(cache, clave);
    if (guardado) {
      try {
        var previo = JSON.parse(guardado);
        previo.desdeCache = true;
        return previo;
      } catch (e) { /* entrada corrupta: se recalcula */ }
    }
  }

  var ctx = pfContextoDesdeHorario_(cfg, datosHorario, { catalogo: catalogo, revisado: true });
  if (!ctx.bloquesPorParalelo[paralelo]) {
    return { error: "Esa celda no contiene un paralelo del horario.", suave: true };
  }
  var r = pfArmarAnalisis_(ctx, paralelo, bloqueActual, { reubicar: reubicar, profesorSupuesto: supuesto || null });
  var sala = null, salas = pfSalas_(datosHorario, ctx.catalogo.columnasDeSala);
  for (var s = 0; s < salas.length; s++) if (salas[s].columna === inicioSala) sala = salas[s].nombre;
  r.origen = { fila: celda.fila, columna: inicioSala + 1, sala: sala,
               actividad: pfTexto_((datosHorario[celda.fila - 1] || [])[inicioSala + 1]).toUpperCase() };
  pfCachePut_(cache, clave, JSON.stringify(r));
  r.desdeCache = false;
  return r;
}

function pfArmarAnalisis_(ctx, paralelo, bloqueActual, opciones) {
  var total = ctx.estado.conCarga;
  var porBloque = pfChoquesPorBloque_(ctx, paralelo);
  var propios = porBloque[bloqueActual] || { choques: 0, alumnos: 0 };
  // Los otros bloques del mismo paralelo que también tienen choques.
  var otrosBloques = [];
  var bloquesP = ctx.bloquesPorParalelo[paralelo] || [];
  for (var ob = 0; ob < bloquesP.length; ob++) {
    var idb = bloquesP[ob];
    if (idb === bloqueActual || !porBloque[idb] || !porBloque[idb].alumnos) continue;
    otrosBloques.push({ bloque: pfEtiquetaBloque_(idb), idBloque: idb,
                        alumnos: porBloque[idb].alumnos, choques: porBloque[idb].choques });
  }
  var prof = pfProfesorDelParalelo_(ctx.recursos, paralelo);
  var externo = pfEsExterno_(paralelo);
  var supuesto = opciones && opciones.profesorSupuesto;
  var usaSupuesto = !!(supuesto && prof.sinProfesor && !externo);
  var profesores = usaSupuesto ? [supuesto] : prof.profesores;

  var advertencias = (ctx.avisosForma || []).slice();
  if (externo) {
    advertencias.push("Curso de servicio: su bloque lo fija otra unidad. Se cuentan sus choques, " +
      "pero no se sugieren destinos.");
  } else if (prof.sinProfesor && !usaSupuesto) {
    advertencias.push("Este paralelo no tiene profesor asignado en CursosYProfes: los destinos no " +
      "consideran su disponibilidad ni sus otros cursos. Elige quién lo dicta para revisarlo.");
  } else if (!ctx.recursos || !ctx.recursos.tieneDisponibilidad) {
    advertencias.push("No encontré las columnas de disponibilidad: no se validó si el profesor puede venir.");
  }
  if (!externo && pfIdsBloques_((ctx.config || {}).bloquesProtegidos)[bloqueActual]) {
    advertencias.push(pfEtiquetaBloque_(bloqueActual) + " es clave protegida de la Escuela: no deberían programarse clases aquí.");
  }
  // ¿Puede el profesor en el bloque donde está hoy el curso? (el de la clase de ese bloque)
  var notaProfesor = "";
  if (!externo && ctx.recursos) {
    var sinSigla = [], delBloque = [];
    (ctx.recursos.entradasPorParalelo[paralelo] || []).forEach(function (it) {
      if (it.bloque !== bloqueActual) return;
      (it.profesores || []).forEach(function (n) { if (delBloque.indexOf(n) === -1) delBloque.push(n); });
    });
    if (usaSupuesto) {
      delBloque = [];
      (ctx.recursos.entradasPorParalelo[paralelo] || []).forEach(function (it) {
        if (it.bloque !== bloqueActual) return;
        pfProfesoresDeClase_(supuesto, it.actividad, (ctx.recursos.conTaller || {})[paralelo]).forEach(function (n) { if (delBloque.indexOf(n) === -1) delBloque.push(n); });
      });
    }
    for (var q = 0; q < delBloque.length; q++) {
      if (pfPuedeEnBloque_(ctx.recursos, delBloque[q], bloqueActual) === false) {
        advertencias.push(delBloque[q] + " no está disponible en " + pfEtiquetaBloque_(bloqueActual) +
          ", donde está hoy el curso.");
      }
    }
    for (var q2 = 0; q2 < profesores.length; q2++) {
      if (ctx.recursos.tieneDisponibilidad && !pfSiglaDeProfesor_(ctx.recursos, profesores[q2])) sinSigla.push(profesores[q2]);
    }
    if (sinSigla.length) {
      notaProfesor = sinSigla.join(", ") + (sinSigla.length > 1 ? " no tienen" : " no tiene") +
        " sigla en el diccionario: se considera disponible en todos los bloques.";
    }
  }

  return {
    paralelo: paralelo,
    bloqueActual: pfEtiquetaBloque_(bloqueActual),
    inscritos: (ctx.indice[paralelo] || []).length,
    choquesPropios: propios.choques,
    alumnosConChoque: propios.alumnos,
    profesores: profesores,
    profesoresPorActividad: usaSupuesto ? null : prof.porActividad,
    profesorSupuesto: usaSupuesto ? supuesto : null,
    notaProfesor: notaProfesor,
    sinProfesor: prof.sinProfesor && !externo,
    conTaller: !!((ctx.recursos && ctx.recursos.conTaller) || {})[paralelo],
    externo: externo,
    advertencias: advertencias,
    idBloque: bloqueActual,
    nombreCurso: ((ctx.config || {}).nombresAsignaturas || {})[pfCursoDesdeParalelo_(paralelo)] || "",
    semestreCurso: ((ctx.config || {}).semestresAsignaturas || {})[pfCursoDesdeParalelo_(paralelo)] || "",
    bloquesParalelo: pfBloquesDelParalelo_(ctx, paralelo, bloqueActual, porBloque),
    horasMalla: (function () {
      var debe = ((ctx.config || {}).horasMallas || {})[pfCursoDesdeParalelo_(paralelo)];
      if (!debe) return null;
      var c = pfComparaHoras_(pfHorasDelParalelo_(ctx.catalogo, paralelo), debe);
      c.texto = pfTextoHoras_(c);
      return c;
    })(),
    reparto: externo ? null : pfPorQueReparto_(ctx, pfCursoDesdeParalelo_(paralelo)),
    diagnosticoReparto: externo ? "" : pfDiagnosticoReparto_(pfPorQueReparto_(ctx, pfCursoDesdeParalelo_(paralelo)), paralelo,
                                                         ctx.replicas, ctx.busquedaLocal),
    cambiosDesdeFoto: (function () { var c = pfCambiosDesdeFoto_(ctx.bloquesFoto, ctx.bloquesPorParalelo); return c === null ? null : c.length; })(),
    busquedaLocal: ctx.busquedaLocal,
    resumenFoto: pfResumenDeContexto_(ctx),
    conflictos: pfConflictosDelBloque_(ctx, paralelo, bloqueActual, 8),
    otrosBloques: otrosBloques,
    totales: {
      alumnos: total,
      alumnosConChoque: total - (ctx.estado.histChoques[0] || 0),
      choques: ctx.estado.totChoques,
      ventanas: ctx.estado.totVentanaCruda
    },
    distribucionVentanas: pfDistribucion_(ctx.estado.histVentanaCruda, total).slice(0, 12),
    distribucionChoques: pfDistribucion_(ctx.estado.histChoques, total).slice(0, 6),
    reubicar: !!(opciones && opciones.reubicar),
    sugerencias: externo ? [] : pfSugerencias_(ctx.estado, ctx, paralelo, bloqueActual, 8, opciones)
  };
}

// ======================================================================
// PF_Mover.gs — mover un paralelo de bloque desde el panel
// ======================================================================

/**
 * Mover escribe en HorariosYSalas: es lo único del panel que lo hace, y por eso
 * es cuidadoso.
 *
 * - Solo toca las celdas Curso, Actividad, Profesores y Est. de las dos salas
 *   involucradas. La columna Sala se queda con el nombre de su sala.
 * - Una celda con fórmula no se sobrescribe ni se mueve: si Est. se calcula,
 *   seguirá calculándose en su lugar.
 * - Mueve también el formato y la nota de esas celdas (el color por carrera,
 *   si lo hay). Si hay marcas puestas, corrige la copia guardada para que
 *   "Quitar marcas" siga devolviendo lo que había.
 * - Actualiza la fotografía de los alumnos reubicados y la estimación de la
 *   hoja de cursos.
 */

var PF_OFFSETS_MOVIBLES = [0, 1, 2, 4]; // Curso, Actividad, Profesores, Est. (Sala = 3 no se mueve)

function pfIdBloqueDeFila_(fila) {
  var dia = pfNormalizarDia_((fila || [])[0]);
  var bloqueTexto = pfTexto_((fila || [])[2]);
  if (!(dia in PF_DIAS) || !(bloqueTexto in PF_BLOQUES)) return -1;
  return PF_DIAS[dia] * PF_BLOQUES_POR_DIA + PF_BLOQUES[bloqueTexto];
}

/** Índice (en la matriz leída) de la fila de un bloque, o -1. */
function pfFilaDeBloque_(datosHorario, idBloque) {
  for (var i = 1; i < datosHorario.length; i++) {
    if (pfIdBloqueDeFila_(datosHorario[i]) === idBloque) return i;
  }
  return -1;
}

/**
 * Nombre y capacidad de cada sala. La fila 1 trae "IBC 2-1" y "capac: 80" (a
 * veces "capc: 52"); si falta el nombre, se toma de la columna Sala.
 */
function pfSalas_(datosHorario, columnas) {
  var fila1 = datosHorario[0] || [];
  var salas = [];
  for (var k = 0; k < columnas.length; k++) {
    var c = columnas[k], nombre = "", capacidad = null, marcas = [];
    for (var d = 0; d < 5; d++) {
      var t = pfTexto_(fila1[c + d]);
      if (!t) continue;
      var m = /^cap[a-z]*\.?\s*:?\s*(\d+)/i.exec(t);
      if (m) { if (capacidad === null) capacidad = Number(m[1]); }
      else if (!nombre) nombre = t;
      // Lo demás que diga la fila 1 de la sala son marcas, como GENESIS (salas con equipos Génesis).
      else marcas.push(t.toUpperCase());
    }
    for (var i = 2; i < datosHorario.length && !nombre; i++) {
      var t3 = pfTexto_((datosHorario[i] || [])[c + 3]);
      if (!pfEsMarcaA3_(t3)) nombre = t3;   // una clase marcada para la sala A3 no da nombre a la columna
    }
    salas.push({ columna: c, nombre: nombre || ("Sala " + (k + 1)), capacidad: capacidad, marcas: marcas,
                 genesis: marcas.indexOf("GENESIS") !== -1 });
  }
  return salas;
}

/** ¿La celda Sala de una clase pide la sala especial A3? (un asterisco, o "A3"). */
function pfEsMarcaA3_(t) {
  t = pfTexto_(t);
  return t.indexOf("*") !== -1 || /^A3\b/i.test(t);
}

/** Offsets que se pueden mover: ninguno de los dos lados tiene fórmula. */
function pfOffsetsAMover_(formulasOrigen, formulasDestino) {
  var salida = [];
  for (var i = 0; i < PF_OFFSETS_MOVIBLES.length; i++) {
    var o = PF_OFFSETS_MOVIBLES[i];
    if (!formulasOrigen[o] && !formulasDestino[o]) salida.push(o);
  }
  return salida;
}

/**
 * Offsets que hay que vaciar en el origen: ahí hay un valor escrito a mano pero
 * en el destino esa celda se calcula. El curso se va, así que su valor también.
 */
function pfOffsetsALimpiar_(formulasOrigen, formulasDestino) {
  var salida = [];
  for (var i = 0; i < PF_OFFSETS_MOVIBLES.length; i++) {
    var o = PF_OFFSETS_MOVIBLES[i];
    if (!formulasOrigen[o] && formulasDestino[o]) salida.push(o);
  }
  return salida;
}

/** Salas libres en un bloque: la que ya usa primero, luego las que alcanzan, de la más justa a la más holgada. */
function pfSalasLibres_(datosHorario, filaDestino, columnaOrigen, estudiantes, cfg) {
  var salas = pfSalas_(datosHorario, pfColumnasDeSala_(datosHorario));
  var replicas = pfColumnasReplica_(datosHorario, cfg).replica;
  var fila = datosHorario[filaDestino] || [];
  var libres = [];
  for (var i = 0; i < salas.length; i++) {
    var s = salas[i];
    if (pfTexto_(fila[s.columna])) continue;
    if (s.columna in replicas) continue;     // no es una sala de verdad
    libres.push({
      columna: s.columna + 1,
      nombre: s.nombre,
      capacidad: s.capacidad,
      genesis: !!s.genesis,
      misma: s.columna === columnaOrigen,
      cabe: estudiantes === null || s.capacidad === null || s.capacidad >= estudiantes
    });
  }
  libres.sort(function (a, b) {
    if (a.misma !== b.misma) return a.misma ? -1 : 1;
    if (a.cabe !== b.cabe) return a.cabe ? -1 : 1;
    var ca = a.capacidad === null ? Infinity : a.capacidad, cb = b.capacidad === null ? Infinity : b.capacidad;
    return a.cabe ? ca - cb : cb - ca;
  });
  return libres;
}

/** El paralelo sigue donde el panel lo vio. Devuelve índices de la matriz. */
function pfValidarOrigen_(datosHorario, p) {
  var i = Number(p.fila) - 1, c = Number(p.columna) - 1;
  if (pfColumnasDeSala_(datosHorario).indexOf(c) === -1) return { error: "Esa columna no es de una sala." };
  if (pfNormalizarParalelo_((datosHorario[i] || [])[c]) !== p.paralelo) {
    return { error: "La hoja cambió desde el análisis: vuelve a seleccionar " + p.paralelo + "." };
  }
  var desde = pfIdBloqueDeFila_(datosHorario[i]);
  if (desde < 0) return { error: "No pude identificar el bloque de origen." };
  return { fila: i, columna: c, desde: desde };
}

function pfEstudiantesDeCelda_(fila, columna) {
  var n = Number((fila || [])[columna + 4]);
  return isFinite(n) && n > 0 ? n : null;
}

/** Panel: salas libres en el bloque destino para este paralelo. */
function pfOpcionesSala(p) {
  pfEmpezar_();
  var cfg = pfLeerConfig_();
  var datos = pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
  var v = pfValidarOrigen_(datos, p);
  if (v.error) return v;
  var fd = pfFilaDeBloque_(datos, Number(p.destino));
  if (fd < 0) return { error: "No encontré el bloque de destino en la hoja." };
  var est = pfEstudiantesDeCelda_(datos[v.fila], v.columna);
  return {
    paralelo: p.paralelo,
    destino: pfEtiquetaBloque_(Number(p.destino)),
    estudiantes: est,
    salas: pfSalasLibres_(datos, fd, v.columna, est, cfg)
  };
}

/**
 * Intercambia los offsets indicados entre dos salas (fila, columna del Curso, en
 * coordenadas de la hoja): valores, fondo, color y peso de fuente, y nota.
 * Un movimiento es un intercambio con una sala vacía.
 */
function pfIntercambiarCeldas_(hoja, a, b, offsets) {
  var ra = hoja.getRange(a.fila, a.columna, 1, 5), rb = hoja.getRange(b.fila, b.columna, 1, 5);
  var va = ra.getValues()[0], vb = rb.getValues()[0];
  var ba = ra.getBackgrounds()[0], bb = rb.getBackgrounds()[0];
  var ca = ra.getFontColors()[0], cb = rb.getFontColors()[0];
  var wa = ra.getFontWeights()[0], wb = rb.getFontWeights()[0];
  var na = ra.getNotes()[0], nb = rb.getNotes()[0];
  for (var i = 0; i < offsets.length; i++) {
    var o = offsets[i];
    var ca1 = hoja.getRange(a.fila, a.columna + o), cb1 = hoja.getRange(b.fila, b.columna + o);
    ca1.setValue(vb[o]); cb1.setValue(va[o]);
    ca1.setBackground(bb[o]); cb1.setBackground(ba[o]);
    ca1.setFontColor(cb[o]); cb1.setFontColor(ca[o]);
    ca1.setFontWeight(wb[o]); cb1.setFontWeight(wa[o]);
    ca1.setNote(nb[o]); cb1.setNote(na[o]);
  }

  // Si hay marcas puestas, la copia guardada también se intercambia.
  var previo = pfLeerFormatoPrevio_();
  if (previo) {
    for (var j = 0; j < offsets.length; j++) {
      var off = offsets[j];
      var fa = a.fila - 1, xa = a.columna - 1 + off, fb = b.fila - 1, xb = b.columna - 1 + off;
      if (!previo.colores[fa] || !previo.colores[fb]) continue;
      var tc = previo.colores[fa][xa]; previo.colores[fa][xa] = previo.colores[fb][xb]; previo.colores[fb][xb] = tc;
      var tn = previo.notas[fa][xa]; previo.notas[fa][xa] = previo.notas[fb][xb]; previo.notas[fb][xb] = tn;
    }
    pfGuardarFormatoPrevio_(previo.colores, previo.notas);
  }
}

/** Reescribe las filas de la fotografía de los alumnos reubicados y renueva su sello. */
function pfAplicarReubicaciones_(cfg, fotografia, cambios) {
  var hoja = pfHoja_(cfg.hojaFotografia);
  var metaAntes = pfTexto_(hoja.getRange(1, 3).getValue());
  var antes = [];
  for (var i = 0; i < cambios.length; i++) {
    antes.push([cambios[i].alumno, fotografia[cambios[i].alumno].join(",")]);
    fotografia[cambios[i].alumno] = cambios[i].paralelos;
  }
  pfEscribirColumnaFotografia_(hoja, fotografia);
  var meta = {};
  try { meta = JSON.parse(metaAntes) || {}; } catch (e) { meta = {}; }
  meta.generada = new Date().getTime();
  meta.reubicaciones = (meta.reubicaciones || 0) + 1;
  hoja.getRange(1, 3).setValue(JSON.stringify(meta));
  pfOlvidarMeta_();
  var selloDespues = pfLeerMetaFotografia_(cfg).sello;
  pfGuardarFotoCache_(pfCache_(), selloDespues, fotografia);
  return { antes: antes, metaAntes: metaAntes, selloDespues: selloDespues };
}

function pfEscribirColumnaFotografia_(hoja, fotografia) {
  var filas = [];
  for (var i = 0; i < fotografia.length; i++) filas.push([fotografia[i].join(",")]);
  if (filas.length) hoja.getRange(2, 1, filas.length, 1).setValues(filas);
}

/**
 * Panel: mueve un paralelo a otro bloque y sala.
 * p = { paralelo, fila, columna, destino, columnaDestino, reubicar }
 * fila y columna son de la celda Curso en la hoja; destino es el id de bloque.
 */
function pfMoverParalelo(p) {
  pfEmpezar_();
  var candado = null;
  try { candado = LockService.getDocumentLock(); } catch (e) { candado = null; }
  if (candado && !candado.tryLock(30000)) return { error: "Otra persona está modificando el horario. Intenta de nuevo." };
  try {
    var cfg = pfLeerConfig_();
    var hoja = pfHoja_(cfg.hojaHorarios);
    var datos = hoja.getDataRange().getValues();
    var v = pfValidarOrigen_(datos, p);
    if (v.error) return v;
    var destino = Number(p.destino);
    var fd = pfFilaDeBloque_(datos, destino);
    if (fd < 0) return { error: "No encontré el bloque de destino en la hoja." };
    var cd = Number(p.columnaDestino) - 1;
    var columnas = pfColumnasDeSala_(datos);
    if (columnas.indexOf(cd) === -1) return { error: "La sala de destino no es válida." };
    var rep = pfColumnasReplica_(datos, cfg);
    if (cd in rep.replica) return { error: "Esa sala es una réplica de otra: elige una sala de verdad." };
    // Si se eligió la celda de la réplica, se trabaja con la de la sala real.
    if ((v.columna in rep.replica) && pfNormalizarParalelo_(datos[v.fila][rep.replica[v.columna]]) === p.paralelo) {
      v.columna = rep.replica[v.columna];
    }
    var colReplica = (v.columna in rep.real) && pfNormalizarParalelo_(datos[v.fila][rep.real[v.columna]]) === p.paralelo
      ? rep.real[v.columna] : -1;
    if (pfTexto_(datos[fd][cd])) {
      return { error: "Esa sala se ocupó en " + pfEtiquetaBloque_(destino) + " mientras elegías. Elige otra." };
    }
    var catalogo = pfConstruirCatalogo_(datos, cfg);
    // Mismo bloque: solo cambia de sala (el horario no cambia, no hay alumnos que reubicar).
    var soloSala = destino === v.desde;
    if (!soloSala && (catalogo.bloquesPorParalelo[p.paralelo] || []).indexOf(destino) !== -1) {
      return { error: p.paralelo + " ya tiene clases en " + pfEtiquetaBloque_(destino) + "." };
    }

    var formulasO = hoja.getRange(v.fila + 1, v.columna + 1, 1, 5).getFormulas()[0];
    var formulasD = hoja.getRange(fd + 1, cd + 1, 1, 5).getFormulas()[0];
    var offsets = pfOffsetsAMover_(formulasO, formulasD);
    if (offsets.indexOf(0) === -1) return { error: "La celda del curso tiene una fórmula: muévelo a mano." };

    // Primero se calcula todo; la hoja se toca al final.
    var cambios = [], ctx = null;
    if (p.reubicar && !soloSala) {
      try {
        ctx = pfContextoDesdeHorario_(cfg, datos, { catalogo: catalogo });
      } catch (eCtx) {
        return { error: "No moví nada: " + eCtx.message + " También puedes pulsar Actualizar en el panel." };
      }
      cambios = pfAplicarMovimiento_(ctx.estado, ctx, p.paralelo, v.desde, destino, { reubicar: true }).reubicaciones;
    }

    var salas = pfSalas_(datos, columnas), salaOrigen = "", salaDestino = "";
    for (var s = 0; s < salas.length; s++) {
      if (salas[s].columna === v.columna) salaOrigen = salas[s].nombre;
      if (salas[s].columna === cd) salaDestino = salas[s].nombre;
    }

    var a = { fila: v.fila + 1, columna: v.columna + 1 }, b = { fila: fd + 1, columna: cd + 1 };
    pfIntercambiarCeldas_(hoja, a, b, offsets);

    var limpiados = [], aLimpiar = pfOffsetsALimpiar_(formulasO, formulasD);
    for (var l = 0; l < aLimpiar.length; l++) {
      var valor = datos[v.fila][v.columna + aLimpiar[l]];
      if (pfTexto_(valor) === "") continue;
      limpiados.push([aLimpiar[l], valor]);
      hoja.getRange(a.fila, a.columna + aLimpiar[l]).setValue("");
    }

    // La réplica (IBC 2-B) acompaña al curso: si va a la misma sala real, se mueve con él;
    // si va a otra sala, ya no corresponde y se quita.
    var textoReplica = "";
    if (colReplica >= 0) {
      var nombreReplica = "";
      for (var sr = 0; sr < salas.length; sr++) if (salas[sr].columna === colReplica) nombreReplica = salas[sr].nombre;
      var ar = { fila: v.fila + 1, columna: colReplica + 1 };
      var formulasR = hoja.getRange(ar.fila, ar.columna, 1, 5).getFormulas()[0];
      if (rep.real[cd] === colReplica && !pfTexto_(datos[fd][colReplica])) {
        var br = { fila: fd + 1, columna: colReplica + 1 };
        var formulasRD = hoja.getRange(br.fila, br.columna, 1, 5).getFormulas()[0];
        pfIntercambiarCeldas_(hoja, ar, br, pfOffsetsAMover_(formulasR, formulasRD));
        textoReplica = " Su réplica en " + nombreReplica + " también se movió.";
      } else {
        for (var q = 0; q < 5; q++) {
          if (q === 3 || formulasR[q]) continue;    // la columna Sala y las fórmulas se dejan
          hoja.getRange(ar.fila, ar.columna + q).setValue("");
        }
        textoReplica = " Se quitó su réplica en " + nombreReplica + (rep.real[cd] === colReplica
          ? ": en el destino ya estaba ocupada." : ", que solo acompaña a " + salaOrigen + ".");
      }
    }

    // Si la sala destino no tenía su nombre escrito, se escribe.
    var salaRellenada = false;
    if (!formulasD[3] && !pfTexto_(datos[fd][cd + 3]) && salaDestino) {
      hoja.getRange(b.fila, b.columna + 3).setValue(salaDestino);
      salaRellenada = true;
    }

    var foto = null, textoEstimacion = "";
    if (cambios.length) {
      foto = pfAplicarReubicaciones_(cfg, ctx.fotografia, cambios);
      // Los reubicados cambiaron de paralelo: la estimación de CursosYProfes también.
      try {
        textoEstimacion = pfEscribirEstimacion_(cfg, pfOcupacionCompleta_(catalogo, ctx.fotografia), ctx.replicas);
      } catch (eEst) {
        textoEstimacion = "No pude actualizar la estimación: " + eEst.message;
      }
    }

    // Versiones anteriores guardaban aquí lo necesario para deshacer desde el
    // panel; ya no se usa (los cambios se revierten a mano), así que se limpia.
    var viejaDeshacer = pfHojaOpcional_("_Deshacer");
    if (viejaDeshacer) { try { pfLibro_().deleteSheet(viejaDeshacer); pfOlvidarHojas_(); } catch (eDel) { /* nada */ } }

    if (!p.mantenerSeleccion) {
      try { hoja.getRange(b.fila, b.columna).activate(); } catch (e2) { /* sin selección, igual quedó movido */ }
    }

    var R = (ctx && ctx.replicas) || 1;
    return {
      ok: true,
      fila: b.fila,
      columna: b.columna,
      mensaje: (soloSala
          ? p.paralelo + " cambió de sala en " + pfEtiquetaBloque_(destino) + ": " + (salaOrigen || "?") + " → " + (salaDestino || "?") + "."
          : p.paralelo + " movido de " + pfEtiquetaBloque_(v.desde) + (salaOrigen ? " (" + salaOrigen + ")" : "") +
            " a " + pfEtiquetaBloque_(destino) + (salaDestino ? " (" + salaDestino + ")" : "") + ".") +
        (cambios.length ? " Se reubicó a " + pfFmt_(cambios.length / R) + " alumnos por semestre." : "") +
        textoReplica + pfResumenEstimacion_(cfg, textoEstimacion)
    };
  } finally {
    if (candado) candado.releaseLock();
  }
}

// ======================================================================
// PF_Nuevo.gs — crear un paralelo nuevo con el horario de otro
// ======================================================================

/** Siguiente número de paralelo para una asignatura: uno más que el mayor que ya existe (hoja de cursos u horario). */
function pfSiguienteNumero_(clave, numerosEnCursos, catalogo) {
  var mayor = 0;
  for (var i = 0; i < numerosEnCursos.length; i++) {
    var n = Number(numerosEnCursos[i]);
    if (isFinite(n) && n > mayor) mayor = n;
  }
  var ps = (catalogo.cursoParalelos || {})[clave] || [];
  for (var j = 0; j < ps.length; j++) {
    var m = Number(ps[j].slice(-2));
    if (isFinite(m) && m > mayor) mayor = m;
  }
  (catalogo.excluidas || []).forEach(function (e) {
    if (e.curso !== clave) return;
    var x = Number(e.paralelo.slice(-2));
    if (isFinite(x) && x > mayor) mayor = x;
  });
  return mayor + 1;
}

/**
 * Propuesta de paralelo nuevo: para cada clase del original (bloque, actividad,
 * sala), las salas libres en ese bloque y una sugerida. Un bloque con dos salas
 * (laboratorio dividido) pide dos salas. Pura, sobre la grilla leída.
 */
function pfPropuestaNuevo_(datosHorario, catalogo, paralelo) {
  var entradas = catalogo.entradas.filter(function (e) { return e.paralelo === paralelo && !e.replica; });
  entradas.sort(function (a, b) { return a.bloque - b.bloque || a.columna - b.columna; });
  var salas = pfSalas_(datosHorario, catalogo.columnasDeSala), nombre = {};
  salas.forEach(function (s) { nombre[s.columna] = s.nombre; });
  var usadas = {};   // por bloque, salas ya sugeridas para el paralelo nuevo
  return entradas.map(function (e, k) {
    var est = pfEstudiantesDeCelda_(datosHorario[e.fila], e.columna);
    var libres = pfSalasLibres_(datosHorario, e.fila, -1, est);
    var u = usadas[e.bloque] || (usadas[e.bloque] = {});
    var sugerida = null;
    for (var i = 0; i < libres.length && !sugerida; i++) if (!u[libres[i].columna]) sugerida = libres[i];
    if (sugerida) u[sugerida.columna] = true;
    return {
      k: k, idBloque: e.bloque, bloque: pfEtiquetaBloque_(e.bloque),
      actividad: e.actividad, nombreActividad: PF_NOMBRE_ACTIVIDAD[e.actividad] || e.actividad,
      salaOrigen: nombre[e.columna] || e.sala, estudiantes: est,
      opciones: libres, sugerida: sugerida ? sugerida.columna : null,
      origen: { fila: e.fila + 1, columna: e.columna + 1 }
    };
  });
}

/**
 * Paralelos de una asignatura que están en la hoja de cursos pero no tienen
 * clases en el horario: son los destinos naturales para copiar un horario.
 * [{ texto, numero }] con el texto tal como está en la columna D.
 */
function pfParalelosSinHorario_(valoresD, clave, catalogo) {
  var salida = [], vistos = {};
  for (var i = 0; i < valoresD.length; i++) {
    var texto = pfTexto_(valoresD[i][0]), id = pfNormalizarParalelo_(texto);
    if (!id || pfCursoDesdeParalelo_(id) !== clave || vistos[id]) continue;
    vistos[id] = true;
    if (catalogo.bloquesPorParalelo[id]) continue;
    if ((catalogo.excluidas || []).some(function (e) { return e.paralelo === id; })) continue;
    salida.push({ texto: texto, numero: Number(id.slice(-2)) || id.slice(-2) });
  }
  salida.sort(function (a, b) { return a.numero - b.numero; });
  return salida;
}

function pfValoresParalelosCursos_(cfg) {
  var hojaC = pfHojaOpcional_(cfg.hojaCursos);
  if (!hojaC) return [];
  var ultima = hojaC.getLastRow();
  return ultima >= 2 ? hojaC.getRange(2, pfNumeroColumna_(cfg.columnaParaleloCursos), ultima - 1, 1).getValues() : [];
}

/** Panel: qué se crearía. p = { paralelo } */
function pfPropuestaParaleloNuevo(p) {
  pfEmpezar_();
  try {
    var cfg = pfLeerConfig_();
    var datos = pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
    var catalogo = pfConstruirCatalogo_(datos, cfg);
    if (!catalogo.bloquesPorParalelo[p.paralelo]) return { error: p.paralelo + " no está en el horario." };
    if (pfEsExterno_(p.paralelo)) return { error: "Es un curso de servicio: sus paralelos los define otra unidad." };
    var clave = pfCursoDesdeParalelo_(p.paralelo);
    var hojaC = pfHojaOpcional_(cfg.hojaCursos);
    if (!hojaC) return { error: "No encontré la hoja " + cfg.hojaCursos + "." };
    var ultima = hojaC.getLastRow();
    var colB = pfNumeroColumna_(cfg.columnaClaveCursos), colC = pfNumeroColumna_(cfg.columnaNumeroCursos);
    var desde = Math.min(colB, colC), ancho = Math.max(colB, colC) - desde + 1;
    var filas = ultima >= 2 ? hojaC.getRange(2, desde, ultima - 1, ancho).getValues() : [];
    var numeros = filas.filter(function (f) { return pfTexto_(f[colB - desde]) === clave; }).map(function (f) { return f[colC - desde]; });
    var numero = pfSiguienteNumero_(clave, numeros, catalogo);
    return { paralelo: p.paralelo, clave: clave, numero: numero, nuevo: clave + "-" + numero,
             existentes: pfParalelosSinHorario_(pfValoresParalelosCursos_(cfg), clave, catalogo),
             destinoFijo: p.destino || null,
             clases: pfPropuestaNuevo_(datos, catalogo, p.paralelo) };
  } catch (e) {
    return { error: (e && e.message) ? e.message : String(e) };
  }
}

/**
 * Panel: crea el paralelo. p = { paralelo, numero, asignaciones: [{ k, columna }] }
 * Escribe curso y actividad en cada sala elegida (las demás celdas de la sala son
 * fórmulas y se dejan), copia el color del original y agrega al final de la hoja
 * de cursos una copia de la fila del original con el número nuevo.
 */
function pfCrearParalelo(p) {
  pfEmpezar_();
  var candado = null;
  try { candado = LockService.getDocumentLock(); } catch (e) { candado = null; }
  if (candado && !candado.tryLock(30000)) return { error: "Otra persona está modificando la planilla. Intenta de nuevo." };
  try {
    var cfg = pfLeerConfig_();
    var hoja = pfHoja_(cfg.hojaHorarios);
    var datos = hoja.getDataRange().getValues();
    var catalogo = pfConstruirCatalogo_(datos, cfg);
    var clases = pfPropuestaNuevo_(datos, catalogo, p.paralelo);
    if (!clases.length) return { error: p.paralelo + " ya no está en el horario." };
    var clave = pfCursoDesdeParalelo_(p.paralelo), numero = Number(p.numero);
    var texto = clave + "-" + numero;
    // Copiar a un paralelo que ya está en la hoja de cursos: su texto tal cual, y sin agregar filas.
    var existente = null;
    if (p.destinoExistente) {
      var sinHorario = pfParalelosSinHorario_(pfValoresParalelosCursos_(cfg), clave, catalogo);
      existente = sinHorario.filter(function (x) { return x.texto === p.destinoExistente; })[0];
      if (!existente) {
        return { error: p.destinoExistente + " ya no está en " + cfg.hojaCursos + " sin horario (¿ya tiene clases?)." };
      }
      texto = existente.texto;
    }
    var nuevoId = pfNormalizarParalelo_(texto);
    if (catalogo.bloquesPorParalelo[nuevoId]) return { error: texto + " ya tiene clases en el horario." };

    // Validar todas las salas antes de escribir nada.
    var porK = {};
    (p.asignaciones || []).forEach(function (a) { porK[a.k] = Number(a.columna); });
    var columnas = catalogo.columnasDeSala, ocupadas = {};
    for (var i = 0; i < clases.length; i++) {
      var col = porK[clases[i].k];
      if (!col) return { error: "Falta elegir sala para " + clases[i].bloque + " (" + clases[i].nombreActividad + ")." };
      var fila = pfFilaDeBloque_(datos, clases[i].idBloque);
      var clave2 = fila + "|" + col;
      if (columnas.indexOf(col - 1) === -1) return { error: "La sala elegida para " + clases[i].bloque + " no es válida." };
      if (pfTexto_(datos[fila][col - 1]) || ocupadas[clave2]) {
        return { error: "La sala elegida para " + clases[i].bloque + " ya está ocupada. Vuelve a abrir la propuesta." };
      }
      ocupadas[clave2] = true;
      clases[i].destino = { fila: fila + 1, columna: col };
    }

    // Hoja de cursos: copia de la fila del original, al final, con el número nuevo
    // (salvo que el destino ya esté en la hoja).
    var hojaC = pfHoja_(cfg.hojaCursos);
    var filaNueva = 0;
    if (!existente) {
    var colD = pfNumeroColumna_(cfg.columnaParaleloCursos), colC = pfNumeroColumna_(cfg.columnaNumeroCursos);
    var ultima = hojaC.getLastRow();
    var filaOrigen = pfFilaDeCurso_(hojaC.getRange(2, colD, Math.max(ultima - 1, 1), 1).getValues(), p.paralelo);
    if (!filaOrigen) return { error: p.paralelo + " no está en " + cfg.hojaCursos + ": agrégalo ahí primero." };
    var anchoC = hojaC.getLastColumn();
    filaNueva = ultima + 1;
    hojaC.getRange(filaOrigen, 1, 1, anchoC).copyTo(hojaC.getRange(filaNueva, 1, 1, anchoC));
    hojaC.getRange(filaNueva, colC).setValue(numero);
    (cfg.columnasLimpiarCursos || []).forEach(function (letra) {
      var c = pfNumeroColumna_(letra);
      if (!c) return;
      var celda = hojaC.getRange(filaNueva, c);
      if (celda.getFormula()) return;
      var v = celda.getValue();
      celda.setValue(typeof v === "boolean" ? false : "");
    });
    // La estimación: la del original no sirve; vuelve la fórmula original (o queda vacía hasta regenerar).
    var colK = pfNumeroColumna_(cfg.columnaEstimacion);
    if (colK) {
      var celdaK = hojaC.getRange(filaNueva, colK);
      if (!celdaK.getFormula()) {
        var respaldo = pfLeerRespaldoEstimacion_();
        var formula = pfFormulaOriginal_(respaldo, "");
        if (formula) celdaK.setFormulaR1C1(formula); else celdaK.setValue("");
      }
    }
    }

    // Grilla: curso y actividad en cada sala elegida, con el color del original.
    for (var j = 0; j < clases.length; j++) {
      var d = clases[j].destino, o = clases[j].origen;
      var formulas = hoja.getRange(d.fila, d.columna, 1, 2).getFormulas()[0];
      var fondos = hoja.getRange(o.fila, o.columna, 1, 2).getBackgrounds()[0];
      if (!formulas[0]) hoja.getRange(d.fila, d.columna).setValue(texto);
      if (!formulas[1]) hoja.getRange(d.fila, d.columna + 1).setValue(clases[j].actividad);
      hoja.getRange(d.fila, d.columna).setBackground(fondos[0]);
      hoja.getRange(d.fila, d.columna + 1).setBackground(fondos[1]);
    }
    try { SpreadsheetApp.flush(); } catch (eF) { /* nada */ }
    // Las listas del semestre están en caché por 5 minutos: se releen ya, para que el
    // paralelo nuevo cuente como parte de CursosYProfes desde el próximo clic.
    PF_MEMO.listasFrescas = true;
    PF_MEMO.config = null;
    pfOlvidarHojas_();
    pfLeerConfig_();
    var primero = clases[0].destino;
    if (!p.mantenerSeleccion) {
      try { hoja.getRange(primero.fila, primero.columna).activate(); } catch (eA) { /* nada */ }
    }
    return {
      ok: true, nuevo: texto, fila: primero.fila, columna: primero.columna,
      mensaje: texto + (existente ? " ahora tiene" : " creado con") + " el horario de " + p.paralelo + " (" +
        clases.map(function (c) { return c.bloque; }).join(", ") + ")" +
        (existente ? "." : " y agregado a " + cfg.hojaCursos + " en la fila " + filaNueva + ".") +
        " Regenera la fotografía para repartirle alumnos."
    };
  } finally {
    if (candado) candado.releaseLock();
  }
}

// ======================================================================
// PF_Congelar.gs — lo que queda: leer el respaldo de fórmulas de una versión
// anterior, que congelaba ResumenHorarios en una hoja oculta (para repararla).
// ======================================================================

var PF_PREFIJO_FORMULA = "F:";   // en la hoja oculta, para que la fórmula quede como texto

function pfHojaDeFormulas_(nombre) { return "_Formulas" + nombre.replace(/[^A-Za-z0-9]/g, ""); }

/** Tramos de filas seguidas con fórmula en una columna: [[desde, hasta]] (0-based, inclusive). */
function pfTramosConFormula_(formulas, col) {
  var tramos = [], inicio = -1;
  for (var r = 0; r <= formulas.length; r++) {
    var hay = r < formulas.length && formulas[r][col];
    if (hay && inicio < 0) inicio = r;
    if (!hay && inicio >= 0) { tramos.push([inicio, r - 1]); inicio = -1; }
  }
  return tramos;
}

/** Pura: de la matriz de fórmulas al contenido de la hoja de respaldo (y de vuelta). */
function pfRespaldoDeFormulas_(formulas) {
  return formulas.map(function (f) { return f.map(function (x) { return x ? PF_PREFIJO_FORMULA + x : ""; }); });
}
function pfFormulasDeRespaldo_(respaldo) {
  return respaldo.map(function (f) {
    return f.map(function (x) { var t = String(x || ""); return t.indexOf(PF_PREFIJO_FORMULA) === 0 ? t.slice(PF_PREFIJO_FORMULA.length) : ""; });
  });
}

/** Escribe fórmulas o valores solo en las celdas que tienen fórmula, por tramos (no toca las demás). */
function pfEscribirPorTramos_(hoja, formulas, matriz, comoFormula) {
  var ancho = formulas.length ? formulas[0].length : 0, escrituras = 0;
  for (var c = 0; c < ancho; c++) {
    pfTramosConFormula_(formulas, c).forEach(function (t) {
      var bloque = [];
      for (var r = t[0]; r <= t[1]; r++) bloque.push([matriz[r][c]]);
      var rango = hoja.getRange(t[0] + 1, c + 1, bloque.length, 1);
      if (comoFormula) rango.setFormulas(bloque); else rango.setValues(bloque);
      escrituras++;
    });
  }
  return escrituras;
}

// ======================================================================
// PF_ResumenHorarios.gs — las columnas CATEDRA..LABORATORIO, calculadas con un botón
// ======================================================================
//
// Antes eran una fórmula por celda que recorría HorariosYSalas entera (lento).
// Ahora el botón las calcula aquí y escribe valores, con el mismo texto que daba
// la fórmula: "Lu 5 - 6 (IBC 2-6)", una línea por clase, en orden de bloque y,
// dentro del bloque, en el orden de salas de la fórmula (sin IBC 2-B, la réplica).
// Las demás columnas de ResumenHorarios no se tocan.

/** Orden de las salas (por la columna Curso de cada una) que usaba la fórmula. Las salas nuevas van al final. */
var PF_ORDEN_SALAS_RESUMEN = ["D", "BG", "I", "N", "S", "BB", "X", "AC", "AH", "AM", "AW", "BL", "BQ", "BV",
                              "CA", "CF", "CK", "CP", "CU", "CZ", "DE", "DJ", "DO"];

function pfColumnasResumen_(datosHorario, cfg) {
  var todas = pfColumnasDeSala_(datosHorario), replicas = pfColumnasReplica_(datosHorario, cfg).replica;
  var orden = PF_ORDEN_SALAS_RESUMEN.map(function (l) { return pfNumeroColumna_(l) - 1; }).filter(function (c) { return todas.indexOf(c) !== -1; });
  todas.forEach(function (c) { if (orden.indexOf(c) === -1 && !(c in replicas)) orden.push(c); });
  return orden.filter(function (c) { return !(c in replicas); });
}

/**
 * Pura: el texto de cada celda de las columnas de actividad para cada código.
 * codigos: ["ICD1341-1", ...]; actividades: ["CATEDRA", "AYUDANTIA", ...] (los títulos de las columnas).
 * Devuelve una matriz [código][actividad] de textos.
 */
function pfTextosResumen_(datosHorario, codigos, actividades, cfg) {
  var columnas = pfColumnasResumen_(datosHorario, cfg);
  // Nombre de la sala de cada columna (para las clases que piden A3: "IBC 2-6/A3").
  var nombreSala = {};
  pfSalas_(datosHorario, columnas).forEach(function (x) { nombreSala[x.columna] = x.nombre; });
  var indice = {};   // "CODIGO|ACTIVIDAD" -> [líneas]
  for (var f = 0; f < datosHorario.length; f++) {
    var fila = datosHorario[f] || [];
    for (var k = 0; k < columnas.length; k++) {
      var c = columnas[k], curso = pfTexto_(fila[c]).toUpperCase();
      if (!curso) continue;
      var clave = curso + "|" + pfTexto_(fila[c + 1]).toUpperCase();
      var sala = pfTexto_(fila[c + 3]);
      if (pfEsMarcaA3_(sala)) sala = (nombreSala[c] || "") + "/A3";
      (indice[clave] = indice[clave] || []).push(pfTexto_(fila[0]) + " (" + sala + ")");
    }
  }
  return codigos.map(function (cod) {
    return actividades.map(function (a) {
      var l = indice[pfTexto_(cod).toUpperCase() + "|" + pfTexto_(a).toUpperCase()];
      return l ? l.join("\n") : "";
    });
  });
}

/** Menú, app y botón dibujado en la hoja: recalcula las columnas de actividad de ResumenHorarios. */
function pfActualizarResumenHorarios() {
  pfEmpezar_();
  var t0 = Date.now();
  try {
    var cfg = pfLeerConfig_();
    var libro = pfLibro_(), hoja = libro.getSheetByName("ResumenHorarios");
    if (!hoja) return pfAvisarResumen_({ error: "No encontré la hoja ResumenHorarios." });
    // Una versión anterior congelaba fórmulas en una hoja oculta: se reponen las livianas que hubiera
    // dejado como valores, y la hoja oculta se borra.
    var respaldo = libro.getSheetByName(pfHojaDeFormulas_("ResumenHorarios"));
    if (respaldo) {
      var todas = pfFormulasDeRespaldo_(respaldo.getDataRange().getValues());
      var livianas = todas.map(function (f) { return f.map(function (x) { return x && !/HorariosYSalas!/i.test(x) ? x : ""; }); });
      pfEscribirPorTramos_(hoja, livianas, livianas, true);
      libro.deleteSheet(respaldo);
    }
    var ultima = hoja.getLastRow();
    if (ultima < 3) return pfAvisarResumen_({ error: "ResumenHorarios no tiene filas de cursos." });
    var encabezado = hoja.getRange(2, 1, 1, hoja.getLastColumn()).getValues()[0].map(function (t) { return pfTexto_(t).toUpperCase(); });
    var cols = ["CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"].map(function (t) { return encabezado.indexOf(t); });
    if (cols.some(function (c) { return c < 0; })) return pfAvisarResumen_({ error: "No encontré las columnas CATEDRA, AYUDANTIA, TALLER y LABORATORIO en la fila 2 de ResumenHorarios." });
    var desde = Math.min.apply(null, cols), hasta = Math.max.apply(null, cols);
    var codigos = hoja.getRange(3, 1, ultima - 2, 1).getValues().map(function (f) { return f[0]; });
    var datos = pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
    var textos = pfTextosResumen_(datos, codigos, ["CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"], cfg);
    // Una sola escritura para las cuatro columnas (si están juntas); las filas sin código quedan como estaban.
    var actuales = hoja.getRange(3, desde + 1, ultima - 2, hasta - desde + 1).getValues();
    var salida = actuales.map(function (f, i) {
      if (!pfTexto_(codigos[i])) return f;
      var nueva = f.slice();
      cols.forEach(function (c, k) { nueva[c - desde] = textos[i][k]; });
      return nueva;
    });
    hoja.getRange(3, desde + 1, salida.length, hasta - desde + 1).setValues(salida);
    var n = codigos.filter(function (x) { return pfTexto_(x); }).length;
    return pfAvisarResumen_({ ok: true, mensaje: "ResumenHorarios actualizada: horario de " + n + " paralelos escrito desde " + cfg.hojaHorarios +
      " en " + pfFmt_(Math.round((Date.now() - t0) / 100) / 10) + " s. Las demás columnas no se tocaron." });
  } catch (e) {
    return pfAvisarResumen_({ error: (e && e.message) ? e.message : String(e) });
  }
}

function pfAvisarResumen_(r) {
  try { SpreadsheetApp.getActive().toast(r.error || r.mensaje, "ResumenHorarios", 8); } catch (e) { /* sin interfaz (app) */ }
  return r;
}

// ======================================================================
// PF_App.gs — la app de horarios
// ======================================================================

/**
 * La app (archivo HTML "PF_App" del proyecto) carga todo una vez y calcula en el
 * navegador, con el MISMO motor que el panel: estas funciones se le envían tal
 * cual (su código fuente), así que la app y el panel nunca dan cifras distintas.
 * Son las funciones puras: no tocan SpreadsheetApp.
 */
var PF_MOTOR_FUNCIONES = [
  "pfConfigPorDefecto", "pfFmt_", "pfMiles_", "pfTexto_", "pfRandom_", "pfBarajar_", "pfNormalizarDia_",
  "pfNormalizarParalelo_", "pfCursoDesdeParalelo_", "pfEsExterno_", "pfNormalizarCurso_", "pfColumnasDeSala_",
  "pfConstruirCatalogo_", "pfAsignarAlumno_", "pfOcupacionDesdeFotografia_", "pfOcupacionCompleta_",
  "pfCambiarOcupacion_", "pfCeros_", "pfSumarBloques_", "pfBacktrack_", "pfBusquedaLocal_", "pfVentanaDeConteos_",
  "pfBloquesDesdeConteos_", "pfIdsBloques_", "pfEtiquetaBloque_", "pfVentana_", "pfVentanaCruda_", "pfVentanaDia_",
  "pfUmbralVentana_", "pfPenalizarVentana_", "pfBloquesDeAlumno_", "pfChoques_", "pfMetricasAlumno_",
  "pfEstadoDesdeFotografia_", "pfDesbalanceAsignatura_", "pfDesbalancePromedio_", "pfDistribucion_",
  "pfNombreComparable_", "pfBuscarColumna_", "pfSepararIniciales_", "pfRecursos_", "pfProfesorDelParalelo_",
  "pfOtrosEn_", "pfConflictos_", "pfSiglaDeProfesor_", "pfPuedeEnBloque_", "pfListaProfesores_", "pfIndiceInverso_",
  "pfClonarEstado_", "pfMoverEnHistograma_", "pfBloquesConMovimiento_", "pfPrepararMovimiento_", "pfMetricasTrasMover_",
  "pfAplicarMovimiento_", "pfSugerencias_", "pfCompararSugerencias_", "pfSugerenciaMejora_", "pfChoquesDelParalelo_",
  "pfConflictosDelParalelo_", "pfChoquesPorBloque_", "pfConflictosDelBloque_", "pfBloquesDelParalelo_",
  "pfPorQueReparto_", "pfCambiosDesdeFoto_", "pfContexto_", "pfChoquesPrincipales_", "pfArmarResumen_",
  "pfResumenTrasMovimiento_", "pfDecodificarFotografia_", "pfIdBloqueDeFila_", "pfFilaDeBloque_", "pfSalas_",
  "pfSalasLibres_", "pfEstudiantesDeCelda_", "pfNotaExcluida_",
  "pfCursosPorAlumno_", "pfConstruirFotografia_", "pfCodificarFotografia_", "pfDiagnosticoReparto_", "pfCombinaciones_",
  "pfColumnasReplica_", "pfHorasDelParalelo_", "pfComparaHoras_", "pfRevisarHoras_", "pfTextoHoras_", "pfHuellaGrilla_", "pfFotoGrilla_", "pfEsMarcaA3_",
  "pfProfesoresDeClase_", "pfParalelosConTaller_"
];
var PF_MOTOR_CONSTANTES = [
  "PF_DIAS", "PF_DIAS_TEXTO", "PF_BLOQUES", "PF_BLOQUES_TEXTO", "PF_TOTAL_DIAS", "PF_BLOQUES_POR_DIA",
  "PF_TOTAL_BLOQUES", "PF_REPLICAS_POR_DEFECTO", "PF_ACTIVIDADES_CON_PROFESOR", "PF_NOMBRE_ACTIVIDAD", "PF_TIPOS_ACTIVIDAD",
  "PF_TIPOS_HORAS"
];

/** Código del motor para la app: las constantes y las funciones de arriba. */
function pfMotorJs_() {
  var g = (typeof globalThis !== "undefined") ? globalThis : this;
  var partes = ["var PF_MEMO = {};"];
  PF_MOTOR_CONSTANTES.forEach(function (n) { partes.push("var " + n + " = " + JSON.stringify(g[n]) + ";"); });
  PF_MOTOR_FUNCIONES.forEach(function (n) {
    if (typeof g[n] !== "function") throw new Error("Falta la función " + n + " para la app.");
    partes.push(String(g[n]));
  });
  // Dentro de un <script>, "</" podría cerrarlo: se escapa (en código JS "<\/" es lo mismo).
  return partes.join("\n").replace(/<\//g, "<\\/");
}

function pfHtmlApp_() {
  var t = HtmlService.createTemplateFromFile("PF_App");
  t.motor = pfMotorJs_();
  return t.evaluate().setTitle("Horarios — app de programación");
}

/** Menú: abre la app en una ventana grande sobre la planilla. */
function pfAbrirApp() {
  SpreadsheetApp.getUi().showModelessDialog(pfHtmlApp_().setWidth(1500).setHeight(920), "Horarios — app de programación");
}

/**
 * Para abrir la app en una pestaña propia del navegador: en un archivo del
 * proyecto (si no existe ya un doGet), agrega  function doGet() { return pfAppWeb(); }
 * y publícala en Implementar > Nueva implementación > Aplicación web.
 */
function pfAppWeb() {
  return pfHtmlApp_().addMetaTag("viewport", "width=device-width, initial-scale=1");
}

/**
 * Huella del contenido de la grilla (curso y actividad de cada sala): cambia con
 * cualquier edición a mano en HorariosYSalas. Pura.
 */
function pfHuellaGrilla_(datos) {
  var cols = pfColumnasDeSala_(datos), h = 5381;
  for (var f = 2; f < datos.length; f++) {
    for (var k = 0; k < cols.length; k++) {
      var t = pfTexto_(datos[f][cols[k]]) + "|" + pfTexto_(datos[f][cols[k] + 1]) + ";";
      for (var i = 0; i < t.length; i++) h = ((h * 33) ^ t.charCodeAt(i)) >>> 0;
    }
  }
  return h.toString(36);
}

/**
 * Foto liviana de la grilla (curso y actividad de cada sala con algo escrito), para
 * decir al abrir la app qué cambió desde la última vez. Se guarda en una hoja oculta.
 */
var PF_HOJA_ULTIMA_GRILLA = "_UltimaGrillaApp";
function pfFotoGrilla_(datos) {
  var cols = pfColumnasDeSala_(datos), celdas = [];
  for (var f = 2; f < datos.length; f++) {
    cols.forEach(function (c) {
      var t = pfTexto_(datos[f][c]);
      if (t) celdas.push([f, c, t, pfTexto_(datos[f][c + 1])]);
    });
  }
  return celdas;
}
function pfLeerUltimaGrilla_() {
  try {
    var h = pfLibro_().getSheetByName(PF_HOJA_ULTIMA_GRILLA);
    if (!h) return null;
    var t = String(h.getRange(1, 1).getValue() || "");
    return t ? JSON.parse(t) : null;
  } catch (e) { return null; }
}
function pfGuardarUltimaGrilla_(datos) {
  try {
    var libro = pfLibro_(), h = libro.getSheetByName(PF_HOJA_ULTIMA_GRILLA);
    if (!h) { h = libro.insertSheet(PF_HOJA_ULTIMA_GRILLA); h.hideSheet(); }
    h.getRange(1, 1).setValue(JSON.stringify(pfFotoGrilla_(datos)));
  } catch (e) { /* si no se puede, la app simplemente no dirá qué cambió */ }
}

/** Consulta liviana de la app: solo la huella de la grilla, para saber si cambió. */
function pfHuellaApp() {
  try {
    var cfg = pfConfigPorDefecto();
    var hoja = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(cfg.hojaHorarios);
    return { huella: hoja ? pfHuellaGrilla_(hoja.getDataRange().getValues()) : "" };
  } catch (e) {
    return { error: (e && e.message) ? e.message : String(e) };
  }
}

/** Columna Profesores de la hoja de cursos, por paralelo (para paralelos sin clases en la grilla). */
function pfProfesoresDeCursos_(cfg) {
  try {
    var hoja = pfHojaOpcional_(cfg.hojaCursos);
    if (!hoja || hoja.getLastRow() < 2) return {};
    var colD = pfNumeroColumna_(cfg.columnaParaleloCursos), colH = pfNumeroColumna_(cfg.columnaProfesorCursos);
    var desde = Math.min(colD, colH), hasta = Math.max(colD, colH);
    var v = hoja.getRange(2, desde, hoja.getLastRow() - 1, hasta - desde + 1).getValues(), out = {};
    v.forEach(function (f) {
      var p = pfNormalizarParalelo_(f[colD - desde]), t = pfTexto_(f[colH - desde]);
      if (p && t) out[p] = t;
    });
    return out;
  } catch (e) { return {}; }
}

/**
 * DIRECTORIO: nombre, correo y tipo (PLANTA o AGREGADO) de cada profesor, por encabezado
 * (Profesores, Correos, TIPO). [] si no está la hoja.
 */
function pfLeerDirectorio_(cfg) {
  try {
    var hoja = pfHojaOpcional_(cfg.hojaDirectorio);
    if (!hoja || hoja.getLastRow() < 2) return [];
    var datos = hoja.getRange(1, 1, hoja.getLastRow(), hoja.getLastColumn()).getValues();
    var enc = datos[0].map(function (t) { return pfTexto_(t).toUpperCase(); });
    var iN = enc.findIndex(function (t) { return /PROFESOR|NOMBRE/.test(t); }), iC = enc.findIndex(function (t) { return /CORREO|MAIL/.test(t); }), iT = enc.indexOf("TIPO");
    if (iN < 0) iN = 0;
    var out = [];
    for (var r = 1; r < datos.length; r++) {
      var n = pfTexto_(datos[r][iN]);
      if (!n) continue;
      out.push({ nombre: n, correo: iC >= 0 ? pfTexto_(datos[r][iC]) : "", tipo: iT >= 0 ? pfTexto_(datos[r][iT]).toUpperCase() : "" });
    }
    return out;
  } catch (e) { return []; }
}

/** Lo que la app necesita, en una sola llamada. */
function pfDatosApp() {
  pfEmpezar_();
  try {
    PF_MEMO.listasFrescas = true;
    var cfg = pfLeerConfig_();
    var datos = pfHoja_(cfg.hojaHorarios).getDataRange().getValues();
    var catalogo = pfConstruirCatalogo_(datos, cfg);
    var rev = pfRevisarFotografia_(cfg, catalogo, true);
    // Sin fotografía al día, la app la genera ella misma a partir de PREDICCION.
    var foto = rev.alDia ? pfLeerFotografia_(cfg) : null;
    var leida = (rev.alDia && pfLeerMetaFotografia_(cfg)) || {}, meta = leida.meta || {};
    // PREDICCION compacta: cada asignatura (tal como está escrita) es un número; cada lista
    // distinta va una vez, como números; y cada alumno es el número de su lista. La app
    // reconstruye el texto exacto, así que la fotografía sale idéntica a la del panel.
    var pred = pfLeerPrediccion_(cfg), tokens = [], idToken = {}, listas = [], posicion = {}, indices = [];
    for (var ip = 1; ip < pred.length; ip++) {
      var texto = pfTexto_(pred[ip][1]);
      if (!(texto in posicion)) {
        posicion[texto] = listas.length;
        listas.push(texto.split(",").map(function (tok) {
          if (!(tok in idToken)) { idToken[tok] = tokens.length; tokens.push(tok); }
          return idToken[tok].toString(36);
        }).join("."));
      }
      indices.push(posicion[texto].toString(36));
    }
    var cfgApp = {};
    ["asignaturasSemestre", "paralelosCursos", "nombresAsignaturas", "semestresAsignaturas", "carrerasAsignaturas", "horasMallas", "tiposAsignaturas", "audienciasAsignaturas", "hojaAsignaturasUsada",
     "ventanaIdeal", "semilla", "bloquesProtegidos", "exigirParaleloEnCursos", "corregirSiglasConGuion",
     "hojaHorarios", "hojaCursos", "columnaParaleloCursos"].forEach(function (k) { cfgApp[k] = cfg[k]; });
    cfgApp.usarBusquedaLocal = (typeof meta.busquedaLocal === "boolean") ? meta.busquedaLocal : !!cfg.usarBusquedaLocal;
    // google.script.run no transmite fechas: todo como texto o número.
    var grilla = datos.map(function (f) {
      return f.map(function (v) { return (v instanceof Date) ? String(v) : v; });
    });
    // Cómo estaba la grilla la última vez que se abrió la app (para decir qué cambió), y se guarda la de ahora.
    var anterior = pfLeerUltimaGrilla_();
    pfGuardarUltimaGrilla_(datos);
    return {
      grilla: grilla, grillaAnterior: anterior, huellaGrilla: pfHuellaGrilla_(datos), directorio: pfLeerDirectorio_(cfg), profesoresCursos: pfProfesoresDeCursos_(cfg), foto: foto ? pfCodificarFotografia_(foto) : null, motivoFoto: rev.alDia ? "" : rev.motivo,
      prediccion: { tokens: tokens, listas: listas.join(";"), indices: indices.join(",") },
      replicasSugeridas: pfSugerenciaReplicas_(cfg),
      replicas: meta.replicas || PF_REPLICAS_POR_DEFECTO,
      busquedaLocal: cfgApp.usarBusquedaLocal, fotoBloques: meta.bloques || null,
      marca: leida.marca || "", sello: leida.sello || "", cfg: cfgApp,
      reubicarAfectados: !!cfg.reubicarAfectados
    };
  } catch (e) {
    return { error: (e && e.message) ? e.message : String(e) };
  }
}

/**
 * Agrega una clase de un paralelo (que ya está en la hoja de cursos) en una sala
 * libre: escribe el curso y la actividad; las demás celdas de la sala son fórmulas.
 * c = { paralelo (texto, p. ej. "ICI1241-7"), actividad, destino, columnaDestino }
 */
function pfAgregarClase_(c) {
  var cfg = pfLeerConfig_();
  var hoja = pfHoja_(cfg.hojaHorarios);
  var datos = hoja.getDataRange().getValues();
  var id = pfNormalizarParalelo_(c.paralelo);
  if (!id) return { error: "Falta el paralelo." };
  if (cfg.exigirParaleloEnCursos && (cfg.paralelosCursos || []).length && cfg.paralelosCursos.indexOf(id) === -1) {
    return { error: c.paralelo + " no está en " + cfg.hojaCursos + ": agrégalo ahí primero." };
  }
  var actividad = pfTexto_(c.actividad).toUpperCase();
  if (!PF_NOMBRE_ACTIVIDAD[actividad]) return { error: "Actividad no reconocida: " + c.actividad + "." };
  var destino = Number(c.destino), fd = pfFilaDeBloque_(datos, destino), cd = Number(c.columnaDestino) - 1;
  if (fd < 0) return { error: "No encontré el bloque de destino en la hoja." };
  if (pfColumnasDeSala_(datos).indexOf(cd) === -1) return { error: "La sala elegida no es válida." };
  if (cd in pfColumnasReplica_(datos, cfg).replica) return { error: "Esa sala es una réplica de otra: elige una sala de verdad." };
  if (pfTexto_(datos[fd][cd])) return { error: "La sala elegida ya está ocupada en " + pfEtiquetaBloque_(destino) + "." };
  var catalogo = pfConstruirCatalogo_(datos, cfg);
  if ((catalogo.bloquesPorParalelo[id] || []).indexOf(destino) !== -1) {
    return { error: c.paralelo + " ya tiene una clase en " + pfEtiquetaBloque_(destino) + "." };
  }
  var formulas = hoja.getRange(fd + 1, cd + 1, 1, 2).getFormulas()[0];
  if (!formulas[0]) hoja.getRange(fd + 1, cd + 1).setValue(pfTexto_(c.paralelo));
  if (!formulas[1]) hoja.getRange(fd + 1, cd + 2).setValue(actividad);
  var sala = "";
  pfSalas_(datos, catalogo.columnasDeSala).forEach(function (s) { if (s.columna === cd) sala = s.nombre; });
  return { ok: true, mensaje: pfTexto_(c.paralelo) + ": " + PF_NOMBRE_ACTIVIDAD[actividad].toLowerCase() + " agregada en " +
    pfEtiquetaBloque_(destino) + " (" + sala + ")." };
}

/**
 * Guarda en _Fotografia la fotografía generada en la app (con su marca, la
 * estimación de la K y las celdas fuera de la simulación), como si se hubiera
 * regenerado desde el panel. Devuelve la marca nueva para seguir guardando cambios.
 */
function pfGuardarFotografiaApp(codificada, replicas, busquedaLocal) {
  pfEmpezar_();
  try {
    PF_MEMO.listasFrescas = true;
    var cfg = pfFijarMejoraLocal_(pfLeerConfig_(), !!busquedaLocal);
    var n = pfLeerReplicas_(replicas, null);
    if (n === null) return { error: "Las réplicas tienen que ser un número entero entre 1 y 1000." };
    var info = pfRegenerarFotografia_(cfg, null, true, n, pfDecodificarFotografia_(codificada));
    pfOlvidarMeta_();
    var leida = pfLeerMetaFotografia_(cfg) || {};
    return { ok: true, sello: leida.sello || "", marca: leida.marca || "", estimacion: info.estimacion, filtro: info.filtro };
  } catch (e) {
    return { error: (e && e.message) ? e.message : String(e) };
  }
}

// ---------------------------------------------------------------------------
// Cambiar el tipo de una clase o eliminarla (panel, y respaldo del guardado de la app)
// ---------------------------------------------------------------------------

/** La celda (fila, columna; 1-based) debe tener ese paralelo. Devuelve { datos, f, c, colReplica } o { error }. */
function pfCeldaDeClase_(hoja, cfg, c) {
  var datos = hoja.getDataRange().getValues();
  var f = Number(c.fila) - 1, col = Number(c.columna) - 1;
  if (pfNormalizarParalelo_((datos[f] || [])[col]) !== pfNormalizarParalelo_(c.paralelo)) {
    return { error: "La hoja cambió: " + c.paralelo + " ya no está en esa celda. Vuelve a seleccionarlo." };
  }
  var rep = pfColumnasReplica_(datos, cfg);
  var colReplica = (col in rep.real) && pfNormalizarParalelo_(datos[f][rep.real[col]]) === pfNormalizarParalelo_(c.paralelo) ? rep.real[col] : -1;
  return { datos: datos, f: f, c: col, colReplica: colReplica };
}

/** c = { paralelo, fila, columna, actividad } */
function pfCambiarActividad_(c) {
  var cfg = pfLeerConfig_(), hoja = pfHoja_(cfg.hojaHorarios);
  var actividad = pfTexto_(c.actividad).toUpperCase();
  if (!PF_NOMBRE_ACTIVIDAD[actividad]) return { error: "Tipo de clase no reconocido: " + c.actividad + "." };
  var x = pfCeldaDeClase_(hoja, cfg, c);
  if (x.error) return x;
  var antes = pfTexto_(x.datos[x.f][x.c + 1]);
  [x.c].concat(x.colReplica >= 0 ? [x.colReplica] : []).forEach(function (col) {
    if (!hoja.getRange(x.f + 1, col + 2).getFormula()) hoja.getRange(x.f + 1, col + 2).setValue(actividad);
  });
  return { ok: true, fila: x.f + 1, columna: x.c + 1,
           mensaje: pfTexto_(c.paralelo) + " en " + pfTexto_(x.datos[x.f][0]) + ": " + (PF_NOMBRE_ACTIVIDAD[antes] || antes || "sin tipo").toLowerCase() +
             " → " + PF_NOMBRE_ACTIVIDAD[actividad].toLowerCase() + "." };
}

/** c = { paralelo, fila, columna }: borra curso, actividad y lo que no sea fórmula, y su color (también de su réplica). */
function pfEliminarClase_(c) {
  var cfg = pfLeerConfig_(), hoja = pfHoja_(cfg.hojaHorarios);
  var x = pfCeldaDeClase_(hoja, cfg, c);
  if (x.error) return x;
  var bloque = pfTexto_(x.datos[x.f][0]), actividad = pfTexto_(x.datos[x.f][x.c + 1]);
  [x.c].concat(x.colReplica >= 0 ? [x.colReplica] : []).forEach(function (col) {
    var r = hoja.getRange(x.f + 1, col + 1, 1, 5), fs = r.getFormulas()[0];
    for (var o = 0; o < 5; o++) {
      if (o === 3 || fs[o]) continue;    // la columna Sala y las fórmulas se dejan
      var celda = hoja.getRange(x.f + 1, col + 1 + o);
      celda.setValue(""); celda.setBackground(null); celda.setNote("");
    }
  });
  var catalogo = pfConstruirCatalogo_(hoja.getDataRange().getValues(), cfg);
  var quedan = (catalogo.bloquesPorParalelo[pfNormalizarParalelo_(c.paralelo)] || []).length;
  return { ok: true, quedan: quedan,
           mensaje: "Se eliminó " + (PF_NOMBRE_ACTIVIDAD[actividad.toUpperCase()] || "la clase").toLowerCase() + " de " + pfTexto_(c.paralelo) + " en " + bloque +
             (x.colReplica >= 0 ? " (y su réplica)" : "") + "." + (quedan ? "" : " Era su última clase: regenera la fotografía para repartir a sus alumnos.") };
}

/** Panel: cambiar tipo. p = { paralelo, fila, columna, actividad } */
function pfCambiarActividadPanel(p) {
  pfEmpezar_();
  var candado = null;
  try { candado = LockService.getDocumentLock(); } catch (e) { candado = null; }
  if (candado && !candado.tryLock(30000)) return { error: "Otra persona está modificando el horario. Intenta de nuevo." };
  try { return pfCambiarActividad_(p); } catch (e) { return { error: (e && e.message) ? e.message : String(e) }; }
  finally { if (candado) candado.releaseLock(); }
}

/** Panel: eliminar la clase. p = { paralelo, fila, columna } */
function pfEliminarClasePanel(p) {
  pfEmpezar_();
  var candado = null;
  try { candado = LockService.getDocumentLock(); } catch (e) { candado = null; }
  if (candado && !candado.tryLock(30000)) return { error: "Otra persona está modificando el horario. Intenta de nuevo." };
  try {
    var r = pfEliminarClase_(p);
    if (r.ok && r.quedan) {
      // El panel sigue con el mismo paralelo, en otra de sus clases.
      var cfg = pfLeerConfig_(), cat = pfConstruirCatalogo_(pfHoja_(cfg.hojaHorarios).getDataRange().getValues(), cfg);
      var e = cat.entradas.filter(function (x) { return x.paralelo === pfNormalizarParalelo_(p.paralelo) && !x.replica; })[0];
      if (e) { r.fila = e.fila + 1; r.columna = e.columna + 1; }
    }
    return r;
  } catch (e) { return { error: (e && e.message) ? e.message : String(e) }; }
  finally { if (candado) candado.releaseLock(); }
}

/**
 * Escribe en la hoja "Tabla horarios" la tabla que armó la app (paralelos,
 * carreras y horarios, un bloque por asignatura) y devuelve su enlace, para
 * descargarla o compartirla. grupos = [{ encabezado: [...], filas: [[...]] }]
 */
function pfExportarTablaApp(grupos) {
  pfEmpezar_();
  try {
    var libro = pfLibro_(), nombre = "Tabla horarios";
    var hoja = libro.getSheetByName(nombre) || libro.insertSheet(nombre);
    hoja.clear();
    var ancho = 0;
    (grupos || []).forEach(function (g) { ancho = Math.max(ancho, g.encabezado.length); });
    if (!ancho) return { error: "No hay asignaturas elegidas." };
    var filas = [], negritas = [];
    grupos.forEach(function (g, i) {
      if (i) filas.push([]);
      negritas.push(filas.length);
      filas.push(g.encabezado);
      g.filas.forEach(function (f) { filas.push(f); });
    });
    var matriz = filas.map(function (f) { var x = f.slice(); while (x.length < ancho) x.push(""); return x; });
    // Todo como texto: que ni Sheets ni Excel conviertan "7-8" o "ICI 1241-1" en fechas o números.
    hoja.getRange(1, 1, matriz.length, ancho).setNumberFormat("@").setValues(matriz).setWrap(true).setVerticalAlignment("top");
    negritas.forEach(function (r) { hoja.getRange(r + 1, 1, 1, ancho).setFontWeight("bold").setBackground("#e8eef8"); });
    hoja.setColumnWidth(1, 120); hoja.setColumnWidth(2, 330);
    for (var c = 3; c <= ancho; c++) hoja.setColumnWidth(c, 150);
    return { ok: true, url: libro.getUrl() + "#gid=" + hoja.getSheetId(),
             mensaje: "Tabla escrita en la hoja «" + nombre + "» (" + grupos.length + (grupos.length === 1 ? " asignatura" : " asignaturas") + ")." };
  } catch (e) {
    return { error: (e && e.message) ? e.message : String(e) };
  }
}

/**
 * Escribe las marcas A3: [{ fila, columna (la de Curso, 1-based), marcar, restaurar: "formula" | texto }].
 * Al quitar una marca con "formula", se copia la fórmula que usan las otras celdas Sala de esa
 * misma sala (en notación R1C1, sirva a la celda que sirva); si no hay ninguna, =<columna>$1.
 */
function pfEscribirMarcasA3_(hoja, marcas) {
  var n = 0, ultima = hoja.getLastRow(), porColumna = {};
  function formulaDeLaSala(colSala) {
    if (colSala in porColumna) return porColumna[colSala];
    var hallada = null;
    if (ultima >= 3) {
      var r = hoja.getRange(3, colSala, ultima - 2, 1);
      var f1 = r.getFormulasR1C1 ? r.getFormulasR1C1() : null, fa = r.getFormulas();
      for (var i = 0; i < fa.length && !hallada; i++) {
        if (f1 && f1[i][0]) hallada = { r1c1: f1[i][0] };
        else if (fa[i][0]) hallada = { a1: fa[i][0] };
      }
    }
    return (porColumna[colSala] = hallada);
  }
  (marcas || []).forEach(function (m) {
    var colSala = m.columna + 3, celda = hoja.getRange(m.fila, colSala);
    if (m.marcar) celda.setValue("A3*");
    else if (m.restaurar === "formula") {
      var f = formulaDeLaSala(colSala);
      if (f && f.r1c1 && celda.setFormulaR1C1) celda.setFormulaR1C1(f.r1c1);
      else if (f && f.a1 && /\$\d+$/.test(f.a1) && !/[A-Z]+\d/.test(f.a1.replace(/[A-Z]+\$\d+/g, ""))) celda.setFormula(f.a1);   // =X$1: no depende de la fila
      else celda.setFormula("=" + pfLetraColumna_(m.columna - 1) + "$1");
    }
    else celda.setValue(m.restaurar || "");
    n++;
  });
  return n;
}

/**
 * Escribe la columna Profesores de la hoja de cursos para varios paralelos.
 * lista = [{ paralelo, texto }]. Devuelve cuántos escribió y los que no encontró.
 */
function pfEscribirProfesores_(cfg, lista) {
  var hojaC = pfHoja_(cfg.hojaCursos), ultima = hojaC.getLastRow();
  var colD = pfNumeroColumna_(cfg.columnaParaleloCursos), colH = pfNumeroColumna_(cfg.columnaProfesorCursos);
  var d = ultima >= 2 ? hojaC.getRange(2, colD, ultima - 1, 1).getValues() : [];
  var n = 0, faltan = [];
  (lista || []).forEach(function (x) {
    var fila = pfFilaDeCurso_(d, pfNormalizarParalelo_(x.paralelo));
    if (!fila) { faltan.push(x.paralelo); return; }
    hojaC.getRange(fila, colH).setValue(pfTexto_(x.texto).toUpperCase());
    n++;
  });
  return { escritos: n, faltan: faltan };
}

/**
 * Guarda de una vez el resultado final de la app (mucho más rápido que repetir
 * cada cambio): la app ya calculó la grilla y la fotografía con el mismo motor.
 *   p.celdas: [{ fila, columna, antes: [curso, actividad], despues: [curso, actividad] }]
 *             (1-based; la celda Curso de cada sala que cambió)
 *   p.movimientos: [[filaDe, colDe, filaA, colA]] en orden: colores y notas que se mueven
 *   p.foto: { codificada, replicas, busquedaLocal, bloquesFoto } o null si no cambió
 * Primero lee y revisa que esas celdas sigan como estaban al abrir la app; si alguna
 * cambió, no escribe nada. Luego escribe solo curso y actividad (no las fórmulas),
 * los formatos de una sola vez y la fotografía una vez. Sheets recalcula al final.
 */
function pfGuardarTodoApp(p) {
  pfEmpezar_();
  var t0 = Date.now();
  var candado = null;
  try { candado = LockService.getDocumentLock(); } catch (e) { candado = null; }
  if (candado && !candado.tryLock(30000)) return { error: "Otra persona está modificando la planilla. Intenta de nuevo." };
  try {
    var cfg = pfLeerConfig_();
    var leida = pfLeerMetaFotografia_(cfg) || {};
    if (p.selloInicial && leida.sello && leida.sello !== p.selloInicial) {
      return { error: "La fotografía de la planilla cambió desde que se abrió la app (¿alguien la regeneró o movió un curso?). " +
        "Vuelve a cargar la app; tus cambios quedan anotados para rehacerlos." };
    }
    // Con las marcas de choques puestas, el camino de a uno mantiene su copia de colores al día.
    if (pfHojaOpcional_("_MarcasPrevias")) return { usarCaminoAntiguo: true };

    var hoja = pfHoja_(cfg.hojaHorarios);
    var rango = hoja.getDataRange();
    var datos = rango.getValues(), formulas = rango.getFormulas();
    var celdas = p.celdas || [];
    // ¿Alguien (o tú, a mano) cambió la grilla desde que se abrió la app?
    var cambioExterno = p.huellaGrilla && pfHuellaGrilla_(datos) !== p.huellaGrilla;
    if (cambioExterno && !p.forzar) {
      return { planillaCambio: true, error: cfg.hojaHorarios + " cambió desde que abriste la app (por ejemplo, un cambio hecho a mano). " +
        "La app no tiene esos cambios: puedes guardar igual (tus cambios se escriben; la fotografía no, y al recargar la app la regenera con todo) o cancelar y recargar." };
    }
    if (cambioExterno) p.foto = null;   // la fotografía de la app no incluye los cambios de la planilla

    // 1. ¿Siguen como estaban? (si alguien cambió la hoja mientras tanto, no se escribe nada)
    var distintas = [];
    celdas.forEach(function (d) {
      var f = d.fila - 1, c = d.columna - 1, fila = datos[f] || [];
      var ahora = [pfTexto_(fila[c]), pfTexto_(fila[c + 1])];
      if (ahora[0] !== pfTexto_(d.antes[0]) || ahora[1] !== pfTexto_(d.antes[1])) distintas.push(pfTexto_(fila[0]) + " (columna " + d.columna + ")");
    });
    if (distintas.length) {
      return { error: "La hoja cambió desde que abriste la app en " + distintas.length + (distintas.length === 1 ? " celda" : " celdas") +
        " (" + distintas.slice(0, 3).join(", ") + (distintas.length > 3 ? "…" : "") + "): no se guardó nada. Vuelve a cargar la app." };
    }

    // 2. Formatos: se mueven en memoria (solo en las celdas sin fórmula, como al mover en el panel) y se escriben una vez.
    var movs = p.movimientos || [], limpiar = p.limpiar || [];
    var escriturasFormato = 0;
    if (movs.length || limpiar.length) {
      var fondos = rango.getBackgrounds(), colores = rango.getFontColors(), pesos = rango.getFontWeights(), notas = rango.getNotes();
      // Clases eliminadas: su color y sus notas se quitan (solo en las celdas sin fórmula).
      limpiar.forEach(function (m) {
        var f = m[0] - 1, c = m[1] - 1;
        pfOffsetsAMover_(formulas[f].slice(c, c + 5), formulas[f].slice(c, c + 5)).forEach(function (o) {
          fondos[f][c + o] = "#ffffff"; colores[f][c + o] = "#000000"; pesos[f][c + o] = "normal"; notas[f][c + o] = "";
        });
      });
      movs.forEach(function (m) {
        var fa = m[0] - 1, ca = m[1] - 1, fb = m[2] - 1, cb = m[3] - 1;
        var offs = pfOffsetsAMover_(formulas[fa].slice(ca, ca + 5), formulas[fb].slice(cb, cb + 5));
        offs.forEach(function (o) {
          [fondos, colores, pesos, notas].forEach(function (mat) {
            var t = mat[fa][ca + o]; mat[fa][ca + o] = mat[fb][cb + o]; mat[fb][cb + o] = t;
          });
        });
      });
      rango.setBackgrounds(fondos); rango.setFontColors(colores); rango.setFontWeights(pesos); rango.setNotes(notas);
      escriturasFormato = 4;
    }

    // 3. Curso y actividad de las salas que cambiaron (las fórmulas no se tocan). Sin lecturas entremedio.
    var escrituras = 0;
    celdas.forEach(function (d) {
      var f = d.fila - 1, c = d.columna - 1;
      var fc = formulas[f][c], fa2 = formulas[f][c + 1];
      if (!fc && !fa2) { hoja.getRange(d.fila, d.columna, 1, 2).setValues([[d.despues[0], d.despues[1]]]); escrituras++; }
      else {
        if (!fc) { hoja.getRange(d.fila, d.columna).setValue(d.despues[0]); escrituras++; }
        if (!fa2) { hoja.getRange(d.fila, d.columna + 1).setValue(d.despues[1]); escrituras++; }
      }
    });

    // 3a. Marcas de sala A3: en la celda Sala de la clase, "A3*"; al quitarla, vuelve la fórmula del nombre
    //     de la sala (=D$1) o, en columnas sin nombre en la fila 1 (PISCIS), el texto que tenía.
    var nA3 = pfEscribirMarcasA3_(hoja, p.marcasA3 || []);

    // 3b. Profesores cambiados en la app (por ejemplo, cátedra y taller invertidos): columna Profesores de la hoja de cursos.
    var textoProfes = "";
    if ((p.profesores || []).length) {
      var rp = pfEscribirProfesores_(cfg, p.profesores);
      textoProfes = " Profesores actualizados en " + cfg.hojaCursos + " para " + rp.escritos + (rp.escritos === 1 ? " paralelo" : " paralelos") +
        (rp.faltan.length ? " (no encontré: " + rp.faltan.join(", ") + ")" : "") + ".";
    }

    // 4. La fotografía final de la app, una vez (también la estimación de CursosYProfes).
    var textoFoto = "";
    if (p.foto) {
      var cfgF = pfFijarMejoraLocal_(cfg, !!p.foto.busquedaLocal);
      var n = pfLeerReplicas_(p.foto.replicas, null) || PF_REPLICAS_POR_DEFECTO;
      PF_MEMO.datosHorario = null;
      var info = pfRegenerarFotografia_(cfgF, null, true, n, pfDecodificarFotografia_(p.foto.codificada), p.foto.bloquesFoto || null);
      textoFoto = " Fotografía guardada." + (info && info.estimacion ? pfResumenEstimacion_(cfgF, info.estimacion) : "");
    }
    try { SpreadsheetApp.flush(); } catch (eF) { /* nada */ }
    var segundos = Math.round((Date.now() - t0) / 100) / 10;
    return { ok: true, celdas: celdas.length, segundos: segundos,
             mensaje: celdas.length + (celdas.length === 1 ? " celda" : " celdas") + " de " + cfg.hojaHorarios + " actualizadas" +
               (escriturasFormato ? ", con sus colores y notas" : "") + "." + (nA3 ? " Sala A3: " + nA3 + (nA3 === 1 ? " marca actualizada." : " marcas actualizadas.") : "") + textoProfes + textoFoto +
               (cambioExterno ? " La fotografía no se guardó porque la planilla tenía cambios que la app no veía: al recargar, la app la regenera." : "") +
               " (" + pfFmt_(segundos) + " s)" };
  } catch (e) {
    return { error: (e && e.message) ? e.message : String(e) };
  } finally {
    if (candado) candado.releaseLock();
  }
}

/**
 * Guarda en la planilla los cambios hechos en la app, en orden, con la misma
 * función que usa "Mover" del panel (que revalida cada uno). Se detiene en el
 * primero que falle. cambios = [{ paralelo, fila, columna, destino, columnaDestino, reubicar }]
 */
function pfGuardarCambiosApp(cambios, selloInicial) {
  pfEmpezar_();
  var cfg = pfLeerConfig_();
  var leida = pfLeerMetaFotografia_(cfg) || {};
  if (selloInicial && leida.sello && leida.sello !== selloInicial) {
    return { aplicados: 0, error: "La fotografía cambió desde que se abrió la app (¿alguien la regeneró o movió un curso?). " +
      "Vuelve a cargar la app; tus cambios quedan anotados para rehacerlos." };
  }
  var mensajes = [];
  for (var i = 0; i < (cambios || []).length; i++) {
    var c = cambios[i], r;
    // En el orden en que se hicieron en la app: clases agregadas, la fotografía que las acompaña y movimientos.
    if (c.tipo === "agregar") {
      pfEmpezar_(); PF_MEMO.listasFrescas = true;
      r = pfAgregarClase_(c);
    } else if (c.tipo === "actividad") {
      pfEmpezar_(); r = pfCambiarActividad_(c);
    } else if (c.tipo === "eliminar") {
      pfEmpezar_(); r = pfEliminarClase_(c);
    } else if (c.tipo === "marcasA3") {
      pfEmpezar_();
      var nm = pfEscribirMarcasA3_(pfHoja_(pfLeerConfig_().hojaHorarios), c.marcas || []);
      r = { ok: true, mensaje: "Sala A3: " + nm + " marcas actualizadas." };
    } else if (c.tipo === "profesores") {
      pfEmpezar_();
      var rpr = pfEscribirProfesores_(pfLeerConfig_(), [{ paralelo: c.paralelo, texto: c.texto }]);
      r = rpr.escritos ? { ok: true, mensaje: c.paralelo + ": profesores «" + c.texto + "»." } : { error: c.paralelo + " no está en " + pfLeerConfig_().hojaCursos + "." };
    } else if (c.tipo === "eliminarVarios") {
      // Cursos de la grilla que no están en la planilla: se borran celda por celda.
      var n = 0; r = null;
      for (var q = 0; q < (c.celdas || []).length; q++) {
        pfEmpezar_();
        var rq = pfEliminarClase_(c.celdas[q]);
        if (rq.error) { r = rq; break; }
        n++;
      }
      if (!r) r = { ok: true, mensaje: "Se eliminaron " + n + " celdas de cursos que no están en la planilla." };
    } else if (c.tipo === "foto") {
      r = pfGuardarFotografiaApp(c.codificada, c.replicas, c.busquedaLocal);
      if (r.ok) r.mensaje = "Fotografía guardada (con los alumnos repartidos en los paralelos nuevos).";
    } else {
      r = pfMoverParalelo({ paralelo: c.paralelo, fila: c.fila, columna: c.columna, destino: c.destino,
                            columnaDestino: c.columnaDestino, reubicar: !!c.reubicar, mantenerSeleccion: true });
    }
    if (r.error) return { aplicados: i, mensajes: mensajes, error: "Cambio " + (i + 1) + " (" + c.paralelo + "): " + r.error };
    mensajes.push(r.mensaje);
  }
  return { aplicados: mensajes.length, mensajes: mensajes };
}

// ======================================================================
// PF_Tests.gs
// ======================================================================

/**
 * PF_Tests.gs — ejecuta runTestsPF desde el editor y mira el registro.
 *
 * Usa un horario de juguete, no la planilla, así que corre en menos de un segundo
 * y no depende de que nadie haya editado nada. Si esto falla, el problema está en
 * la lógica. Si esto pasa y la planilla da raro, el problema está en PF_Io.
 */

function pfFixture_() {
  // Dos filas de encabezado, como la planilla real: la primera trae las salas y la
  // segunda los títulos de columna. Dos salas (S1, S2) y luego la zona de
  // disponibilidad: iniciales por bloque y la tabla que las traduce a nombres.
  var vacio = ["", "", "", "", ""];
  function fila(dia, bloque, c1, c2, disp) {
    return [dia, "", bloque].concat(c1, c2, [disp, "", "", "", ""]);
  }
  var filas = [
    ["", "", "", "S1", "capac: 30", "", "", "", "S2", "capac: 30", "", "", "",
     "", "", "", "", ""],
    ["", "", "Bloque",
     "Curso", "Actividad", "Profesores", "Sala", "Est",
     "Curso", "Actividad", "Profesores", "Sala", "Est",
     "Disponibilidad", "Disponibilidad Agregados", "", "sigla", "profesor"],
    fila("Lu 1 - 2", "1 - 2", ["ICI1111-1", "CATEDRA", "ANA", "S1", 30], vacio, "A, B"),
    fila("Lu 3 - 4", "3 - 4", ["ICI2222-1", "CATEDRA", "BETO", "S1", 30], vacio, "A, B, C"),
    fila("Lu 9 - 10", "9 - 10", ["ICI3333-1", "CATEDRA", "CARLA", "S1", 30], vacio, "C"),
    fila("Vi 13 - 14", "13 - 14", ["ICI4444-1", "CATEDRA", "ANA", "S1", 30], vacio, "A"),
    fila("Ma 1 - 2", "1 - 2", vacio, ["ICI2222-2", "CATEDRA", "BETO", "S2", 30], "B"),
    fila("Mi 1 - 2", "1 - 2", vacio, vacio, "A, B, C")
  ];
  // La tabla sigla -> nombre vive en las dos últimas columnas, fila por fila.
  var tabla = [["A", "ANA"], ["B", "BETO"], ["C", "CARLA"]];
  for (var i = 0; i < tabla.length; i++) {
    filas[i + 2][16] = tabla[i][0];
    filas[i + 2][17] = tabla[i][1];
  }
  return filas;
}

function pfMatriculaFixture_() {
  return [
    ["rut", "asignaturas"],
    [1, "ICI1111, ICI2222"],
    [2, "ICI1111, ICI3333"],
    [3, "ICI2222, ICI4444"],
    [4, "ICI1111, ICI2222, ICI3333, ICI4444"]
  ];
}

function pfAfirmar_(salida, nombre, obtenido, esperado) {
  var ok = JSON.stringify(obtenido) === JSON.stringify(esperado);
  salida.push((ok ? "OK   " : "FALLA ") + nombre + ": " + JSON.stringify(obtenido) +
    (ok ? "" : " (esperado " + JSON.stringify(esperado) + ")"));
  return ok;
}

function runTestsPF() {
  var salida = [];
  var cfg = pfConfigPorDefecto();

  // --- normalización ---
  pfAfirmar_(salida, "paralelo con un dígito", pfNormalizarParalelo_("ICI1241-1"), "ICI1241-01");
  pfAfirmar_(salida, "sigla con guion propio", pfNormalizarParalelo_("FIN100-14-6"), "FIN100-14-06");
  pfAfirmar_(salida, "curso desde paralelo", pfCursoDesdeParalelo_("FIN100-14-06"), "FIN100-14");
  pfAfirmar_(salida, "clave protegida se ignora", pfNormalizarParalelo_("CLAVE PROTEGIDA"), null);

  var setA = { "FIN100-14": true, "ICI1241": true };
  pfAfirmar_(salida, "sigla con guion, sin corregir", pfNormalizarCurso_("FIN100-14", setA, false), "FIN100");
  pfAfirmar_(salida, "sigla con guion, corrigiendo", pfNormalizarCurso_("FIN100-14", setA, true), "FIN100-14");

  // --- ventanas ---
  pfAfirmar_(salida, "bloques contiguos, sin ventana", pfVentana_([0, 1], 4), 0);
  pfAfirmar_(salida, "un bloque libre entre medio", pfVentana_([0, 2], 4), 1);
  pfAfirmar_(salida, "traslape crudo cuesta un día", pfVentanaCruda_([2, 2]), PF_BLOQUES_POR_DIA);
  pfAfirmar_(salida, "traslape penalizado", pfVentana_([2, 2], 4), 4 + Math.pow(PF_BLOQUES_POR_DIA - 4, 2));
  pfAfirmar_(salida, "mañana y tarde suman almuerzo", pfVentana_([0, 4], 4), 4);
  pfAfirmar_(salida, "días distintos no se mezclan", pfVentana_([0, 7], 4), 0);
  pfAfirmar_(salida, "castigo cuadrático sobre el umbral", pfVentana_([0, 6], 4), 4 + Math.pow(6 - 4, 2));

  // --- el viernes tarde no debe desbordar 32 bits ---
  var catalogo = pfConstruirCatalogo_(pfFixture_(), cfg);
  pfAfirmar_(salida, "bloque del viernes tarde", catalogo.bloquesPorParalelo["ICI4444-01"], [34]);
  pfAfirmar_(salida, "lunes temprano no colisiona con viernes",
    pfChoques_([0, 34]), 0);

  // --- catálogo y fotografía ---
  pfAfirmar_(salida, "asignaturas del fixture", catalogo.asignaturas.length, 4);
  pfAfirmar_(salida, "ICI2222 tiene dos paralelos", catalogo.cursoParalelos["ICI2222"].length, 2);

  var cursos = pfCursosPorAlumno_(pfMatriculaFixture_(), catalogo, cfg);
  pfAfirmar_(salida, "cursos del alumno 4", cursos[3].length, 4);

  var foto = pfConstruirFotografia_(cursos, catalogo, cfg);
  var estado = pfEstadoDesdeFotografia_(foto.fotografia, catalogo.bloquesPorParalelo, cfg.ventanaIdeal);
  pfAfirmar_(salida, "nadie queda con choques", estado.totChoques, 0);
  pfAfirmar_(salida, "los cuatro tienen carga", estado.conCarga, 4);

  // --- la semilla manda ---
  var a = pfConstruirFotografia_(cursos, catalogo, cfg).fotografia;
  var b = pfConstruirFotografia_(cursos, catalogo, cfg).fotografia;
  pfAfirmar_(salida, "misma semilla, misma fotografía", JSON.stringify(a), JSON.stringify(b));

  // --- recursos: disponibilidad de profesor y ocupación de sala ---
  var recursos = pfRecursos_(pfFixture_(), catalogo);
  pfAfirmar_(salida, "detecta la zona de disponibilidad", recursos.tieneDisponibilidad, true);
  pfAfirmar_(salida, "traduce nombre a sigla", recursos.siglaPorNombre["ANA"], "A");
  pfAfirmar_(salida, "ANA libre el miércoles 1-2", !!recursos.disponibilidad[14]["A"], true);
  pfAfirmar_(salida, "ANA ocupada el lunes 9-10", !!recursos.disponibilidad[4]["A"], false);

  pfAfirmar_(salida, "mover a un bloque libre no rompe nada",
    pfConflictos_(recursos, "ICI1111-01", 0, 14), []);
  pfAfirmar_(salida, "avisa si el profesor no está disponible",
    pfConflictos_(recursos, "ICI1111-01", 0, 4).length > 0, true);
  pfAfirmar_(salida, "estar disponible no es estar libre",
    pfConflictos_(recursos, "ICI4444-01", 34, 0), ["ANA ya hace clases ahí (ICI1111-01)"]);
  pfAfirmar_(salida, "la sala ocupada ya no es un impedimento",
    pfConflictos_(recursos, "ICI3333-01", 4, 1), []);
  pfAfirmar_(salida, "las ayudantías no atan al profesor",
    PF_ACTIVIDADES_CON_PROFESOR["AYUDANTIA"] === undefined, true);

  // --- delta incremental == recalcular todo ---
  var ctx = pfContexto_(catalogo, foto.fotografia, cfg, recursos);
  var mov = pfAplicarMovimiento_(estado, ctx, "ICI2222-01", 1, 0); // choca con ICI1111-01
  var completo = pfEstadoDesdeFotografia_(foto.fotografia, mov.bloquesPorParalelo, cfg.ventanaIdeal);
  pfAfirmar_(salida, "delta y recálculo dan los mismos choques",
    mov.estado.totChoques, completo.totChoques);
  pfAfirmar_(salida, "delta y recálculo dan el mismo histograma",
    JSON.stringify(mov.estado.histVentanaCruda), JSON.stringify(completo.histVentanaCruda));
  pfAfirmar_(salida, "el movimiento sí genera choques", mov.resumen.deltaChoques > 0, true);

  // --- choques atribuidos al paralelo ---
  var sinChoque = pfChoquesDelParalelo_(ctx, "ICI1111-01");
  pfAfirmar_(salida, "un paralelo sin traslapes no reporta choques", sinChoque.choques, 0);
  var ctxChocado = pfContexto_(catalogo, foto.fotografia, cfg, recursos);
  ctxChocado.bloquesPorParalelo = mov.bloquesPorParalelo;
  var conChoque = pfChoquesDelParalelo_(ctxChocado, "ICI2222-01");
  pfAfirmar_(salida, "tras el movimiento sí los reporta", conChoque.choques > 0, true);

  // --- severidad de las marcas ---
  pfAfirmar_(salida, "sin alumnos afectados no se marca", pfColorPorSeveridad_(0, 40), null);
  pfAfirmar_(salida, "medio curso afectado va en rojo", pfColorPorSeveridad_(20, 40), PF_COLOR_ALTO);
  pfAfirmar_(salida, "un cuarto va en naranjo", pfColorPorSeveridad_(10, 40), PF_COLOR_MEDIO);
  pfAfirmar_(salida, "un alumno de cuarenta va en amarillo", pfColorPorSeveridad_(1, 40), PF_COLOR_BAJO);
  // 1.043 alumnos afectados de 6.402 pesan menos que 47 de 48: eso es el punto.
  pfAfirmar_(salida, "muchos afectados sobre un curso enorme: amarillo",
    pfColorPorSeveridad_(1043, 6402), PF_COLOR_BAJO);
  pfAfirmar_(salida, "casi todos sobre un curso chico: rojo",
    pfColorPorSeveridad_(47, 48), PF_COLOR_ALTO);

  // --- lo imposible queda al final del ranking ---
  var sug = pfSugerencias_(estado, ctx, "ICI1111-01", 0, 35);
  pfAfirmar_(salida, "el primer destino sugerido es legal", sug[0].conflictos.length, 0);
  var ultimo = sug[sug.length - 1];
  pfAfirmar_(salida, "el último tiene conflictos", ultimo.conflictos.length > 0, true);

  // --- cursos externos (-XX) ---
  pfAfirmar_(salida, "MAT1002-XX se normaliza sin romperse", pfNormalizarParalelo_("MAT1002-XX"), "MAT1002-XX");
  pfAfirmar_(salida, "y su curso es MAT1002", pfCursoDesdeParalelo_("MAT1002-XX"), "MAT1002");
  pfAfirmar_(salida, "XX es externo", pfEsExterno_("MAT1002-XX"), true);
  pfAfirmar_(salida, "un paralelo normal no lo es", pfEsExterno_("ICI1241-01"), false);
  var fixExt = pfFixture_();
  fixExt[2][3] = "MAT1002-XX"; // en vez de ICI1111-1
  var catExt = pfConstruirCatalogo_(fixExt, cfg);
  var ctxExt = pfContexto_(catExt, [["MAT1002-XX", "ICI2222-01"]], cfg, pfRecursos_(fixExt, catExt));
  ctxExt.bloquesPorParalelo = pfBloquesConMovimiento_(catExt.bloquesPorParalelo, "ICI2222-01", 1, 0);
  var estExt = pfEstadoDesdeFotografia_(ctxExt.fotografia, ctxExt.bloquesPorParalelo, cfg.ventanaIdeal);
  pfAfirmar_(salida, "el externo sí cuenta choques", pfChoquesDelParalelo_(ctxExt, "MAT1002-XX").choques, 1);
  pfAfirmar_(salida, "pero no se le busca destino", pfMejorDestino_(estExt, ctxExt, "MAT1002-XX"), null);

  // --- profesor vacío: se detecta y se avisa, no se calla ---
  var fixSin = pfFixture_();
  fixSin[2][5] = ""; // ICI1111-1 sin profesor
  fixSin[3][5] = "()"; // ICI2222-1 con el "()" que trae la planilla en ayudantías
  var catSin = pfConstruirCatalogo_(fixSin, cfg);
  var recSin = pfRecursos_(fixSin, catSin);
  pfAfirmar_(salida, "profesor vacío se reporta", pfProfesorDelParalelo_(recSin, "ICI1111-01").sinProfesor, true);
  pfAfirmar_(salida, "'()' cuenta como vacío", pfProfesorDelParalelo_(recSin, "ICI2222-01").sinProfesor, true);
  pfAfirmar_(salida, "con profesor no se reporta", pfProfesorDelParalelo_(recursos, "ICI1111-01"),
    { profesores: ["ANA"], sinProfesor: false, porActividad: { CATEDRA: ["ANA"] } });
  pfAfirmar_(salida, "sin profesor, pfConflictos_ no puede objetar (por eso hay que avisar)",
    pfConflictos_(recSin, "ICI1111-01", 0, 4), []);
  pfAfirmar_(salida, "una ayudantía sin profesor no cuenta como sin profesor",
    pfProfesorDelParalelo_({ entradasPorParalelo: { "X-01": [{ actividad: "AYUDANTIA", profesor: "()" }] } }, "X-01").sinProfesor, false);

  // --- mejor destino recorre todos los bloques del paralelo ---
  var fixDos = pfFixture_();
  // ICI1111-1 pasa a tener dos bloques: Lu 1-2 (ya lo tiene) y Ma 1-2 en la sala S1.
  fixDos[6][3] = "ICI1111-1"; fixDos[6][4] = "CATEDRA"; fixDos[6][5] = "ANA"; fixDos[6][6] = "S1"; fixDos[6][7] = 30;
  var catDos = pfConstruirCatalogo_(fixDos, cfg);
  pfAfirmar_(salida, "ICI1111-01 quedó con dos bloques", catDos.bloquesPorParalelo["ICI1111-01"], [0, 7]);
  // Un alumno toma ICI1111-01 e ICI2222-02 (Ma 1-2): chocan en el bloque 7, no en el 0.
  var ctxDos = pfContexto_(catDos, [["ICI1111-01", "ICI2222-02"]], cfg, pfRecursos_(fixDos, catDos));
  var estDos = pfEstadoDesdeFotografia_(ctxDos.fotografia, ctxDos.bloquesPorParalelo, cfg.ventanaIdeal);
  pfAfirmar_(salida, "el alumno choca una vez", estDos.totChoques, 1);
  var mejorDos = pfMejorDestino_(estDos, ctxDos, "ICI1111-01");
  pfAfirmar_(salida, "el destino mueve el segundo bloque, no el primero", mejorDos && mejorDos.desde, "Ma 1 - 2");
  pfAfirmar_(salida, "y elimina el choque", mejorDos && mejorDos.deltaChoques, -1);
  pfAfirmar_(salida, "sin choques no hay destino", pfMejorDestino_(estado, ctx, "ICI1111-01"), null);

  // --- forma de la grilla ---
  pfAfirmar_(salida, "el fixture tiene la forma esperada", pfValidarColumnas_(pfFixture_()), []);
  var fixRoto = pfFixture_();
  fixRoto[1].splice(7, 1); // a S1 le falta la columna Est: S2 queda corrida una posición
  pfAfirmar_(salida, "con una columna menos se pierde la segunda sala", pfColumnasDeSala_(fixRoto).length, 1);
  pfAfirmar_(salida, "y pfValidarColumnas_ lo dice", pfValidarColumnas_(fixRoto).length > 0, true);
  pfAfirmar_(salida, "letras de columna", [pfLetraColumna_(0), pfLetraColumna_(3), pfLetraColumna_(26), pfLetraColumna_(122)],
    ["A", "D", "AA", "DS"]);

  // --- restauración con otra forma ---
  pfAfirmar_(salida, "recortar una matriz", pfAjustarMatriz_([[1, 2, 3], [4, 5, 6]], 1, 2, null), [[1, 2]]);
  pfAfirmar_(salida, "rellenar una matriz", pfAjustarMatriz_([[1]], 2, 2, ""), [[1, ""], ["", ""]]);

  // --- huella del caché ---
  pfAfirmar_(salida, "misma entrada, misma huella",
    pfHuellaEstado_(catalogo, "marca", cfg), pfHuellaEstado_(catalogo, "marca", cfg));
  pfAfirmar_(salida, "otra fotografía, otra huella",
    pfHuellaEstado_(catalogo, "marca", cfg) !== pfHuellaEstado_(catalogo, "otra", cfg), true);
  pfAfirmar_(salida, "otro horario, otra huella",
    pfHuellaEstado_(catalogo, "marca", cfg) !== pfHuellaEstado_(catDos, "marca", cfg), true);

  // --- seguir la selección ---
  var cols = pfColumnasDeSala_(pfFixture_());
  pfAfirmar_(salida, "Curso de S1 es su propia sala", pfSalaDeColumna_(cols, 3), 3);
  pfAfirmar_(salida, "Profesores de S1 apunta a S1", pfSalaDeColumna_(cols, 5), 3);
  pfAfirmar_(salida, "Est de S2 apunta a S2", pfSalaDeColumna_(cols, 12), 8);
  pfAfirmar_(salida, "Disponibilidad no es sala", pfSalaDeColumna_(cols, 13), -1);
  pfAfirmar_(salida, "la columna Bloque no es sala", pfSalaDeColumna_(cols, 2), -1);
  pfAfirmar_(salida, "clave de celda", pfClaveCelda_({ hoja: "H", fila: 3, columna: 4, valor: "X" }), "H|3|4|X");
  pfAfirmar_(salida, "sin celda, clave vacía", pfClaveCelda_(null), "");
  var k1 = pfClaveAnalisis_(pfFixture_(), "m", cfg, "ICI1111-01", 0);
  var fixProf = pfFixture_(); fixProf[2][5] = "OTRA";
  pfAfirmar_(salida, "clave de análisis estable", k1, pfClaveAnalisis_(pfFixture_(), "m", cfg, "ICI1111-01", 0));
  pfAfirmar_(salida, "cambiar un profesor cambia la clave", k1 !== pfClaveAnalisis_(fixProf, "m", cfg, "ICI1111-01", 0), true);
  pfAfirmar_(salida, "regenerar la fotografía cambia la clave", k1 !== pfClaveAnalisis_(pfFixture_(), "n", cfg, "ICI1111-01", 0), true);
  pfAfirmar_(salida, "la clave cabe en CacheService (250)", k1.length <= 250, true);

  // --- réplicas: todo se muestra por semestre ---
  pfAfirmar_(salida, "formato entero", pfFmt_(40 / 20), "2");
  pfAfirmar_(salida, "formato con coma", pfFmt_(48 / 20), "2,4");
  pfAfirmar_(salida, "formato negativo", pfFmt_(-47 / 20), "-2,4");
  pfAfirmar_(salida, "casi nada no es nada", pfFmt_(1 / 40), "≈0");
  pfAfirmar_(salida, "nada es cero", pfFmt_(0), "0");
  pfAfirmar_(salida, "miles en las cifras", [pfFmt_(27000 / 20), pfFmt_(23318 / 20), pfFmt_(-1234.5), pfFmt_(999.94)],
    ["1.350", "1.165,9", "-1.234,5", "999,9"]);
  var cfgAuto = pfConfigPorDefecto();
  pfAfirmar_(salida, "respuesta vacía usa la sugerencia", pfLeerReplicas_("  ", 20), 20);
  pfAfirmar_(salida, "respuesta numérica", pfLeerReplicas_("10", 20), 10);
  pfAfirmar_(salida, "texto no vale", pfLeerReplicas_("veinte", 20), null);
  pfAfirmar_(salida, "decimales no valen", pfLeerReplicas_("2.5", 20), null);
  pfAfirmar_(salida, "cero no vale", pfLeerReplicas_("0", 20), null);
  pfAfirmar_(salida, "las réplicas no se validan", typeof pfAvisoReplicas_ === "undefined", true);
  pfAfirmar_(salida, "ALUMNOS ya no se usa", typeof pfFilasAlumnos_ === "undefined" &&
    typeof pfInferirReplicas_ === "undefined" && !("hojaAlumnos" in pfConfigPorDefecto()), true);
  pfAfirmar_(salida, "miles con punto", pfMiles_(25700), "25.700");
  pfAfirmar_(salida, "cifras cortas sin punto", pfMiles_(128), "128");
  pfAfirmar_(salida, "las réplicas no piden regenerar", pfHuellaConfigFoto_(cfgAuto).length > 0 &&
    JSON.stringify(Object.keys(pfConfigPorDefecto())).indexOf("replicas") === -1, true);

  // --- con qué choca un paralelo ---
  var conf = pfConflictosDelParalelo_(ctxChocado, "ICI2222-01", 8);
  pfAfirmar_(salida, "ICI2222-01 movido choca con ICI1111-01 en Lu 1-2",
    conf.filas.map(function (f) { return [f.con, f.bloque, f.alumnos]; }), [["ICI1111-01", "Lu 1 - 2", 2]]);
  pfAfirmar_(salida, "los pares suman los choques del paralelo",
    conf.total, pfChoquesDelParalelo_(ctxChocado, "ICI2222-01").choques);
  pfAfirmar_(salida, "sin choques, tabla vacía", pfConflictosDelParalelo_(ctx, "ICI1111-01", 8), { filas: [], total: 0 });
  var tri = pfContexto_(catalogo, [["A-01", "B-01", "C-01"]], cfg, null);
  tri.bloquesPorParalelo = { "A-01": [3], "B-01": [3], "C-01": [3, 4] };
  var cTri = pfConflictosDelParalelo_(tri, "A-01", 8);
  pfAfirmar_(salida, "tres en un bloque: dos pares", cTri.total, 2);
  pfAfirmar_(salida, "y dos choques", pfChoquesDelParalelo_(tri, "A-01").choques, 2);

  // --- la fotografía sabe de dónde viene ---
  pfAfirmar_(salida, "hash estable", pfHashFilas_([["a", 1], ["b", 2]]), pfHashFilas_([["a", 1], ["b", 2]]));
  pfAfirmar_(salida, "hash sensible a una celda", pfHashFilas_([["a", 1]]) !== pfHashFilas_([["a", 2]]), true);
  pfAfirmar_(salida, "hash no confunde celdas con filas", pfHashFilas_([["ab"]]) !== pfHashFilas_([["a", "b"]]), true);
  var fixMovido = pfFixture_();
  fixMovido[3][0] = "Mi 3 - 4"; fixMovido[3][2] = "3 - 4"; // ICI2222-1 cambia de bloque
  pfAfirmar_(salida, "mover un paralelo de bloque NO pide regenerar",
    pfHuellaParalelos_(pfConstruirCatalogo_(fixMovido, cfg)), pfHuellaParalelos_(catalogo));
  var fixNuevo = pfFixture_();
  fixNuevo[7][8] = "ICI1111-2"; fixNuevo[7][9] = "CATEDRA"; // un paralelo nuevo
  pfAfirmar_(salida, "agregar un paralelo sí",
    pfHuellaParalelos_(pfConstruirCatalogo_(fixNuevo, cfg)) !== pfHuellaParalelos_(catalogo), true);
  var o = { pred: "p", paralelos: "q", config: "c" };
  pfAfirmar_(salida, "mismo origen, nada que decir", pfCompararOrigen_(o, o), "");
  pfAfirmar_(salida, "PREDICCION distinta", pfCompararOrigen_(o, { pred: "x", paralelos: "q", config: "c" }), "cambió PREDICCION");
  pfAfirmar_(salida, "dos motivos", pfCompararOrigen_(o, { pred: "x", paralelos: "y", config: "c" }),
    "cambió PREDICCION; se agregaron o quitaron paralelos");
  var cfgSemilla = pfConfigPorDefecto(); cfgSemilla.semilla = 1;
  pfAfirmar_(salida, "otra semilla, otra simulación", pfHuellaConfigFoto_(cfg) !== pfHuellaConfigFoto_(cfgSemilla), true);

  // --- reubicar a los afectados ---
  // ICI2222-01 pasa a Lu 1-2 y choca con ICI1111-01; ICI2222-02 (Ma 1-2) está libre.
  var sinR = pfAplicarMovimiento_(estado, ctx, "ICI2222-01", 1, 0, { reubicar: false });
  var conR = pfAplicarMovimiento_(estado, ctx, "ICI2222-01", 1, 0, { reubicar: true });
  pfAfirmar_(salida, "sin reubicar, el movimiento choca", sinR.resumen.deltaChoques > 0, true);
  pfAfirmar_(salida, "reubicando, los afectados se van a ICI2222-02", conR.resumen.deltaChoques, 0);
  pfAfirmar_(salida, "y se informa cuánto chocaría sin reubicar", conR.resumen.deltaChoquesSinReubicar, sinR.resumen.deltaChoques);
  pfAfirmar_(salida, "dos alumnos reubicados", conR.resumen.reubicados, 2);
  pfAfirmar_(salida, "y los dos salen del paralelo movido", conR.resumen.salenDelParalelo, 2);
  var fotoR = foto.fotografia.map(function (l) { return l.slice(); });
  conR.reubicaciones.forEach(function (c) { fotoR[c.alumno] = c.paralelos; });
  var completoR = pfEstadoDesdeFotografia_(fotoR, conR.bloquesPorParalelo, cfg.ventanaIdeal);
  pfAfirmar_(salida, "reubicación incremental == recálculo: choques", conR.estado.totChoques, completoR.totChoques);
  pfAfirmar_(salida, "reubicación incremental == recálculo: ventanas", conR.estado.totVentana, completoR.totVentana);
  pfAfirmar_(salida, "reubicación incremental == recálculo: histograma",
    JSON.stringify(conR.estado.histChoques), JSON.stringify(completoR.histChoques));
  pfAfirmar_(salida, "reubicar no toca el contexto", JSON.stringify(ctx.ocupacion),
    JSON.stringify(pfOcupacionDesdeFotografia_(foto.fotografia)));
  // ICI3333-01 sobre ICI1111-01: los dos tienen un solo paralelo, no hay a dónde ir.
  var sinAlternativa = pfAplicarMovimiento_(estado, ctx, "ICI3333-01", 4, 0, { reubicar: true });
  pfAfirmar_(salida, "ese movimiento sí choca", sinAlternativa.resumen.deltaChoquesSinReubicar > 0, true);
  pfAfirmar_(salida, "sin otro paralelo, nadie se reubica", sinAlternativa.resumen.reubicados, 0);
  pfAfirmar_(salida, "y el efecto es el mismo que sin reubicar",
    sinAlternativa.resumen.deltaChoques, sinAlternativa.resumen.deltaChoquesSinReubicar);
  var mejorR = pfSugerencias_(estado, ctx, "ICI2222-01", 1, 35, { reubicar: true });
  pfAfirmar_(salida, "reubicando, ningún destino empeora los choques",
    mejorR.every(function (s) { return s.deltaChoques <= Math.max(0, s.deltaChoquesSinReubicar); }), true);

  // --- salas para mover ---
  var fx = pfFixture_();
  pfAfirmar_(salida, "salas del fixture", pfSalas_(fx, pfColumnasDeSala_(fx)),
    [{ columna: 3, nombre: "S1", capacidad: 30, marcas: [], genesis: false }, { columna: 8, nombre: "S2", capacidad: 30, marcas: [], genesis: false }]);
  var real = [["ng", "", "", "IBC 2-1", "capac: 80", "", "", "", "IBC 1-3", "PISCIS", "capc: 52", "", ""],
              ["", "", "Bloque", "Curso", "Actividad", "Profesores", "Sala", "Est", "Curso", "Actividad", "Profesores", "Tipo Sala", "Est"]];
  pfAfirmar_(salida, "salas como en la planilla (capc incluido)", pfSalas_(real, pfColumnasDeSala_(real)),
    [{ columna: 3, nombre: "IBC 2-1", capacidad: 80, marcas: [], genesis: false }, { columna: 8, nombre: "IBC 1-3", capacidad: 52, marcas: ["PISCIS"], genesis: false }]);
  pfAfirmar_(salida, "fila del bloque Mi 1-2", pfFilaDeBloque_(fx, 14), 7);
  pfAfirmar_(salida, "bloque que no está", pfFilaDeBloque_(fx, 20), -1);
  pfAfirmar_(salida, "en Mi 1-2 están libres las dos, primero la misma",
    pfSalasLibres_(fx, 7, 3, 25).map(function (s) { return [s.nombre, s.misma, s.cabe]; }),
    [["S1", true, true], ["S2", false, true]]);
  pfAfirmar_(salida, "en Lu 1-2 solo S2", pfSalasLibres_(fx, 2, 3, 25).map(function (s) { return s.nombre; }), ["S2"]);
  pfAfirmar_(salida, "40 alumnos no caben en 30", pfSalasLibres_(fx, 7, 8, 40)[1].cabe, false);
  pfAfirmar_(salida, "sin fórmulas se mueven cuatro celdas", pfOffsetsAMover_(["", "", "", "", ""], ["", "", "", "", ""]), [0, 1, 2, 4]);
  pfAfirmar_(salida, "Est. con fórmula se queda", pfOffsetsAMover_(["", "", "", "", "=X"], ["", "", "", "", ""]), [0, 1, 2]);
  pfAfirmar_(salida, "si Est. se calcula en el destino, el del origen se vacía",
    pfOffsetsALimpiar_(["", "", "", "", ""], ["", "", "", "", "=X"]), [4]);
  pfAfirmar_(salida, "fórmula en destino también", pfOffsetsAMover_(["", "", "", "", ""], ["", "=Y", "", "", ""]), [0, 2, 4]);
  pfAfirmar_(salida, "origen válido", pfValidarOrigen_(fx, { paralelo: "ICI1111-01", fila: 3, columna: 4 }),
    { fila: 2, columna: 3, desde: 0 });
  pfAfirmar_(salida, "origen que ya no está", !!pfValidarOrigen_(fx, { paralelo: "ICI9999-01", fila: 3, columna: 4 }).error, true);

  // --- saltar a un curso ---
  var fu = pfFixture_();
  pfAfirmar_(salida, "ubicar un paralelo por su bloque", pfUbicarParalelo_(fu, cfg, { paralelo: "ICI2222-02", bloque: 7 }),
    { fila: 7, columna: 9 });
  pfAfirmar_(salida, "sin bloque, cualquiera de sus celdas", pfUbicarParalelo_(fu, cfg, { paralelo: "ICI2222-01" }),
    { fila: 4, columna: 4 });
  pfAfirmar_(salida, "la celda indicada manda si aún lo tiene",
    pfUbicarParalelo_(fu, cfg, { paralelo: "ICI1111-01", fila: 3, columna: 4, bloque: 99 }), { fila: 3, columna: 4 });
  pfAfirmar_(salida, "si la celda cambió, se busca de nuevo",
    pfUbicarParalelo_(fu, cfg, { paralelo: "ICI2222-02", fila: 3, columna: 4 }), { fila: 7, columna: 9 });
  pfAfirmar_(salida, "un paralelo que ya no está", pfUbicarParalelo_(fu, cfg, { paralelo: "ICI9999-01" }), null);

  // --- alumnos con choque antes que choques ---
  var movA = pfAplicarMovimiento_(estado, ctx, "ICI2222-01", 1, 0, { reubicar: false });
  var recA = pfEstadoDesdeFotografia_(foto.fotografia, movA.bloquesPorParalelo, cfg.ventanaIdeal);
  var conChoqueAntes = estado.conCarga - (estado.histChoques[0] || 0);
  var conChoqueDespues = recA.conCarga - (recA.histChoques[0] || 0);
  pfAfirmar_(salida, "delta de alumnos con choque == recálculo", movA.resumen.deltaAlumnosConChoque,
    conChoqueDespues - conChoqueAntes);
  pfAfirmar_(salida, "dos alumnos quedan con choque", movA.resumen.deltaAlumnosConChoque, 2);
  var movB = pfAplicarMovimiento_(estado, ctx, "ICI2222-01", 1, 0, { reubicar: true });
  pfAfirmar_(salida, "reubicando, ninguno", movB.resumen.deltaAlumnosConChoque, 0);
  pfAfirmar_(salida, "y se informa lo que sería sin reubicar", movB.resumen.deltaAlumnosConChoqueSinReubicar, 2);
  // 3 alumnos con 1 choque cada uno pesan más que 1 alumno con 4 choques
  var pocos = { conflictos: [], deltaAlumnosConChoque: 1, deltaChoques: 4, deltaVentanaCruda: 0 };
  var muchos = { conflictos: [], deltaAlumnosConChoque: 3, deltaChoques: 3, deltaVentanaCruda: 0 };
  pfAfirmar_(salida, "manda la cantidad de alumnos, no de choques", [muchos, pocos].sort(pfCompararSugerencias_)[0], pocos);
  var legal = { conflictos: [], deltaAlumnosConChoque: 2, deltaChoques: 2, deltaVentanaCruda: 0 };
  var ilegal = { conflictos: ["x"], deltaAlumnosConChoque: -9, deltaChoques: -9, deltaVentanaCruda: 0 };
  pfAfirmar_(salida, "lo imposible sigue al final", [ilegal, legal].sort(pfCompararSugerencias_)[0], legal);
  pfAfirmar_(salida, "mejora: menos alumnos con choque", pfSugerenciaMejora_({ deltaAlumnosConChoque: -1, deltaChoques: 3 }), true);
  pfAfirmar_(salida, "mejora: mismos alumnos, menos choques", pfSugerenciaMejora_({ deltaAlumnosConChoque: 0, deltaChoques: -1 }), true);
  pfAfirmar_(salida, "no mejora: más alumnos aunque bajen los choques", pfSugerenciaMejora_({ deltaAlumnosConChoque: 1, deltaChoques: -5 }), false);

  // --- las cifras rápidas son exactamente las de siempre ---
  var rndV = pfRandom_(99), difVentana = 0;
  for (var caso = 0; caso < 3000; caso++) {
    var bl = [], nb = 1 + Math.floor(rndV() * 9);
    for (var z = 0; z < nb; z++) bl.push(Math.floor(rndV() * PF_TOTAL_BLOQUES));
    var cont = pfCeros_(PF_TOTAL_BLOQUES); bl.forEach(function (x) { cont[x]++; });
    var tot = 0; for (var dz = 0; dz < PF_TOTAL_DIAS; dz++) tot += pfVentanaDia_(cont, dz * PF_BLOQUES_POR_DIA);
    if (tot !== pfVentanaCruda_(bl)) difVentana++;
  }
  pfAfirmar_(salida, "ventana por día == ventana de siempre (3.000 casos)", difVentana, 0);
  var difConteos = 0;
  for (var cz = 0; cz < 2000; cz++) {
    var cn = pfCeros_(PF_TOTAL_BLOQUES), nz = Math.floor(rndV() * 10);
    for (var yz = 0; yz < nz; yz++) cn[Math.floor(rndV() * PF_TOTAL_BLOQUES)]++;
    if (pfVentanaDeConteos_(cn, 4) !== pfVentana_(pfBloquesDesdeConteos_(cn), 4)) difConteos++;
  }
  pfAfirmar_(salida, "ventana desde conteos == la de siempre (2.000 casos)", difConteos, 0);
  var difMov = 0, prepF = pfPrepararMovimiento_(ctx, "ICI2222-01", 1);
  for (var hz = 0; hz < PF_TOTAL_BLOQUES; hz++) {
    var nuevosB = pfBloquesConMovimiento_(ctx.bloquesPorParalelo, "ICI2222-01", 1, hz);
    (ctx.indice["ICI2222-01"] || []).forEach(function (al, k) {
      var lento = pfMetricasAlumno_(ctx.fotografia[al], nuevosB, cfg.ventanaIdeal);
      var rapido = pfMetricasTrasMover_(prepF.alumnos[k], prepF, hz);
      if (JSON.stringify(lento) !== JSON.stringify({ ventana: rapido.ventana, ventanaCruda: rapido.ventanaCruda, choques: rapido.choques })) difMov++;
    });
  }
  pfAfirmar_(salida, "cifras tras mover == recalcular al alumno, en los 35 destinos", difMov, 0);
  pfAfirmar_(salida, "la preparación queda intacta tras usarla", JSON.stringify(pfPrepararMovimiento_(ctx, "ICI2222-01", 1)),
    JSON.stringify(prepF));

  // --- fotografía comprimida ---
  var fz = [["ICI1111-01", "ICI2222-02"], [], ["FIN100-14-06"], ["MAT1002-XX", "ICI1111-01", "ICI2222-02"]];
  pfAfirmar_(salida, "comprimir y descomprimir la fotografía", pfDecodificarFotografia_(pfCodificarFotografia_(fz)), fz);
  var grande = []; for (var gz = 0; gz < 1500; gz++) grande.push(["P" + gz + "-01", "P" + ((gz * 7) % 1500) + "-02"]);
  pfAfirmar_(salida, "con más de 1.296 paralelos usa 3 caracteres",
    JSON.stringify(pfDecodificarFotografia_(pfCodificarFotografia_(grande))) === JSON.stringify(grande), true);
  pfAfirmar_(salida, "un texto dañado no se acepta", pfDecodificarFotografia_("PF1;2;3;A,B\n00,01"), null);
  pfAfirmar_(salida, "claves de la fotografía según su sello", pfClavesFoto_("a")[0] !== pfClavesFoto_("b")[0], true);

  // --- orden: choques y luego ventanas ---
  var ord = [
    { conflictos: [], deltaAlumnosConChoque: 0, deltaVentanaCruda: 5, deltaChoques: 0, hacia: "b" },
    { conflictos: [], deltaAlumnosConChoque: 0, deltaVentanaCruda: -3, deltaChoques: 9, hacia: "a" },
    { conflictos: [], deltaAlumnosConChoque: 2, deltaVentanaCruda: -50, deltaChoques: 2, hacia: "c" },
    { conflictos: ["x"], deltaAlumnosConChoque: -5, deltaVentanaCruda: 0, deltaChoques: -5, hacia: "d" }
  ].sort(pfCompararSugerencias_).map(function (s) { return s.hacia; });
  pfAfirmar_(salida, "orden: menos choques, luego menos ventanas, lo imposible al final", ord, ["a", "b", "c", "d"]);

  // --- choques por bloque ---
  var pbDos = pfChoquesPorBloque_(ctxDos, "ICI1111-01");
  pfAfirmar_(salida, "ICI1111-01 choca en Ma 1-2 y no en Lu 1-2", [pbDos[0], pbDos[7]],
    [{ choques: 0, alumnos: 0 }, { choques: 1, alumnos: 1 }]);
  pfAfirmar_(salida, "por bloque suma lo del paralelo", pbDos[0].choques + pbDos[7].choques,
    pfChoquesDelParalelo_(ctxDos, "ICI1111-01").choques);
  pfAfirmar_(salida, "tabla del bloque sin choques: vacía", pfConflictosDelBloque_(ctxDos, "ICI1111-01", 0, 8).filas, []);
  pfAfirmar_(salida, "tabla del bloque con choques", pfConflictosDelBloque_(ctxDos, "ICI1111-01", 7, 8).filas.map(function (f) {
    return [f.con, f.alumnos, f.tambienEn.length]; }), [["ICI2222-02", 1, 0]]);
  // mismo ramo en dos bloques: A-01 (bloques 3 y 10) con B-01 (bloques 3 y 10)
  var dosB = pfContexto_(catalogo, [["A-01", "B-01"]], cfg, null);
  dosB.bloquesPorParalelo = { "A-01": [3, 10], "B-01": [3, 10] };
  var tab3 = pfConflictosDelBloque_(dosB, "A-01", 3, 8).filas[0];
  pfAfirmar_(salida, "avisa que el mismo ramo choca también en otro bloque",
    [tab3.con, tab3.tambienEn.map(function (t) { return t.bloque; })], ["B-01", [pfEtiquetaBloque_(10)]]);

  // --- estimación en CursosYProfes ---
  pfAfirmar_(salida, "columna R es la 18", [pfNumeroColumna_("R"), pfNumeroColumna_("aa"), pfNumeroColumna_("1")], [18, 27, 0]);
  var estz = pfEstimacionesPorFila_(["ICD1341-1", "MAT1002-XX", "", "ICI9999-2"],
    { "ICD1341-01": 580, "MAT1002-XX": 1040, "ICI5444-01": 20 }, 20);
  pfAfirmar_(salida, "estimación por fila, cruzando ICD1341-1 con ICD1341-01", estz.valores, [[29], [52], [""], [""]]);
  pfAfirmar_(salida, "y cuenta los paralelos que no están en la hoja", [estz.conDato, estz.fuera], [2, ["ICI5444-01"]]);
  pfAfirmar_(salida, "ocupación completa: los paralelos sin alumnos quedan en 0",
    pfOcupacionCompleta_(catalogo, [["ICI1111-01"], ["ICI1111-01", "ICI2222-01"]]),
    { "ICI1111-01": 2, "ICI2222-01": 1, "ICI3333-01": 0, "ICI4444-01": 0, "ICI2222-02": 0 });
  pfAfirmar_(salida, "resumen de la estimación para el mensaje de mover",
    [pfResumenEstimacion_(cfg, "Estimación escrita en X"), pfResumenEstimacion_(cfg, ""), pfResumenEstimacion_(cfg, "No escribí: z")],
    [" Estimación actualizada en CursosYProfes!K.", "", " No escribí: z"]);
  pfAfirmar_(salida, "tramos de filas", pfTramos_(7, function (i) { return i !== 2 && i !== 3; }),
    [{ desde: 0, largo: 2, clave: "" }, { desde: 4, largo: 3, clave: "" }]);
  pfAfirmar_(salida, "tramos separados por fórmula distinta", pfTramos_(4, function () { return true; },
    function (i) { return i < 2 ? "=A" : "=B"; }).map(function (t) { return [t.desde, t.largo, t.clave]; }),
    [[0, 2, "=A"], [2, 2, "=B"]]);

  // --- solo las asignaturas del semestre ---
  var cfgSem = pfConfigPorDefecto(); cfgSem.asignaturasSemestre = ["ICI1111", "ICI2222", "ICI3333", "ICI9999"];
  var fxSem = pfFixture_();
  fxSem[7][8] = "RESERVADA POR ADMINISTRACION PUBLI"; // una reserva de sala, como en la planilla
  var catSem = pfConstruirCatalogo_(fxSem, cfgSem);
  pfAfirmar_(salida, "fuera de la lista no entra al catálogo", catSem.asignaturas.sort(), ["ICI1111", "ICI2222", "ICI3333"]);
  pfAfirmar_(salida, "y queda anotado dónde está", catSem.excluidas.map(function (e) { return [e.texto, e.fila, e.columna]; }),
    [["ICI4444-1", 5, 3], ["RESERVADA POR ADMINISTRACION PUBLI", 7, 8]]);
  pfAfirmar_(salida, "sin lista se usa todo el horario", pfConstruirCatalogo_(pfFixture_(), cfg).excluidas, []);
  var predSem = [["id", "a"], [1, "ICI1111, ICI9999"], [2, "ICI9999, ICI4444"], [3, "ICI2222"]];
  pfAfirmar_(salida, "demanda de asignaturas sin paralelo", pfDemandaSinParalelo_(predSem, catSem, cfgSem),
    [{ curso: "ICI9999", pedidos: 2, paralelosFuera: [] }]);
  var cursosSem = pfCursosPorAlumno_(predSem, catSem, cfgSem);
  pfAfirmar_(salida, "lo pedido fuera de la lista no se simula", cursosSem, [["ICI1111"], [], ["ICI2222"]]);
  var txtSem = pfTextoFiltroAsignaturas_(Object.assign(cfgSem, { hojaAsignaturasUsada: "Asignaturas2027-1" }), catSem,
    pfDemandaSinParalelo_(predSem, catSem, cfgSem), 1);
  pfAfirmar_(salida, "el aviso nombra lo que quedó fuera y lo que no tiene paralelo",
    txtSem.indexOf("ICI4444") !== -1 && txtSem.indexOf("RESERVADA POR ADMINISTRACION PUBLI") !== -1 &&
    txtSem.indexOf("ICI9999 (2 alumnos)") !== -1, true);

  // --- paralelos que no están en la hoja de cursos ---
  var cfgPar = pfConfigPorDefecto();
  cfgPar.asignaturasSemestre = ["ICI1111", "ICI2222", "ICI3333", "ICI4444"];
  cfgPar.paralelosCursos = ["ICI1111-01", "ICI2222-01", "ICI3333-01", "ICI4444-01"]; // falta ICI2222-02
  var catPar = pfConstruirCatalogo_(pfFixture_(), cfgPar);
  pfAfirmar_(salida, "un paralelo que no está en CursosYProfes queda fuera", catPar.cursoParalelos["ICI2222"], ["ICI2222-01"]);
  pfAfirmar_(salida, "con motivo 'paralelo'", catPar.excluidas.map(function (e) { return [e.paralelo, e.motivo]; }),
    [["ICI2222-02", "paralelo"]]);
  cfgPar.exigirParaleloEnCursos = false;
  pfAfirmar_(salida, "la exigencia se puede desactivar", pfConstruirCatalogo_(pfFixture_(), cfgPar).excluidas, []);
  cfgPar.exigirParaleloEnCursos = true;
  cfgPar.paralelosCursos = ["ICI1111-01", "ICI3333-01", "ICI4444-01"]; // ICI2222 sin ningún paralelo válido
  var catPar2 = pfConstruirCatalogo_(pfFixture_(), cfgPar);
  var sinPar2 = pfDemandaSinParalelo_([["id", "a"], [1, "ICI2222, ICI1111"]], catPar2, cfgPar);
  pfAfirmar_(salida, "una asignatura sin paralelos válidos se informa aparte",
    sinPar2.map(function (s) { return [s.curso, s.pedidos, s.paralelosFuera]; }), [["ICI2222", 1, ["ICI2222-01", "ICI2222-02"]]]);
  cfgPar.hojaAsignaturasUsada = "Asignaturas2027-1";
  var txtPar = pfTextoFiltroAsignaturas_(cfgPar, catPar2, sinPar2, 1);
  pfAfirmar_(salida, "el aviso lo dice con sus números de paralelo y advierte que sus choques no cuentan",
    txtPar.indexOf("ICI2222 [1,2]") !== -1 && txtPar.indexOf("Sus choques no se están contando") !== -1, true);
  pfAfirmar_(salida, "nota del paralelo dudoso", pfNotaExcluida_(pfConfigPorDefecto(), { motivo: "paralelo", texto: "ICI1458-5" }),
    "ICI1458-5 no está en CursosYProfes (columna D): quizás no se dicte. No se considera en la simulación de choques.");

  // --- con o sin mejora local ---
  pfAfirmar_(salida, "desbalance: solo asignaturas con 2+ paralelos",
    pfDesbalancePromedio_(catalogo, { "ICI2222-01": 10, "ICI2222-02": 0, "ICI1111-01": 99 }), 5);
  var cfgSin = pfConfigPorDefecto(); cfgSin.usarBusquedaLocal = false;
  pfAfirmar_(salida, "cambiar el modo pide regenerar", pfHuellaConfigFoto_(cfgSin) !== pfHuellaConfigFoto_(cfg), true);
  var fotoSin = pfConstruirFotografia_(cursos, catalogo, cfgSin);
  var estSin = pfEstadoDesdeFotografia_(fotoSin.fotografia, catalogo.bloquesPorParalelo, cfg.ventanaIdeal);
  pfAfirmar_(salida, "sin mejora local no aparecen choques nuevos", estSin.totChoques <= estado.totChoques || estSin.totChoques === 0, true);
  pfAfirmar_(salida, "la mejora local nunca empeora las ventanas", estado.totVentana <= estSin.totVentana, true);
  pfAfirmar_(salida, "texto del modo", pfTextoModo_({ busquedaLocal: false, ventanasPorAlumno: 9.03, desbalance: 26, replicas: 20 }),
    "Mejora local de ventanas: no\nVentanas por alumno: 9\nDesbalance entre paralelos de una asignatura: 1,3 alumnos (desviación promedio)");

  // --- resumen de la fotografía ---
  var ocR = { "ICI1111-01": 40, "ICI2222-01": 30, "ICI2222-02": 10, "ICI3333-01": 20, "ICI4444-01": 20 };
  var estR = { conCarga: 40, totChoques: 6, totVentanaCruda: 100, histChoques: { 0: 36, 1: 2, 2: 2 } };
  var resR = pfArmarResumen_(catalogo, ocR, estR, 2, false, 8);
  pfAfirmar_(salida, "resumen: cifras por semestre",
    [resR.alumnos, resR.alumnosConChoque, resR.porcentajeConChoque, resR.choques, resR.ventanasPorAlumno, resR.desbalance],
    [20, 2, 10, 3, 2.5, 5]);
  pfAfirmar_(salida, "resumen: desbalanceadas con alumnos por paralelo",
    resR.peores.map(function (p) { return [p.curso, pfDistribucionTexto_(p), p.desviacion]; }), [["ICI2222", "15 · 5", 5]]);
  pfAfirmar_(salida, "resumen en texto", pfTextoResumen_(resR).indexOf("ICI2222: 15 · 5 (desv. 5)") !== -1 &&
    pfTextoResumen_(resR).indexOf("Mejora local de ventanas: no") === 0, true);
  var htmlR = pfHtmlResumen_(resR, "Resumen <prueba>", ["nota & más"]);
  pfAfirmar_(salida, "resumen en HTML, con el texto escapado",
    htmlR.indexOf("Resumen &lt;prueba&gt;") !== -1 && htmlR.indexOf("nota &amp; más") !== -1 && htmlR.indexOf("ICI2222") !== -1, true);

  // --- choques más conflictivos ---
  var bpC = { "A-01": [3], "B-01": [3], "C-01": [3, 9], "D-01": [9], "E-01": [20] };
  var fotoC = [["A-01", "B-01"], ["A-01", "B-01", "C-01"], ["C-01", "D-01"], ["C-01", "D-01"], ["C-01", "D-01"], ["E-01"]];
  pfAfirmar_(salida, "choques más conflictivos: pares, sus bloques y alumnos",
    pfChoquesPrincipales_(fotoC, bpC, 10).map(function (p) { return [p.a, p.b, pfBloquesTexto_(p), p.alumnos]; }),
    [["C-01", "D-01", pfEtiquetaBloque_(9), 3], ["A-01", "B-01", pfEtiquetaBloque_(3), 2],
     ["A-01", "C-01", pfEtiquetaBloque_(3), 1], ["B-01", "C-01", pfEtiquetaBloque_(3), 1]]);
  var bpG = { "P-01": [3, 10], "Q-XX": [3, 10], "R-XX": [3] };
  var grupo = pfChoquesPrincipales_([["P-01", "Q-XX"], ["P-01", "Q-XX"], ["Q-XX", "R-XX"]], bpG, 10);
  pfAfirmar_(salida, "un par que choca en dos bloques va en una fila; el par de dos de servicio se omite",
    grupo.map(function (p) { return [p.a, p.b, p.bloques.length, p.alumnos]; }),
    [["P-01", "Q-XX", 2, 2]]);
  var resC = pfArmarResumen_(catalogo, ocR, estR, 2, false, 8, [["ICI1111-01", "ICI2222-01"], ["ICI1111-01", "ICI2222-01"]]);
  pfAfirmar_(salida, "sin traslapes, la tabla queda vacía", resC.choquesTop, []);
  var catChoque = { bloquesPorParalelo: { "X-01": [0], "Y-01": [0] }, asignaturas: [], cursoParalelos: {} };
  var resD = pfArmarResumen_(catChoque, {}, estR, 2, false, 8, [["X-01", "Y-01"], ["X-01", "Y-01"], ["X-01", "Y-01"]]);
  pfAfirmar_(salida, "y por semestre", resD.choquesTop.map(function (p) { return [p.a, p.b, p.alumnos]; }), [["X-01", "Y-01", 1.5]]);
  pfAfirmar_(salida, "en el texto del resumen", pfTextoResumen_(resD).indexOf("X-01 con Y-01 (Lu 1 - 2): 1,5 alumnos") !== -1, true);

  // --- vistas (GeneraHorarios, Sinópticos) ---
  pfAfirmar_(salida, "bloque de una celda de vista: Lu 1-2", pfBloqueDeVista_(["FIN100-14", "1-2", "ICD1342-1(C)"]), 0);
  pfAfirmar_(salida, "miércoles 7-8", pfBloqueDeVista_(["X", "7-8", "", "", "z"]), 2 * 7 + 3);
  pfAfirmar_(salida, "con espacios en la etiqueta", pfBloqueDeVista_(["13 - 14", "", "", "", "", "a"]), 4 * 7 + 6);
  pfAfirmar_(salida, "la etiqueta misma no es un bloque", pfBloqueDeVista_(["A", "1-2"]), -1);
  pfAfirmar_(salida, "fuera de lunes a viernes", pfBloqueDeVista_(["1-2", "", "", "", "", "", "x"]), -1);
  pfAfirmar_(salida, "una celda sin etiqueta a la izquierda", pfBloqueDeVista_(["Bloque", "LUNES"]), -1);
  pfAfirmar_(salida, "cursos de una celda (GeneraHorarios)", pfParsearVista_("ICD1342-1(C)\nIBC 2-1\nMAT1002-XX(A)\nPISCIS"),
    [{ texto: "ICD1342-1", tipo: "C" }, { texto: "MAT1002-XX", tipo: "A" }]);
  pfAfirmar_(salida, "cursos de una celda (Sinópticos, con profesor)", pfParsearVista_("ICI1242-1(C)\nIBC 2-A\nANA PEREZ"),
    [{ texto: "ICI1242-1", tipo: "C" }]);
  pfAfirmar_(salida, "una celda vacía no trae cursos", pfParsearVista_(""), []);
  pfAfirmar_(salida, "en una vista la clave no depende del valor",
    pfClaveCelda_({ hoja: "GeneraHorarios", fila: 2, columna: 3, valor: "a" }) === pfClaveCelda_({ hoja: "GeneraHorarios", fila: 2, columna: 3, valor: "b" }), true);
  pfAfirmar_(salida, "en HorariosYSalas sí",
    pfClaveCelda_({ hoja: "HorariosYSalas", fila: 2, columna: 3, valor: "a" }) !== pfClaveCelda_({ hoja: "HorariosYSalas", fila: 2, columna: 3, valor: "b" }), true);

  // --- disponibilidad con un profesor supuesto ---
  var fxP = pfFixture_(); fxP[2][5] = "";           // ICI1111-1 sin profesor
  var catP = pfConstruirCatalogo_(fxP, cfg), recP = pfRecursos_(fxP, catP);
  pfAfirmar_(salida, "sin profesor, nada que objetar", pfConflictos_(recP, "ICI1111-01", 0, 4), []);
  pfAfirmar_(salida, "con ANA supuesta: no puede el lunes 9-10", pfConflictos_(recP, "ICI1111-01", 0, 4, "ANA"),
    ["ANA no está disponible en ese bloque"]);
  pfAfirmar_(salida, "con CARLA supuesta: puede y está libre el miércoles 1-2", pfConflictos_(recP, "ICI1111-01", 0, 14, "CARLA"), []);
  pfAfirmar_(salida, "pero el lunes 9-10 ya dicta ICI3333-01", pfConflictos_(recP, "ICI1111-01", 0, 4, "CARLA"),
    ["CARLA ya hace clases ahí (ICI3333-01)"]);
  pfAfirmar_(salida, "también avisa si el supuesto ya hace clases ahí", pfConflictos_(recP, "ICI1111-01", 0, 34, "ANA"),
    ["ANA ya hace clases ahí (ICI4444-01)"]);
  pfAfirmar_(salida, "el profesor de la hoja manda sobre el supuesto", pfConflictos_(recursos, "ICI1111-01", 0, 4, "CARLA").length > 0, true);
  pfAfirmar_(salida, "¿puede en su bloque actual? (sin sigla = puede)", [pfPuedeEnBloque_(recP, "ANA", 0), pfPuedeEnBloque_(recP, "CARLA", 0), pfPuedeEnBloque_(recP, "NADIE", 0)],
    [true, false, true]);
  pfAfirmar_(salida, "la sigla también sirve como nombre", pfSiglaDeProfesor_(recP, "B"), "B");
  pfAfirmar_(salida, "lista de profesores", pfListaProfesores_(recP).map(function (p) { return p.sigla; }), ["A", "B", "C"]);
  pfAfirmar_(salida, "fila de un paralelo en CursosYProfes", [pfFilaDeCurso_([["ICI1111-1"], ["ICI2222-2"]], "ICI2222-02"),
    pfFilaDeCurso_([["ICI1111-1"]], "ICI9999-01")], [3, 0]);
  var ctxP = pfContexto_(catP, foto.fotografia, cfg, recP); ctxP.estado = estado; ctxP.replicas = 1;
  var aP = pfArmarAnalisis_(ctxP, "ICI1111-01", 0, { profesorSupuesto: "CARLA" });
  pfAfirmar_(salida, "el análisis avisa que el supuesto no puede en el bloque actual",
    aP.advertencias.some(function (t) { return t.indexOf("CARLA no está disponible en Lu 1 - 2") === 0; }) && aP.profesorSupuesto === "CARLA", true);
  pfAfirmar_(salida, "y deja al final los destinos donde no puede",
    aP.sugerencias.filter(function (s) { return s.conflictos.length; }).length > 0 &&
    aP.sugerencias.slice(0, aP.sugerencias.findIndex(function (s) { return s.conflictos.length; })).every(function (s) { return !s.conflictos.length; }), true);

  // --- profesor sin sigla: disponible en todos los bloques ---
  pfAfirmar_(salida, "nombres comparables", [pfNombreComparable_("  María   Gónzaléz "), pfNombreComparable_("juana nuñez")],
    ["MARIA GONZALEZ", "JUANA NUÑEZ"]);
  pfAfirmar_(salida, "un profesor sin sigla puede en cualquier bloque",
    [pfPuedeEnBloque_(recP, "PEDRO SIN SIGLA", 0), pfPuedeEnBloque_(recP, "PEDRO SIN SIGLA", 4)], [true, true]);
  pfAfirmar_(salida, "y sus destinos no se marcan por disponibilidad", pfConflictos_(recP, "ICI1111-01", 0, 4, "PEDRO SIN SIGLA"), []);
  pfAfirmar_(salida, "el nombre se reconoce aunque venga con tilde", pfSiglaDeProfesor_(recP, "Aná"), "A");
  var aSin = pfArmarAnalisis_(ctxP, "ICI1111-01", 0, { profesorSupuesto: "PEDRO SIN SIGLA" });
  pfAfirmar_(salida, "el análisis lo dice como nota, no como advertencia",
    [aSin.notaProfesor.indexOf("se considera disponible en todos los bloques") !== -1,
     aSin.advertencias.some(function (t) { return t.indexOf("PEDRO") !== -1; })], [true, false]);
  pfAfirmar_(salida, "sin columnas de disponibilidad, no se sabe", pfPuedeEnBloque_({ tieneDisponibilidad: false }, "ANA", 0), null);

  // --- vista previa: cómo queda el horario completo ---
  var ctxV = pfContexto_(catalogo, foto.fotografia, cfg, recursos);
  ctxV.estado = estado; ctxV.replicas = 1; ctxV.busquedaLocal = true;
  var trasSin = pfResumenTrasMovimiento_(ctxV, "ICI2222-01", 1, 0, false);
  var trasCon = pfResumenTrasMovimiento_(ctxV, "ICI2222-01", 1, 0, true);
  var antesV = pfResumenDeContexto_(ctxV);
  pfAfirmar_(salida, "vista previa sin reubicar: aparecen alumnos con choque",
    [antesV.alumnosConChoque, trasSin.resumen.alumnosConChoque], [0, 2]);
  pfAfirmar_(salida, "reubicando, se van a ICI2222-02 y no queda ninguno", [trasCon.resumen.alumnosConChoque, trasCon.reubicados], [0, 2]);
  pfAfirmar_(salida, "y el desbalance de ICI2222 cambia con ellos", trasCon.resumen.desbalance !== antesV.desbalance, true);
  pfAfirmar_(salida, "el choque nuevo aparece entre los más conflictivos",
    trasSin.resumen.choquesTop.map(function (p) { return p.a + "|" + p.b; }).indexOf("ICI1111-01|ICI2222-01") !== -1, true);
  pfAfirmar_(salida, "la vista previa no toca el contexto",
    [JSON.stringify(ctxV.bloquesPorParalelo["ICI2222-01"]), ctxV.estado.totChoques], ["[1]", estado.totChoques]);
  var cifras = pfArmarResumen_(catalogo, pfOcupacionCompleta_(catalogo, foto.fotografia), estado, 1, true, 8, foto.fotografia);
  pfAfirmar_(salida, "el resumen en caché es el mismo que el calculado", JSON.stringify(antesV), JSON.stringify(cifras));

  // --- claves protegidas ---
  pfAfirmar_(salida, "jueves 7-8 es el bloque 24", pfIdsBloques_(["Ju 7 - 8", "Ju 7-8", "Xx 1 - 2", "Lu 99"]), { 24: true });
  var sugProt = pfSugerencias_(estado, ctx, "ICI1111-01", 0, 35, {});
  var enProt = sugProt.filter(function (s) { return s.idHasta === 24; })[0];
  pfAfirmar_(salida, "una sugerencia a la clave protegida va marcada",
    enProt && enProt.conflictos.indexOf("Ju 7 - 8 es clave protegida de la Escuela") !== -1, true);
  pfAfirmar_(salida, "y queda en el grupo del final",
    sugProt.indexOf(enProt) >= sugProt.findIndex(function (s) { return s.conflictos.length; }), true);
  var cfgSinProt = pfConfigPorDefecto(); cfgSinProt.bloquesProtegidos = [];
  var ctxSinProt = pfContexto_(catalogo, foto.fotografia, cfgSinProt, recursos);
  pfAfirmar_(salida, "sin claves protegidas configuradas, no se marca",
    pfSugerencias_(estado, ctxSinProt, "ICI1111-01", 0, 35, {}).filter(function (s) { return s.idHasta === 24; })[0].conflictos
      .indexOf("Ju 7 - 8 es clave protegida de la Escuela"), -1);

  // --- bloques del paralelo ---
  var fxB = pfFixture_();
  fxB[6][3] = "ICI1111-1"; fxB[6][4] = "AYUDANTIA"; fxB[6][6] = "S1";            // Ma 1-2, ayudantía
  fxB[7][3] = "ICI1111-1"; fxB[7][4] = "LABORATORIO"; fxB[7][6] = "S1";          // Mi 1-2, lab en dos salas
  fxB[7][8] = "ICI1111-1"; fxB[7][9] = "LABORATORIO"; fxB[7][11] = "S2";
  var catB = pfConstruirCatalogo_(fxB, cfg);
  var ctxB = pfContexto_(catB, [["ICI1111-01", "ICI2222-02"]], cfg, null);
  var blB = pfBloquesDelParalelo_(ctxB, "ICI1111-01", 7, pfChoquesPorBloque_(ctxB, "ICI1111-01"));
  pfAfirmar_(salida, "bloques del paralelo: orden, actividad, salas, choques y el actual",
    blB.map(function (b) { return [b.bloque, b.actividades.join("/"), b.salas.join(","), b.alumnosConChoque, b.actual]; }),
    [["Lu 1 - 2", "Cátedra", "S1", 0, false], ["Ma 1 - 2", "Ayudantía", "S1", 1, true], ["Mi 1 - 2", "Laboratorio", "S1,S2", 0, false]]);

  // --- por qué se reparten así ---
  // ICI2222-01 en Lu 3-4 y -02 en Ma 1-2. Tres alumnos de ICI2222 llevan además X-01, que está en Ma 1-2.
  var ctxR2 = pfContexto_(catalogo, [["ICI2222-01", "X-01"], ["ICI2222-01", "X-01"], ["ICI2222-01", "X-01"], ["ICI2222-02"]], cfg, null);
  ctxR2.bloquesPorParalelo = {}; for (var kb in catalogo.bloquesPorParalelo) ctxR2.bloquesPorParalelo[kb] = catalogo.bloquesPorParalelo[kb];
  ctxR2.bloquesPorParalelo["X-01"] = [7];
  var rp = pfPorQueReparto_(ctxR2, "ICI2222");
  pfAfirmar_(salida, "reparto: esperados y cuántos chocarían en cada paralelo",
    rp.filas.map(function (f) { return [f.paralelo, f.alumnos, f.chocarian]; }), [["ICI2222-01", 3, 0], ["ICI2222-02", 1, 3]]);
  pfAfirmar_(salida, "y con qué chocarían", rp.filas[1].causas.map(function (c) { return [c.con, c.bloques, c.alumnos]; }),
    [["X-01", ["Ma 1 - 2"], 3]]);
  // Los 3 con X-01 solo pueden ir al -01; al cuarto le dan igual los dos y se reparte por mitades.
  pfAfirmar_(salida, "a quiénes les conviene cada paralelo (sin choque nuevo; empate por mitades)",
    rp.filas.map(function (f) { return f.leConviene; }), [3.5, 0.5]);
  // Un curso que choca en dos bloques del paralelo cuenta una vez por alumno (antes se sumaba dos veces)
  var ctxR4 = pfContexto_(catalogo, [["ICI2222-01", "Y-01"], ["ICI2222-02"]], cfg, null);
  ctxR4.bloquesPorParalelo = { "ICI2222-01": [1, 8], "ICI2222-02": [7], "Y-01": [1, 8] };
  ctxR4.catalogo = { cursoParalelos: { ICI2222: ["ICI2222-01", "ICI2222-02"] } };
  var c4 = pfPorQueReparto_(ctxR4, "ICI2222").filas[0].causas[0];
  pfAfirmar_(salida, "un curso que choca en dos bloques cuenta una vez por alumno", [c4.con, c4.alumnos, c4.bloques], ["Y-01", 1, ["Lu 3 - 4", "Ma 3 - 4"]]);
  pfAfirmar_(salida, "los choques explican el reparto", [rp.total, rp.explicaChoques], [4, true]);
  pfAfirmar_(salida, "con un solo paralelo no hay reparto", pfPorQueReparto_(ctxR2, "ICI1111"), null);
  var ctxR3 = pfContexto_(catalogo, [["ICI2222-01"], ["ICI2222-02"], ["ICI2222-01"]], cfg, null);
  pfAfirmar_(salida, "sin choques, se dice que no los explican", pfPorQueReparto_(ctxR3, "ICI2222").explicaChoques, false);

  // --- qué cambió desde la fotografía ---
  pfAfirmar_(salida, "sin bloques guardados no se sabe", pfCambiosDesdeFoto_(null, { "A-01": [1] }), null);
  pfAfirmar_(salida, "cambios de bloque desde la fotografía",
    pfCambiosDesdeFoto_({ "A-01": [1, 8], "B-01": [3] }, { "A-01": [8, 1], "B-01": [24], "C-01": [2] }),
    [{ paralelo: "B-01", antes: ["Lu 7 - 8"], ahora: ["Ju 7 - 8"] }, { paralelo: "C-01", antes: [], ahora: ["Lu 5 - 6"] }]);
  pfAfirmar_(salida, "de un paralelo con varios bloques, solo el que se movió",
    pfCambiosDesdeFoto_({ "A-01": [4, 5, 13] }, { "A-01": [2, 5, 13] }), [{ paralelo: "A-01", antes: ["Lu 9 - 10"], ahora: ["Lu 5 - 6"] }]);
  var ctxF = pfContexto_(catalogo, [["ICI2222-01", "ICI1111-01"], ["ICI2222-02"]], cfg, null);
  ctxF.bloquesFoto = {}; for (var kf in catalogo.bloquesPorParalelo) ctxF.bloquesFoto[kf] = catalogo.bloquesPorParalelo[kf];
  ctxF.bloquesFoto["ICI1111-01"] = [5];       // ICI1111-01 estaba en otro bloque cuando se generó
  ctxF.bloquesFoto["ICI4444-01"] = [6];       // y ICI4444-01 también, pero no lo lleva ningún alumno de ICI2222
  var rpF = pfPorQueReparto_(ctxF, "ICI2222");
  pfAfirmar_(salida, "el reparto avisa solo lo que le importa (sus paralelos y los ramos de sus alumnos)",
    rpF.cambiosDesdeFoto.map(function (c) { return c.paralelo; }), ["ICI1111-01"]);

  // --- crear un paralelo con el horario de otro ---
  pfAfirmar_(salida, "siguiente número de paralelo", [pfSiguienteNumero_("ICI2222", [1, 2], catalogo), pfSiguienteNumero_("ICI2222", [], catalogo),
    pfSiguienteNumero_("ICI2222", [7], catalogo), pfSiguienteNumero_("ICI9999", [], catalogo)], [3, 3, 8, 1]);
  var prop = pfPropuestaNuevo_(pfFixture_(), catalogo, "ICI1111-01");
  pfAfirmar_(salida, "propuesta: los bloques del original, con sala libre sugerida",
    prop.map(function (c) { return [c.bloque, c.actividad, c.salaOrigen, c.sugerida, c.opciones.map(function (s) { return s.nombre; })]; }),
    [["Lu 1 - 2", "CATEDRA", "S1", 9, ["S2"]]]);
  var fxLab = pfFixture_(); fxLab[2][8] = "ICI1111-1"; fxLab[2][9] = "LABORATORIO";   // Lu 1-2 en S1 y S2: no queda sala
  var propLab = pfPropuestaNuevo_(fxLab, pfConstruirCatalogo_(fxLab, cfg), "ICI1111-01");
  pfAfirmar_(salida, "si en un bloque no hay salas libres, se dice", propLab.map(function (c) { return [c.bloque, c.opciones.length, c.sugerida]; }),
    [["Lu 1 - 2", 0, null], ["Lu 1 - 2", 0, null]]);

  // --- desde CursosYProfes ---
  pfAfirmar_(salida, "en CursosYProfes la clave es la fila (columna y valor no importan)",
    [pfClaveCelda_({ hoja: "CursosYProfes", fila: 5, columna: 2, valor: "a" }) === pfClaveCelda_({ hoja: "CursosYProfes", fila: 5, columna: 8, valor: "b" }),
     pfClaveCelda_({ hoja: "CursosYProfes", fila: 5, columna: 2 }) === pfClaveCelda_({ hoja: "CursosYProfes", fila: 6, columna: 2 })], [true, false]);

  // --- copiar horario a un paralelo que ya está en CursosYProfes ---
  pfAfirmar_(salida, "paralelos de la asignatura sin horario",
    pfParalelosSinHorario_([["ICI2222-1"], ["ICI2222-2"], ["ICI2222-5"], ["ICI2222-3"], ["ICI1111-4"], [""]], "ICI2222", catalogo),
    [{ texto: "ICI2222-3", numero: 3 }, { texto: "ICI2222-5", numero: 5 }]);

  // --- la frase que explica el reparto ---
  var repD = { curso: "X", total: 100, cambiosDesdeFoto: [], filas: [
    { paralelo: "X-01", numero: "1", alumnos: 80, chocarian: 10, leConviene: 70, ventanas: 3, causas: [] },
    { paralelo: "X-02", numero: "2", alumnos: 20, chocarian: 60, leConviene: 30, ventanas: 3, causas: [{ con: "Y-01", bloques: ["Lu 1 - 2"], alumnos: 60 }] }] };
  pfAfirmar_(salida, "frase: pocos alumnos por choques",
    pfDiagnosticoReparto_(repD, "X-02", 1, false), "-2 tiene pocos alumnos (20; el promedio de la asignatura es 50). Es por choques: le chocaría al 60% de los alumnos de X, sobre todo con Y-01 (Lu 1 - 2); a -1, el más lleno, solo al 10%.");
  repD.filas[1].chocarian = 12; repD.filas[1].ventanas = 5;
  pfAfirmar_(salida, "frase: pocos alumnos por ventanas (con mejora local)",
    pfDiagnosticoReparto_(repD, "X-02", 1, true).indexOf("No es por choques: le chocaría al 12%") !== -1 &&
    pfDiagnosticoReparto_(repD, "X-02", 1, true).indexOf("aquí tendrían 5 en promedio; en -1, 3") !== -1, true);
  repD.filas[1].ventanas = 3;
  pfAfirmar_(salida, "frase: con mejora local, ni choques ni ventanas: lo dice",
    pfDiagnosticoReparto_(repD, "X-02", 1, true).indexOf("Tampoco lo explican las ventanas") !== -1, true);
  repD.filas[0].chocarian = 12;
  pfAfirmar_(salida, "frase: si el lleno choca igual, no es por choques",
    pfDiagnosticoReparto_(repD, "X-02", 1, true).indexOf("No es por choques") !== -1, true);
  pfAfirmar_(salida, "frase: sin mejora local y sin choques, sugiere regenerar",
    pfDiagnosticoReparto_(repD, "X-02", 1, false).indexOf("Regénerala") !== -1, true);
  pfAfirmar_(salida, "frase: el paralelo lleno", pfDiagnosticoReparto_(repD, "X-01", 1, true).indexOf("-1 tiene más alumnos que el promedio (80 contra 50)") === 0, true);
  repD.filas[0].alumnos = 50; repD.filas[1].alumnos = 50;
  pfAfirmar_(salida, "frase: reparto parejo", pfDiagnosticoReparto_(repD, "X-01", 1, false), "-1 tiene un reparto parejo con los demás paralelos de X.");

  // --- ¿se pueden tomar juntas? ---
  var catC = { cursoParalelos: { A: ["A-01", "A-02"], B: ["B-01", "B-02"], C: ["C-01"] },
               bloquesPorParalelo: { "A-01": [0, 7], "A-02": [1, 8], "B-01": [0], "B-02": [2], "C-01": [8] } };
  var comb = pfCombinaciones_(catC, ["A", "B", "C"]);
  pfAfirmar_(salida, "combinaciones: total, sin choque y la mejor",
    [comb.total, comb.sinChoque, comb.mejores[0].paralelos.slice().sort()], [4, 1, ["A-01", "B-02", "C-01"]]);
  // A-01 choca con los dos de B, y A-02 choca con C: no hay combinación sin choques.
  catC.bloquesPorParalelo["B-02"] = [7];
  var comb2 = pfCombinaciones_(catC, ["A", "B", "C"]);
  pfAfirmar_(salida, "sin combinación libre: mínimo de choques y sin qué asignatura se puede",
    [comb2.sinChoque, comb2.minChoques, comb2.sinEstaSePuede.slice().sort(), comb2.siempreChocan], [0, 1, ["A", "B", "C"], []]);
  catC.bloquesPorParalelo["A-02"] = [0]; catC.bloquesPorParalelo["B-02"] = [0];
  pfAfirmar_(salida, "pares que chocan siempre", pfCombinaciones_(catC, ["A", "B"]).siempreChocan, [{ a: "A", b: "B" }]);
  pfAfirmar_(salida, "una sola asignatura no se combina", pfCombinaciones_(catC, ["A"]).mejores, []);

  // --- salas réplica ---
  var cfgR = pfConfigPorDefecto(); cfgR.salasReplica = { "S2": "S1" };
  var fxR = pfFixture_();
  pfAfirmar_(salida, "columnas réplica", pfColumnasReplica_(fxR, cfgR), { replica: { 8: 3 }, real: { 3: 8 } });
  fxR[2][8] = "ICI1111-1"; fxR[2][9] = "CATEDRA";        // Lu 1-2: ICI1111-1 en S1 y su réplica en S2
  var catR2 = pfConstruirCatalogo_(fxR, cfgR);
  pfAfirmar_(salida, "la celda de la réplica se marca; la real no",
    catR2.entradas.filter(function (e) { return e.paralelo === "ICI1111-01"; }).map(function (e) { return [e.columna, e.replica]; }), [[3, false], [8, true]]);
  pfAfirmar_(salida, "la réplica no duplica bloques", catR2.bloquesPorParalelo["ICI1111-01"], [0]);
  pfAfirmar_(salida, "una sala réplica nunca se ofrece como libre", pfSalasLibres_(pfFixture_(), 2, 3, 25, cfgR).map(function (s) { return s.nombre; }), []);
  pfAfirmar_(salida, "sin réplica configurada, sí", pfSalasLibres_(pfFixture_(), 2, 3, 25).map(function (s) { return s.nombre; }), ["S2"]);

  // --- salas Génesis ---
  var fxG = pfFixture_(); fxG[0][10] = "GENESIS";       // la tercera columna de la sala S2 lo marca
  var salasG = pfSalas_(fxG, pfColumnasDeSala_(fxG));
  pfAfirmar_(salida, "las marcas de la fila 1 (GENESIS)", salasG.map(function (x) { return [x.nombre, x.capacidad, x.genesis]; }),
    [["S1", 30, false], ["S2", 30, true]]);
  pfAfirmar_(salida, "y las salas libres lo dicen", pfSalasLibres_(fxG, 7, -1, 10).map(function (x) { return [x.nombre, x.genesis]; }), [["S1", false], ["S2", true]]);

  // --- horas según MALLAS ---
  var mallasH = [["Clave", "Nombre", "CÁTEDRA", "AYUDANTIA", "TALLER", "LABORATORIO"],
                 ["ICI1111", "x", 4, 2, 0, 0], ["ICI2222", "y", 2, 0, 0, 0], ["ICI1111", "x", 9, 9, 9, 9], ["ICI3333", "z", 0, 1, 1, 0]];
  var hm = pfHorasDeMallas_(mallasH);
  pfAfirmar_(salida, "horas de MALLAS por encabezado (la primera fila de cada clave)", [hm.ICI1111, hm.ICI3333.TALLER],
    [{ CATEDRA: 4, AYUDANTIA: 2, TALLER: 0, LABORATORIO: 0 }, 1]);
  pfAfirmar_(salida, "horas de un paralelo en la grilla", pfHorasDelParalelo_(catalogo, "ICI1111-01"), { CATEDRA: 2 });
  var rh = pfRevisarHoras_(catalogo, hm, ["ICI1111-01", "ICI2222-01", "ICI2222-02", "ICI2222-07"]);
  pfAfirmar_(salida, "faltan horas: ICI1111-01 tiene 2 de cátedra (pide 4) y 0 de ayudantía (pide 2)",
    rh.filter(function (x) { return x.paralelo === "ICI1111-01"; }).map(function (x) { return [x.faltan, x.sobran, pfTextoHoras_(x)]; }),
    [[4, 0, "cátedra 2/4 · ayudantía 0/2"]]);
  pfAfirmar_(salida, "un paralelo de la hoja de cursos sin clases también aparece",
    rh.filter(function (x) { return x.paralelo === "ICI2222-07"; }).map(function (x) { return [x.sinHorario, x.faltan]; }), [[true, 2]]);
  pfAfirmar_(salida, "si calza, no aparece", rh.filter(function (x) { return x.paralelo === "ICI2222-01"; }).length, 0);
  pfAfirmar_(salida, "horas impares con el total correcto: solo se avisa",
    [pfComparaHoras_({ TALLER: 2 }, { AYUDANTIA: 1, TALLER: 1 }).impar, pfComparaHoras_({ TALLER: 4 }, { AYUDANTIA: 1, TALLER: 1 }).impar], [true, false]);
  pfAfirmar_(salida, "sobran: un bloque de más y una actividad que la malla no tiene",
    [pfComparaHoras_({ CATEDRA: 6, OTRA: 2 }, { CATEDRA: 4 }).sobran, pfComparaHoras_({ CATEDRA: 6, OTRA: 2 }, { CATEDRA: 4 }).otras], [4, ["OTRA"]]);

  // --- profesores por actividad ---
  pfAfirmar_(salida, "las ayudantías no cuentan", pfProfesoresDeClase_("(ANA)", "AYUDANTIA", false), []);
  pfAfirmar_(salida, "con taller: el primero es de cátedra, el segundo de taller",
    [pfProfesoresDeClase_("ANA, BETO", "CATEDRA", true), pfProfesoresDeClase_("ANA, BETO", "TALLER", true), pfProfesoresDeClase_("ANA, BETO", "LABORATORIO", true)],
    [["ANA"], ["BETO"], ["ANA"]]);
  pfAfirmar_(salida, "con taller y un solo nombre, es de todo", pfProfesoresDeClase_("ANA", "TALLER", true), ["ANA"]);
  pfAfirmar_(salida, "sin taller, todos los nombres son de la cátedra", pfProfesoresDeClase_("ANA, BETO", "CATEDRA", false), ["ANA", "BETO"]);
  // ICI1111-1: cátedra Lu 1-2 y taller Ma 1-2, con "ANA, CARLA"
  var fxT = pfFixture_(); fxT[2][5] = "ANA, CARLA";
  fxT[6][3] = "ICI1111-1"; fxT[6][4] = "TALLER"; fxT[6][5] = "ANA, CARLA";
  var catT = pfConstruirCatalogo_(fxT, cfg), recT = pfRecursos_(fxT, catT);
  pfAfirmar_(salida, "el profesor de cada clase", [pfProfesorDelParalelo_(recT, "ICI1111-01").porActividad,
    recT.profesorEnBloque["7|CARLA"], recT.profesorEnBloque["7|ANA"]], [{ CATEDRA: ["ANA"], TALLER: ["CARLA"] }, ["ICI1111-01"], undefined]);
  pfAfirmar_(salida, "mover el taller revisa a CARLA, no a ANA", pfConflictos_(recT, "ICI1111-01", 7, 4),
    ["CARLA ya hace clases ahí (ICI3333-01)"]);

  // --- hojas congeladas ---
  var fm = [["", "=A2"], ["", "=A3"], ["", ""], ["", "=B1"]];      // como lo entrega getFormulas: "" donde no hay fórmula
  pfAfirmar_(salida, "tramos de celdas con fórmula por columna", [pfTramosConFormula_(fm, 0), pfTramosConFormula_(fm, 1)], [[], [[0, 1], [3, 3]]]);
  pfAfirmar_(salida, "respaldo de fórmulas como texto, y de vuelta",
    pfFormulasDeRespaldo_(pfRespaldoDeFormulas_(fm)), [["", "=A2"], ["", "=A3"], ["", ""], ["", "=B1"]]);
  pfAfirmar_(salida, "el respaldo no empieza con = (no se evalúa)", pfRespaldoDeFormulas_(fm)[0][1], "F:=A2");

  // --- ResumenHorarios por script ---
  var fxRH = pfFixture_(); fxRH[3][8] = "ICI1111-1"; fxRH[3][9] = "CATEDRA"; fxRH[3][11] = "S2";
  pfAfirmar_(salida, "texto de ResumenHorarios: una línea por clase, en orden de bloque",
    pfTextosResumen_(fxRH, ["ICI1111-1", "ICI2222-2", "NADA-1"], ["CATEDRA", "AYUDANTIA"], cfg),
    [["Lu 1 - 2 (S1)\nLu 3 - 4 (S2)", ""], ["Ma 1 - 2 (S2)", ""], ["", ""]]);

  // --- taller por asignatura ---
  var entT = [{ paralelo: "ICI1111-01", actividad: "CATEDRA" }, { paralelo: "ICI1111-01", actividad: "TALLER" },
              { paralelo: "ICI1111-02", actividad: "CATEDRA" }, { paralelo: "ICI2222-01", actividad: "CATEDRA" }, { paralelo: "ICI3333-01", actividad: "CATEDRA" }];
  pfAfirmar_(salida, "con taller por asignatura: un paralelo sin su taller en la grilla, y MALLAS con horas de taller",
    pfParalelosConTaller_(entT, { ICI3333: { TALLER: 2 } }), { "ICI1111-01": true, "ICI1111-02": true, "ICI3333-01": true });

  // --- huella de la grilla ---
  var fxH = pfFixture_(), h0 = pfHuellaGrilla_(fxH);
  fxH[5][3] = "ICI9999-1";
  pfAfirmar_(salida, "la huella de la grilla cambia con una edición a mano, y no por otras columnas",
    [pfHuellaGrilla_(pfFixture_()) === h0, pfHuellaGrilla_(fxH) !== h0], [true, true]);

  // --- sala A3 ---
  pfAfirmar_(salida, "marca A3: asterisco o 'A3', no el nombre de una sala", [pfEsMarcaA3_("A3*"), pfEsMarcaA3_("*"), pfEsMarcaA3_("a3"), pfEsMarcaA3_("IBC 2-1"), pfEsMarcaA3_("A30")], [true, true, true, false, false]);
  var fxA = pfFixture_(); fxA[0][3] = ""; fxA[2][6] = "A3*"; fxA[3][6] = "PISCIS";
  pfAfirmar_(salida, "una celda marcada A3 no da nombre a la columna", pfSalas_(fxA, [3])[0].nombre, "PISCIS");
  var fxR = pfFixture_(); fxR[2][3] = "ICI1111-1"; fxR[2][4] = "CATEDRA"; fxR[2][6] = "A3*";
  pfAfirmar_(salida, "ResumenHorarios: una clase que pide A3 sale con su sala y /A3",
    pfTextosResumen_(fxR, ["ICI1111-1"], ["CATEDRA"], cfg)[0][0].split("\n")[0], "Lu 1 - 2 (" + pfSalas_(fxR, [3])[0].nombre + "/A3)");

  var fallas = 0;
  for (var i = 0; i < salida.length; i++) if (salida[i].indexOf("FALLA") === 0) fallas++;
  salida.push("");
  salida.push(fallas === 0 ? "TODO OK (" + salida.length + " comprobaciones)" : fallas + " FALLAS");
  Logger.log(salida.join("\n"));
  return salida.join("\n");
}

// ======================================================================
// PF_Panel.html — embebido para no depender de un archivo aparte
// ======================================================================

var PF_PANEL_HTML = `
<!DOCTYPE html>
<html>
  <head>
    <base target="_top">
    <style>
      * { box-sizing: border-box; }
      body { font-family: Arial, Helvetica, sans-serif; font-size: 13px; padding: 8px; margin: 0; color: #222; }
      /* Red de seguridad: si algo no cabe, se desplaza dentro de su sección en vez de cortarse. */
      .bloque { overflow-x: auto; }
      h3 { margin: 0 0 4px; font-size: 15px; }
      .sub { color: #666; font-size: 12px; margin-bottom: 12px; }
      button { padding: 8px 12px; font-size: 13px; cursor: pointer; }
      table { border-collapse: collapse; width: 100%; margin-top: 6px; }
      th, td { text-align: left; padding: 3px 4px; border-bottom: 1px solid #eee; }
      th { color: #666; font-weight: normal; font-size: 11px; text-transform: uppercase; }
      td.num { text-align: right; font-variant-numeric: tabular-nums; }
      .mejor { color: #0a7d3c; font-weight: bold; }
      .peor { color: #b00020; font-weight: bold; }
      tr.bloqueado td { color: #999; }
      .motivo { color: #b00020; font-size: 11px; padding: 0 4px 4px; }
      .bloque { margin-top: 16px; }
      .err { color: #b00020; margin-top: 10px; }
      .controles { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
      .controles label { font-size: 12px; color: #444; }
      .estado { color: #888; font-size: 11px; min-height: 14px; margin-top: 6px; }
      #salida { transition: opacity 0.15s; }
      .etiqueta { color: #777; font-size: 10px; border: 1px solid #ccc; border-radius: 3px; padding: 0 3px; }
      .nota { color: #999; font-size: 11px; margin-top: 14px; }
      button.mini { padding: 1px 5px; font-size: 11px; }
      /* Tabla de destinos: en la barra (300 px) va apretada y con títulos cortos. */
      table.destinos th, table.destinos td { padding: 3px 2px; font-size: 12px; }
      table.destinos td.dest { white-space: nowrap; }
      table.destinos td.accion { text-align: right; padding-right: 0; }
      .largo { display: none; }
      button.sala { padding: 3px 6px; font-size: 11px; margin: 2px 3px 2px 0; }
      button.sala.chica { color: #b00020; }
      button.sala.elegida { background: #dde7fb; border-color: #6a8fd8; }
      .elegir { background: #f6f8fc; padding: 6px 4px; font-size: 12px; }
      .confirmar { margin-top: 6px; }
      .confirmar button { margin-right: 4px; }
      .ok { color: #0a7d3c; font-size: 12px; margin-top: 8px; }
      .pedir { margin-top: 10px; font-size: 12px; }
      .pedir input[type=number] { width: 60px; margin-top: 6px; padding: 4px; }
      .pedir input[type=checkbox] { margin: 0 4px 0 0; vertical-align: -2px; }
      .pedir .sub { margin-top: 6px; }
      table.resumen td { padding: 4px 2px; }
      table.peores td, table.peores th { padding: 3px 2px; font-size: 12px; }
      .tambien.gris { color: #888; }
      .horas { font-size: 11px; color: #555; margin: 2px 0 6px; }
      .horas.mal { color: #b00020; }
      .horas.impar { color: #8a6d00; }
      .crear .salas button { margin: 3px 3px 0 0; font-size: 12px; }
      .crear .salas button.chica { color: #b00020; }
      .crear { background: #f6f8fc; padding: 6px 8px; margin: 4px 0 8px; font-size: 12px; }
      .crear .clase { margin-top: 6px; }
      .crear select { max-width: 100%; font-size: 12px; margin-top: 2px; }
      .crear button { margin-top: 8px; }
      .reparto table.peores tr.actual td { background: #eef3fd; }
      .diagnostico { font-size: 12px; margin: 4px 0 6px; padding: 6px 8px; background: #f6f8fc; border-left: 3px solid #4a6fb3; }
      .reparto td.causas { font-size: 10px; color: #666; padding-top: 0; padding-bottom: 4px; }
      table.reparto tr td { border-bottom: none; }
      table.reparto tr td.causas { border-bottom: 1px solid #eee; }
      .nombrecurso { font-size: 12px; color: #333; margin: -2px 0 4px; }
      table.bloquescurso { margin: 2px 0 6px; }
      table.bloquescurso td { padding: 1px 3px; font-size: 11px; border-bottom: 1px solid #f2f2f2; }
      table.bloquescurso tr.actual td { background: #eef3fd; }
      .resumenfoto table.resumen td { padding: 3px 2px; font-size: 12px; }
      .previa { margin: 8px 0 4px; }
      table.comparacion th, table.comparacion td { padding: 2px 3px; font-size: 11px; }
      .profe { margin-top: 8px; font-size: 12px; }
      .profe select { max-width: 100%; margin-top: 4px; font-size: 12px; }
      .profe button { margin-top: 6px; }
      button.peligro { color: #fff; background: #b00020; border-color: #b00020; }
      button.opcionvista { display: block; width: 100%; text-align: left; margin: 6px 0; padding: 8px; font-size: 13px; cursor: pointer; }
      .opcionvista.fuera { margin: 6px 0; padding: 8px; background: #f3f3f3; color: #777; font-size: 13px; }
      .vistaorigen { margin-top: 8px; }
      .notaresumen { background: #f6f8fc; padding: 6px 8px; margin-top: 8px; font-size: 11px; color: #444; }
      button.volverresumen { margin-top: 12px; }
      .pedir label.opcion { display: block; margin-top: 10px; font-weight: bold; }
      .pedir button { margin-top: 8px; }
      button.enlace { background: none; border: none; padding: 0; color: #1a55c4; cursor: pointer;
                      font-size: 13px; text-decoration: underline; text-align: left; }
      button.enlace:hover { color: #0b3a91; }
      button.volver { margin-top: 10px; }
      .solo-ancho { display: none; }
      /* Ventana ancha: se aprovecha el espacio. */
      @media (min-width: 440px) {
        body { font-size: 14px; padding: 12px 16px; }
        .solo-ancho { display: table-cell; }
        .largo { display: inline; }
        .corto { display: none; }
        table.destinos th, table.destinos td { padding: 4px 6px; font-size: 14px; }
        td, th { padding: 4px 6px; }
      }
      .tambien { color: #9a5b00; font-size: 11px; margin: 2px 0 1px; }
      button.enlace.chico { font-size: 12px; }
      td.grupo { color: #888; font-size: 11px; text-transform: uppercase; padding-top: 8px; border-bottom: 1px solid #ddd; }
      .titulo { color: #666; font-size: 11px; text-transform: uppercase; margin-top: 6px; }
      .aviso { background: #fff4d6; border-left: 3px solid #e0a800; padding: 6px 8px;
               font-size: 12px; margin-top: 8px; color: #5a4300; }
      .barra { background: #e8e8e8; height: 9px; border-radius: 2px; }
      .barra > div { background: #6a8fd8; height: 9px; border-radius: 2px; }
    </style>
  </head>
  <body>
    <h3>Sugerencias de horario</h3>
    <div class="sub">Selecciona un paralelo en HorariosYSalas o CursosYProfes, o un bloque en GeneraHorarios o Sinópticos: el panel sigue la selección.</div>
    <div class="controles">
      <div>
        <label><input type="checkbox" id="seguir" checked onchange="cambiarSeguir()"> Seguir la selección</label><br>
        <label title="Al evaluar un destino, los alumnos a quienes el cambio empeora vuelven a elegir paralelo."><input type="checkbox" id="reubicar" checked onchange="cambiarReubicar()"> Reubicar a los afectados</label>
      </div>
      <button type="button" onclick="analizar(true)">Actualizar</button>
    </div>
    <div id="estado" class="estado"></div>
    <div id="salida"></div>

    <script>
      // Apps Script no avisa al panel cuando cambia la selección, así que el panel
      // pregunta. El sondeo solo lee la celda activa; el análisis corre cuando
      // esa celda cambia, y casi siempre sale del caché.
      var INTERVALO_MS = 1500;
      var claveVista = null;    // última selección que ya se analizó (o se intentó)
      // Tres cosas distintas que pueden estar en curso. Solo las escrituras se
      // bloquean entre sí: un sondeo o un análisis en curso nunca impide un clic.
      var sondeando = false;    // pfCeldaSeleccionada en curso
      var leyendo = false;      // un análisis en curso (el del turno actual)
      var escribiendo = false;  // mover, regenerar o cambiar réplicas
      // Cada lectura lleva un turno; una respuesta de un turno viejo se descarta.
      // Así el último clic siempre gana, aunque las respuestas lleguen en otro orden.
      var turno = 0;
      var turnoAceptado = 0;    // turno de lo que está en pantalla
      var ultimoVolver = 0;     // contra el doble clic en "volver"
      var textoReplicas = null; // ayuda de "Cambiar réplicas", se pide al abrirlo
      // Precarga: mientras se mira un curso, se calculan en segundo plano los
      // primeros de su tabla de choques para que abrirlos sea instantáneo.
      var colaPrecarga = [], precargando = false, precargados = {};
      var PRECARGAR = 3, PRECARGA_VIGENTE_MS = 5 * 60 * 1000;
      var hayAnalisis = false;  // hay una tabla en pantalla que conviene conservar
      var pidiendo = null;      // aviso de regenerar en pantalla, esperando las réplicas
      var cambiandoReplicas = false;
      var viendoResumen = false;  // el resumen de la fotografía está en pantalla
      // Trabajando desde una vista (GeneraHorarios, Sinópticos): la celda elegida
      // allá y los cursos de su bloque. null si se trabaja en HorariosYSalas.
      var vistaActual = null;
      var creando = null;   // propuesta de paralelo nuevo en pantalla
      var sinHorario = null; // fila de CursosYProfes de un paralelo sin clases
      var historial = [];       // cursos desde los que se saltó, para volver
      var ignorarClave = null;  // selección de antes de un salto: no se reanaliza si la hoja aún la muestra
      var ignorarHasta = 0;     // ...pero solo unos segundos
      var ultimo = null;        // el análisis en pantalla
      var eligiendo = null;     // { idx, opciones, sala } mientras se elige sala para mover

      function $(id) { return document.getElementById(id); }
      function ponerEstado(texto) { $('estado').innerHTML = texto; }
      function atenuar(si) { $('salida').style.opacity = si ? '0.45' : '1'; }
      // Profesores elegidos en el panel para revisar disponibilidad, aún sin guardar: { paralelo: nombre }.
      var supuestos = {};
      var listaProfesores = null;
      function opciones() { return { reubicar: $('reubicar').checked, supuestos: supuestos }; }

      // Cifras por semestre: PREDICCION trae varias réplicas y todo conteo se divide.
      function fmt(x) {
        if (!x) return '0';
        var r = (x < 0 ? -1 : 1) * Math.round(Math.abs(x) * 10) / 10;
        if (r === 0) return '≈0';
        var partes = String(Math.abs(r)).split('.');
        var entero = partes[0], conPuntos = '';
        while (entero.length > 3) {
          conPuntos = '.' + entero.slice(-3) + conPuntos;
          entero = entero.slice(0, -3);
        }
        return (r < 0 ? '-' : '') + entero + conPuntos + (partes[1] ? ',' + partes[1] : '');
      }
      function porcentaje(parte, total) {
        return total ? fmt(Math.round(parte / total * 100)) + '%' : '0%';
      }

      function signo(x) {
        var t = fmt(x);
        return (x > 0 && t !== '≈0') ? '+' + t : t;
      }

      function sondear() {
        // Mientras se elige sala no se sondea: un análisis nuevo borraría la elección.
        if (sondeando || leyendo || escribiendo || eligiendo || pidiendo || cambiandoReplicas || viendoResumen || creando ||
            document.hidden || !$('seguir').checked) return;
        sondeando = true;
        var t = turno;
        google.script.run
          .withSuccessHandler(function (r) {
            sondeando = false;
            // Si mientras tanto se apretó algo, esta respuesta ya no vale.
            if (!r || t !== turno) return;
            // Tras un salto, la hoja puede seguir mostrando un momento la celda
            // anterior: esa no cuenta como cambio.
            if (r.clave === ignorarClave && new Date().getTime() < ignorarHasta) return;
            ignorarClave = null;
            if (r.clave !== claveVista) analizar(false, r.clave);
          })
          .withFailureHandler(function () { sondeando = false; })
          .pfCeldaSeleccionada();
      }

      // Toda lectura pasa por aquí: toma un turno nuevo y solo acepta su propia respuesta.
      function leer(nombre, a, b, c, d, pendiente) {
        var t = ++turno;
        var esSalto = nombre === 'pfIrAParalelo';
        leyendo = true;
        var runner = google.script.run
          .withSuccessHandler(function (r) {
            if (t !== turno) {
              // Un salto descartado que terminó después del aceptado pudo dejar la
              // hoja en su celda: se vuelve a seleccionar la del curso en pantalla.
              if (esSalto && t < turnoAceptado && ultimo && ultimo.origen) {
                ignorarClave = r && r.clave;
                ignorarHasta = new Date().getTime() + 5000;
                google.script.run.pfSeleccionarCelda(ultimo.origen.fila, ultimo.origen.columna);
              }
              return;
            }
            turnoAceptado = t;
            leyendo = false;
            recibir(r);
          })
          .withFailureHandler(function (e) {
            if (t !== turno) return;
            leyendo = false;
            // Se da por vista para no reintentar la misma celda en cada sondeo.
            if (pendiente !== undefined) claveVista = pendiente;
            mostrarError(e && e.message ? e.message : e);
          });
        if (nombre === 'pfAnalizarSeleccion') runner.pfAnalizarSeleccion(a, b);
        else if (nombre === 'pfAnalizarEn') runner.pfAnalizarEn(a, b, c, d);
        else runner.pfIrAParalelo(a, b);
      }

      function analizar(forzar, pendiente) {
        eligiendo = null;
        pidiendo = null;
        cambiandoReplicas = false;
        viendoResumen = false;
        creando = null;
        cambioSala = null;
        editandoClase = null;
        sinHorario = null;
        ponerEstado(hayAnalisis ? 'Actualizando…' : 'Calculando…');
        atenuar(hayAnalisis);
        leer('pfAnalizarSeleccion', !!forzar, opciones(), null, null, pendiente);
      }

      function recibir(r) {
        if (r.regenerar) { pedirRegenerar(r); return; }
        claveVista = r.clave;
        if (r.elegir) { vistaActual = r.vista; pintarEleccionVista(); return; }
        if (r.sinHorario) { vistaActual = { hoja: 'CursosYProfes', opciones: [] }; sinHorario = r; ultimo = null; hayAnalisis = false; pintarSinHorario(); return; }
        sinHorario = null;
        // Una respuesta sin vista viene de una celda de HorariosYSalas: se dejó la vista.
        vistaActual = r.vista ? r.vista : (r.clave && desdeVista(r.clave) ? vistaActual : null);
        mostrar(r);
      }

      function desdeVista(clave) {
        return !!vistaActual && clave.indexOf(vistaActual.hoja + '|') === 0;
      }

      // Analiza una celda concreta (tras mover o saltar), sin esperar a
      // que la selección de la hoja se ponga al día.
      function llamarConCelda(nombre, argumento, texto, conListaDelBloque) {
        eligiendo = null;
        creando = null;
        cambioSala = null;
        editandoClase = null;
        pidiendo = null;
        cambiandoReplicas = false;
        ignorarClave = claveVista;
        ignorarHasta = new Date().getTime() + 5000;
        ponerEstado(texto || 'Actualizando…');
        atenuar(true);
        var op = opciones();
        // Desde una vista: la selección se queda en la vista y no se salta de hoja.
        if (vistaActual) {
          op.claveSeleccion = claveVista;
          op.sinSeleccionar = true;
          if (conListaDelBloque) op.vista = vistaActual;
        }
        if (nombre === 'pfAnalizarEn') leer('pfAnalizarEn', argumento.fila, argumento.columna, false, op);
        else leer('pfIrAParalelo', argumento, op);
      }

      // ---------------- vistas: elegir la asignatura del bloque ----------------

      function pintarEleccionVista(error) {
        var v = vistaActual;
        atenuar(false);
        ponerEstado('');
        hayAnalisis = false;
        ultimo = null;
        var html = '<div class="bloque"><div class="sub">' + v.hoja + ' · <b>' + v.bloque + '</b></div>' +
          '<h3>¿Qué asignatura de este bloque?</h3>';
        v.opciones.forEach(function (o, k) {
          if (o.excluida) {
            html += '<div class="opcionvista fuera"><b>' + o.texto + '</b> ' + (o.tipo ? '(' + o.tipo + ')' : '') +
              '<div class="sub">' + o.excluida + '</div></div>';
          } else {
            html += '<button type="button" class="opcionvista" onclick="elegirVista(' + k + ')"><b>' + o.texto + '</b> ' +
              (o.tipo ? '· ' + o.tipo : '') + (o.sala ? ' · ' + o.sala : '') + '</button>';
          }
        });
        if (error) html += '<p class="err">' + error + '</p>';
        $('salida').innerHTML = html + '</div>';
      }

      function elegirVista(k) {
        if (escribiendo || !vistaActual) return;
        var o = vistaActual.opciones[k];
        if (!o || o.excluida) return;
        llamarConCelda('pfAnalizarEn', { fila: o.fila, columna: o.columna }, 'Abriendo ' + o.texto + '…', true);
      }

      function volverAEleccion() {
        if (!vistaActual) return;
        pintarEleccionVista();
      }

      // Una escritura invalida cualquier lectura en curso: su resultado ya no sirve.
      function empezarEscritura() {
        escribiendo = true;
        turno++;
        leyendo = false;
        colaPrecarga = [];
        precargados = {};   // tras mover o regenerar, lo precargado ya no vale
      }

      function programarPrecarga(r) {
        colaPrecarga = [];
        if (typeof setTimeout !== 'function' || !r.conflictos || !r.conflictos.filas) return;
        var modo = $('reubicar').checked ? 'R' : 'F', ahora = new Date().getTime();
        r.conflictos.filas.slice(0, PRECARGAR).forEach(function (f) {
          var k = f.con + '|' + f.idBloque + '|' + modo;
          if (precargados[k] && ahora - precargados[k] < PRECARGA_VIGENTE_MS) return;
          colaPrecarga.push({ clave: k, p: { paralelo: f.con, bloque: f.idBloque } });
        });
        setTimeout(precargarSiguiente, 600);
      }

      // De a uno y solo con el panel desocupado: nunca compite con lo que se pidió.
      function precargarSiguiente() {
        if (precargando || !colaPrecarga.length) return;
        if (leyendo || escribiendo || document.hidden) { setTimeout(precargarSiguiente, 1000); return; }
        var t = colaPrecarga.shift();
        precargando = true;
        google.script.run
          .withSuccessHandler(function (res) {
            precargando = false;
            if (res && res.ok) precargados[t.clave] = new Date().getTime();
            precargarSiguiente();
          })
          .withFailureHandler(function () { precargando = false; })
          .pfPrecargar(t.p, opciones());
      }

      // ---------------- saltar entre cursos ----------------

      function irA(i) {
        if (escribiendo || !ultimo || !ultimo.conflictos) return;
        var f = ultimo.conflictos.filas[i];
        if (!f) return;
        if (ultimo.origen) {
          var tope = historial[historial.length - 1];
          // Un doble clic no debe dejar el mismo curso dos veces en el historial.
          if (!tope || tope.paralelo !== ultimo.paralelo) {
            historial.push({ paralelo: ultimo.paralelo, fila: ultimo.origen.fila, columna: ultimo.origen.columna });
            if (historial.length > 15) historial.shift();
          }
        }
        llamarConCelda('pfIrAParalelo', { paralelo: f.con, bloque: f.idBloque }, 'Abriendo ' + f.con + '…');
      }

      // Ir a otro bloque del mismo paralelo (desde la línea "Otros bloques").
      function irABloque(k) {
        if (escribiendo || !ultimo || !ultimo.bloquesParalelo) return;
        var b = ultimo.bloquesParalelo[k];
        if (!b) return;
        if (ultimo.origen) {
          var tope = historial[historial.length - 1];
          if (!tope || tope.paralelo !== ultimo.paralelo || tope.fila !== ultimo.origen.fila || tope.columna !== ultimo.origen.columna) {
            historial.push({ paralelo: ultimo.paralelo, fila: ultimo.origen.fila, columna: ultimo.origen.columna,
                             etiqueta: ultimo.paralelo + ' ' + ultimo.bloqueActual });
            if (historial.length > 15) historial.shift();
          }
        }
        llamarConCelda('pfIrAParalelo', { paralelo: ultimo.paralelo, bloque: b.idBloque },
          'Abriendo ' + ultimo.paralelo + ' en ' + b.bloque + '…');
      }

      function volver() {
        var ahora = new Date().getTime();
        if (escribiendo || !historial.length || ahora - ultimoVolver < 700) return;
        ultimoVolver = ahora;
        var destino = historial.pop();
        llamarConCelda('pfIrAParalelo', destino, 'Volviendo a ' + destino.paralelo + '…');
      }

      // La fotografía se deriva de PREDICCION. Si PREDICCION cambió, o se
      // agregaron o quitaron paralelos, hay que regenerarla. Se pregunta antes
      // cuántas réplicas trae PREDICCION, con el número propuesto ya escrito.
      function pedirRegenerar(r, error) {
        pidiendo = r;
        atenuar(false);
        ponerEstado('');
        var s = r.replicas || { sugerido: 20, texto: '' };
        $('salida').innerHTML =
          (r.forzado ? '<div class="sub"><b>Regenerar la fotografía</b></div>'
                     : '<div class="aviso">Hay que regenerar la fotografía: ' + r.motivo + '.</div>') +
          '<div class="pedir">¿Cuántas réplicas del semestre trae PREDICCION?<br>' +
          '<input type="number" id="nrep" min="1" max="1000" step="1" value="' + s.sugerido + '"> ' +
          '<div class="sub">' + (s.texto || '') + '</div>' +
          '<label class="opcion"><input type="checkbox" id="nlocal"' + (r.busquedaLocal ? ' checked' : '') + '> ' +
          'Mejora local de ventanas</label>' +
          '<div class="sub">Reduce las ventanas sin agregar choques, pero no mira cuántos hay en cada paralelo: ' +
          'puede desbalancearlos mucho, y con ellos la estimación de CursosYProfes.</div>' +
          '<button type="button" id="botonRegenerar" onclick="confirmarRegenerar()">Regenerar</button>' +
          (r.forzado ? ' <button type="button" onclick="cancelarRegenerar()">Cancelar</button>' : '') +
          (error ? '<p class="err">' + error + '</p>' : '') +
          '<div class="sub">Tarda lo mismo que desde el menú.</div></div>';
        hayAnalisis = false;
      }

      // Regenerar a mano, por ejemplo para cambiar el modo de la mejora local.
      function pedirRegenerarManual() {
        if (escribiendo) return;
        var previo = ultimo;
        google.script.run
          .withSuccessHandler(function (d) {
            pedirRegenerar({ forzado: true, replicas: d.replicas, busquedaLocal: d.busquedaLocal, volverA: previo });
          })
          .pfDatosRegenerar();
      }

      function cancelarRegenerar() {
        var r = pidiendo;
        pidiendo = null;
        if (r && r.volverA) { ultimo = r.volverA; hayAnalisis = true; pintar(ultimo); }
        else analizar(false);
      }

      function confirmarRegenerar() {
        if (!pidiendo || escribiendo) return;
        var valor = String($('nrep').value || '').trim();
        if (!/^[0-9]+$/.test(valor) || Number(valor) < 1) {
          pedirRegenerar(pidiendo, 'Escribe un número entero de réplicas.');
          return;
        }
        var r = pidiendo;
        var casilla = $('nlocal');
        var local = casilla ? !!casilla.checked : null;
        empezarEscritura();
        $('botonRegenerar').disabled = true;
        ponerEstado('Regenerando la fotografía con ' + valor + ' réplicas' +
          (local === null ? '' : (local ? ', con' : ', sin') + ' mejora local') + '…');
        google.script.run
          .withSuccessHandler(function (info) {
            escribiendo = false;
            if (info && info.error) { pedirRegenerar(r, info.error); return; }
            pidiendo = null;
            claveVista = null;
            if (info && info.resumen) {
              mostrarResumen(info.resumen, 'Fotografía regenerada', [info.filtro, info.estimacion]);
              return;
            }
            analizar(false);
          })
          .withFailureHandler(function (e) {
            escribiendo = false;
            pedirRegenerar(r, e && e.message ? e.message : String(e));
          })
          .pfRegenerarDesdePanel(valor, local, !!r.forzado);
      }

      // Las réplicas solo afectan cómo se muestran las cifras: se corrigen sin regenerar.
      function pedirReplicas() {
        cambiandoReplicas = true;
        textoReplicas = null;
        pintar(ultimo);
        google.script.run
          .withSuccessHandler(function (t) {
            textoReplicas = t;
            if (cambiandoReplicas) pintar(ultimo);
          })
          .pfTextoReplicas();
      }

      function cancelarReplicas() {
        cambiandoReplicas = false;
        pintar(ultimo);
      }

      function guardarReplicas() {
        if (escribiendo) return;
        var valor = String($('nrep').value || '').trim();
        if (!/^[0-9]+$/.test(valor) || Number(valor) < 1) {
          avisarDespues = null;
          $('errReplicas').innerHTML = 'Escribe un número entero de réplicas.';
          return;
        }
        empezarEscritura();
        google.script.run
          .withSuccessHandler(function (r) {
            escribiendo = false;
            if (r.error) { $('errReplicas').innerHTML = r.error; return; }
            cambiandoReplicas = false;
            claveVista = null;
            analizar(false);
          })
          .withFailureHandler(function (e) {
            escribiendo = false;
            $('errReplicas').innerHTML = e && e.message ? e.message : String(e);
          })
          .pfCambiarReplicas(valor);
      }

      // ---------------- resumen de la fotografía ----------------

      function pedirResumen() {
        if (escribiendo) return;
        ponerEstado('Armando el resumen…');
        google.script.run
          .withSuccessHandler(function (r) {
            ponerEstado('');
            if (r.error) { avisar(r.error, true); return; }
            mostrarResumen(r.resumen, 'Resumen de la fotografía', [r.marca]);
          })
          .withFailureHandler(function (e) { ponerEstado(''); avisar(e && e.message ? e.message : String(e), true); })
          .pfResumenFotografia();
      }

      function mostrarResumen(res, titulo, notas) {
        viendoResumen = true;
        atenuar(false);
        ponerEstado('');
        var R = res.replicas || 1;
        var filas = [
          ['Mejora local de ventanas', res.busquedaLocal ? 'sí' : 'no'],
          ['Alumnos con carga', fmt(res.alumnos)],
          ['Alumnos con choque', fmt(res.alumnosConChoque) + ' (' + fmt(res.porcentajeConChoque) + '%)'],
          ['Choques', fmt(res.choques)],
          ['Ventanas por alumno', fmt(res.ventanasPorAlumno)],
          ['Desbalance entre paralelos', fmt(res.desbalance) + ' alumnos']
        ];
        var html = '<div class="bloque"><h3>' + titulo + '</h3><table class="resumen">';
        filas.forEach(function (f) { html += '<tr><td>' + f[0] + '</td><td class="num">' + f[1] + '</td></tr>'; });
        html += '</table><div class="sub">Por semestre (' + R + ' réplicas). Desbalance: desviación promedio de ' +
          'los inscritos entre los paralelos de una asignatura (' + res.asignaturasConVarios + ' con 2 o más).</div>';
        resumenMostrado = res;
        if (res.choquesTop && res.choquesTop.length) {
          html += '<div class="bloque"><div class="titulo">Choques más conflictivos</div><table class="peores">' +
            '<tr><th>Paralelos y bloques</th><th class="num">Alum.</th></tr>';
          res.choquesTop.forEach(function (p, i) {
            html += '<tr><td>' + enlaceChoque(p, i, 'a') + ' con ' + enlaceChoque(p, i, 'b') +
              '<div class="tambien' + (p.bloques.length > 1 ? '' : ' gris') + '">' +
              p.bloques.map(function (x) { return x.bloque; }).join(', ') +
              (p.bloques.length > 1 ? ' · mover un bloque no basta' : '') + '</div></td>' +
              '<td class="num">' + fmt(p.alumnos) + '</td></tr>';
          });
          html += '</table></div>';
        }
        if (res.peores && res.peores.length) {
          html += '<div class="bloque"><div class="titulo">Asignaturas con mayor desbalance</div><table class="peores">' +
            '<tr><th>Asignatura</th><th>Alumnos por paralelo</th><th class="num">Desv.</th></tr>';
          res.peores.forEach(function (p, i) {
            html += '<tr><td><b>' + p.curso + '</b></td><td>' + distribucionConEnlace(p, i) +
              '</td><td class="num">' + fmt(p.desviacion) + '</td></tr>';
          });
          html += '</table></div>';
        }
        var salto = String.fromCharCode(10);
        (notas || []).forEach(function (n) {
          if (n) html += '<div class="notaresumen">' + String(n).split(salto).join('<br>') + '</div>';
        });
        html += '<button type="button" class="volverresumen" onclick="cerrarResumen()">Volver al curso</button></div>';
        $('salida').innerHTML = html;
      }

      var resumenMostrado = null;

      // Desde el resumen, ir directo al choque: abre el primer paralelo del par en ese bloque.
      // Alumnos por paralelo; el que tiene menos esperados se puede abrir.
      function menosAlumnos(p) {
        var k = 0;
        for (var j = 1; j < p.paralelos.length; j++) if (p.paralelos[j].alumnos < p.paralelos[k].alumnos) k = j;
        return k;
      }

      function distribucionConEnlace(p, i) {
        var k = menosAlumnos(p);
        return p.paralelos.map(function (x, j) {
          if (j !== k) return '<span title="' + x.paralelo + '">' + fmt(x.alumnos) + '</span>';
          return '<button type="button" class="enlace chico" title="Ir a ' + x.paralelo + ', el paralelo con menos alumnos esperados"' +
            ' onclick="irAPeor(' + i + ')">' + fmt(x.alumnos) + ' (-' + x.numero + ')</button>';
        }).join(' · ');
      }

      function irAPeor(i) {
        if (escribiendo || !resumenMostrado || !resumenMostrado.peores) return;
        var p = resumenMostrado.peores[i];
        if (!p) return;
        var x = p.paralelos[menosAlumnos(p)];
        viendoResumen = false;
        llamarConCelda('pfIrAParalelo', { paralelo: x.paralelo }, 'Abriendo ' + x.paralelo + '…');
      }

      // Los dos cursos de un par se pueden abrir; un curso de servicio se marca como tal.
      function enlaceChoque(p, i, cual) {
        var paralelo = p[cual];
        var servicio = /-XX$/i.test(paralelo);
        return '<button type="button" class="enlace chico" title="Ir a ' + paralelo + ' en ' + p.bloques[0].bloque +
          '" onclick="irAChoque(' + i + ', ' + "'" + cual + "'" + ')">' + paralelo + '</button>' +
          (servicio ? ' <span class="etiqueta">servicio</span>' : '');
      }

      function irAChoque(i, cual) {
        if (escribiendo || !resumenMostrado || !resumenMostrado.choquesTop) return;
        var p = resumenMostrado.choquesTop[i];
        if (!p) return;
        var paralelo = cual === 'b' ? p.b : p.a;
        viendoResumen = false;
        var b = p.bloques[0];
        llamarConCelda('pfIrAParalelo', { paralelo: paralelo, bloque: b.idBloque }, 'Abriendo ' + paralelo + ' en ' + b.bloque + '…');
      }

      function cerrarResumen() {
        viendoResumen = false;
        claveVista = null;
        analizar(false);
      }

      function cambiarSeguir() {
        if ($('seguir').checked) sondear();
      }

      function cambiarReubicar() {
        if (hayAnalisis) analizar(false);
      }

      function mostrarError(texto) {
        atenuar(false);
        ponerEstado('');
        $('salida').innerHTML = '<p class="err">' + texto + '</p>';
        hayAnalisis = false;
        ultimo = null;
      }

      function mostrar(r) {
        atenuar(false);
        if (r.error) {
          if (r.suave && hayAnalisis) {
            ponerEstado(r.error + ' Se mantiene el análisis anterior.');
            return;
          }
          ponerEstado('');
          $('salida').innerHTML = '<p class="' + (r.suave ? 'sub' : 'err') + '">' + r.error + '</p>';
          hayAnalisis = false;
          ultimo = null;
          return;
        }
        ponerEstado(r.desdeCache ? 'Del caché · Actualizar recalcula' : '');
        ultimo = r;
        pintar(r);
        hayAnalisis = true;
        if (r.sinProfesor) cargarProfesores();
        programarPrecarga(r);
      }

      // ---------------- mover ----------------

      function abrirMover(idx) {
        if (!ultimo || !ultimo.origen) return;
        var s = ultimo.sugerencias[idx];
        eligiendo = { idx: idx, opciones: null, sala: null, cargando: true };
        pintar(ultimo);
        google.script.run
          .withSuccessHandler(function (o) {
            if (!eligiendo || eligiendo.idx !== idx) return;
            eligiendo.cargando = false;
            if (o.error) { eligiendo.error = o.error; } else { eligiendo.opciones = o; }
            pintar(ultimo);
          })
          .withFailureHandler(function (e) {
            if (!eligiendo) return;
            eligiendo.cargando = false;
            eligiendo.error = e && e.message ? e.message : String(e);
            pintar(ultimo);
          })
          .pfOpcionesSala({ paralelo: ultimo.paralelo, fila: ultimo.origen.fila,
                            columna: ultimo.origen.columna, destino: s.idHasta });
        // Mientras se elige sala, se calcula cómo quedaría el horario completo.
        google.script.run
          .withSuccessHandler(function (pv) {
            if (!eligiendo || eligiendo.idx !== idx) return;
            eligiendo.previa = pv;
            pintar(ultimo);
          })
          .withFailureHandler(function (e) {
            if (!eligiendo || eligiendo.idx !== idx) return;
            eligiendo.previa = { error: e && e.message ? e.message : String(e) };
            pintar(ultimo);
          })
          .pfVistaPrevia({ paralelo: ultimo.paralelo, fila: ultimo.origen.fila, columna: ultimo.origen.columna,
                           destino: s.idHasta }, opciones());
      }

      function escogerSala(k) {
        if (!eligiendo || !eligiendo.opciones) return;
        eligiendo.sala = eligiendo.opciones.salas[k];
        pintar(ultimo);
      }

      function cancelarMover() {
        eligiendo = null;
        pintar(ultimo);
      }

      function confirmarMover() {
        if (!eligiendo || !eligiendo.sala || escribiendo) return;
        var s = ultimo.sugerencias[eligiendo.idx];
        var pedido = { paralelo: ultimo.paralelo, fila: ultimo.origen.fila, columna: ultimo.origen.columna,
                       destino: s.idHasta, columnaDestino: eligiendo.sala.columna,
                       reubicar: $('reubicar').checked, mantenerSeleccion: !!vistaActual };
        empezarEscritura();
        eligiendo.moviendo = true;
        pintar(ultimo);
        ponerEstado('Moviendo ' + ultimo.paralelo + '…');
        google.script.run
          .withSuccessHandler(function (r) {
            escribiendo = false;
            eligiendo = null;
            if (r.error) { ponerEstado(''); pintar(ultimo); avisar(r.error, true); return; }
            // La selección ya quedó en la celda nueva: se analiza de inmediato ahí.
            avisarDespues = r.mensaje;
            llamarConCelda('pfAnalizarEn', { fila: r.fila, columna: r.columna });
          })
          .withFailureHandler(function (e) {
            escribiendo = false;
            eligiendo = null;
            pintar(ultimo);
            avisar(e && e.message ? e.message : String(e), true);
          })
          .pfMoverParalelo(pedido);
      }

      var avisarDespues = null;
      function avisar(texto, esError) {
        $('salida').innerHTML = '<p class="' + (esError ? 'err' : 'ok') + '">' + texto + '</p>' + $('salida').innerHTML;
      }

      function htmlEleccion(s, R) {
        var e = eligiendo;
        var html = '<tr><td colspan="7" class="elegir">';
        if (e.cargando) return html + 'Buscando salas libres en ' + s.hacia + '…</td></tr>';
        if (e.error) return html + '<span class="err">' + e.error + '</span> <button class="mini" onclick="cancelarMover()">Cerrar</button></td></tr>';
        var o = e.opciones;
        if (!o.salas.length) {
          return html + 'No hay salas libres en ' + s.hacia + '. <button class="mini" onclick="cancelarMover()">Cerrar</button></td></tr>';
        }
        html += 'Sala en ' + s.hacia + (o.estudiantes ? ' (el curso tiene ' + o.estudiantes + ' est.)' : '') + ':<br>';
        o.salas.forEach(function (sala, k) {
          var cls = 'sala' + (sala.cabe ? '' : ' chica') + (e.sala === sala ? ' elegida' : '');
          html += '<button class="' + cls + '" onclick="escogerSala(' + k + ')"' +
            (sala.cabe ? '' : ' title="Capacidad menor que los estudiantes del curso"') + '>' +
            sala.nombre + (sala.capacidad ? ' · ' + sala.capacidad : '') + (sala.genesis ? ' · Génesis' : '') + (sala.misma ? ' (la misma)' : '') + '</button>';
        });
        html += '<div class="previa"><div class="titulo">Cómo queda el horario completo</div>';
        if (!e.previa) html += '<div class="sub">Calculando…</div>';
        else if (e.previa.error) html += '<div class="err">' + e.previa.error + '</div>';
        else if (!e.previa.antes || !e.previa.despues) html += '<div class="sub">No se pudo calcular la vista previa.</div>';
        else {
          html += htmlComparacion(e.previa.antes, e.previa.despues);
          var top = (e.previa.despues.choquesTop || []).slice(0, 3);
          if (top.length) {
            var antesTop = {};
            (e.previa.antes.choquesTop || []).forEach(function (p) { antesTop[p.a + '|' + p.b] = true; });
            html += '<div class="sub">Choques más conflictivos después: ' + top.map(function (p) {
              return p.a + ' con ' + p.b + ' (' + fmt(p.alumnos) + ')' + (antesTop[p.a + '|' + p.b] ? '' : ' <b class="peor">nuevo</b>');
            }).join(' · ') + '</div>';
          }
        }
        html += '</div>';
        if (e.sala) {
          html += '<div class="confirmar">Mover ' + ultimo.paralelo + ' de ' + ultimo.bloqueActual +
            (ultimo.origen.sala ? ' (' + ultimo.origen.sala + ')' : '') + ' a ' + s.hacia + ' (' + e.sala.nombre + ')' +
            (s.reubicados && $('reubicar').checked ? ', reubicando a ' + fmt(s.reubicados / R) + ' alumnos' : '') +
            '. Alumnos con choque: ' + signo(s.deltaAlumnosConChoque / R) + '.' +
            // Cuando la cifra depende de reubicar, se dice cuánto sería sin reubicar a nadie.
            (s.reubicados && $('reubicar').checked && Math.abs(s.deltaAlumnosConChoqueSinReubicar - s.deltaAlumnosConChoque) >= 0.05 * R
              ? '<br><span class="sub">Sin reubicar a nadie serían ' + signo(s.deltaAlumnosConChoqueSinReubicar / R) +
                ' alumnos con choque: la cifra depende de que esos alumnos cambien de paralelo.</span>' : '');
          if (!e.sala.cabe) html += '<br><span class="err">La sala es más chica que el curso.</span>';
          var conConflicto = s.conflictos && s.conflictos.length;
          if (conConflicto) html += '<br><span class="err">⚠ ' + s.conflictos.join(' · ') + '</span>';
          else if (ultimo.sinProfesor && !ultimo.profesorSupuesto) {
            html += '<br><span class="sub">Sin profesor asignado: no se revisó su disponibilidad.</span>';
          }
          html += '<br><button onclick="confirmarMover()"' + (e.moviendo ? ' disabled' : '') +
            (conConflicto ? ' class="peligro">Mover de todos modos' : '>Confirmar') + '</button>' +
            '<button onclick="cancelarMover()"' + (e.moviendo ? ' disabled' : '') + '>Cancelar</button></div>';
        } else {
          html += '<div class="confirmar"><button class="mini" onclick="cancelarMover()">Cancelar</button></div>';
        }
        return html + '</td></tr>';
      }

      // ---------------- tablas ----------------

      // Título de columna corto en la barra y completo en la ventana ancha.
      function titulo2(corto, largo) {
        return '<th class="num" title="' + largo + '"><span class="corto">' + corto +
          '</span><span class="largo">' + largo + '</span></th>';
      }

      function fila(s, R, idx, conReubicar) {
        var conflictos = s.conflictos || [];
        var bloqueado = conflictos.length > 0;
        var da = s.deltaAlumnosConChoque;
        var cls = bloqueado ? '' : (da < 0 ? 'mejor' : (da > 0 ? 'peor' : ''));
        var titulo = ' title="' + signo(s.deltaChoques / R) + ' choques' +
          (conReubicar ? '. Sin reubicar: ' + signo(s.deltaAlumnosConChoqueSinReubicar / R) + ' alumnos con choque, ' +
            signo(s.deltaChoquesSinReubicar / R) + ' choques' : '') + '"';
        var puedeMover = ultimo && ultimo.origen && !(eligiendo && eligiendo.moviendo);
        var html = '<tr' + (bloqueado ? ' class="bloqueado"' : '') + '>' +
          '<td class="dest">' + (bloqueado ? '⚠ ' : '') + s.hacia + '</td>' +
          '<td class="num ' + cls + '"' + titulo + '>' + signo(da / R) + '</td>' +
          '<td class="num">' + signo(s.deltaVentanaCruda / R) + '</td>' +
          '<td class="num solo-ancho">' + signo(s.deltaChoques / R) + '</td>' +
          (conReubicar ? '<td class="num solo-ancho">' + signo(s.deltaAlumnosConChoqueSinReubicar / R) + '</td>' : '') +
          '<td class="num">' + fmt((conReubicar ? s.reubicados : s.alumnosQueCambian) / R) + '</td>' +
          '<td class="accion">' + (puedeMover ? '<button class="mini" onclick="abrirMover(' + idx + ')">Mover</button>' : '') + '</td></tr>';
        if (bloqueado) {
          html += '<tr class="bloqueado"><td colspan="7" class="motivo">' +
            conflictos.join(' · ') + '</td></tr>';
        }
        if (eligiendo && eligiendo.idx === idx) html += htmlEleccion(s, R);
        return html;
      }

      // "Cátedra: A · Taller: B" cuando son distintos; si no, "Profesor: A".
      function textoProfesores(r) {
        var pa = r.profesoresPorActividad || {}, nombres = { CATEDRA: 'Cátedra', TALLER: 'Taller', LABORATORIO: 'Laboratorio' };
        var tipos = Object.keys(pa).filter(function (t) { return pa[t].length; });
        var distintos = tipos.some(function (t) { return pa[t].join(',') !== pa[tipos[0]].join(','); });
        if (!distintos) return 'Profesor: ' + r.profesores.join(', ');
        return tipos.map(function (t) { return (nombres[t] || t) + ': ' + pa[t].join(', '); }).join(' · ');
      }

      // ---------------- profesor del paralelo ----------------

      function htmlElegirProfesor(r) {
        var actual = r.profesorSupuesto || '';
        // En asignaturas con taller: "A, B" es A en cátedra y B en taller (un solo nombre, en ambas).
        var partes = actual.split(',').map(function (x) { return x.trim(); });
        var opciones = function (id, elegido, vacio) {
          var h = '<select id="' + id + '" onchange="elegirProfesor()"><option value="">' + vacio + '</option>';
          (listaProfesores || []).forEach(function (p) {
            h += '<option value="' + p.nombre + '"' + (p.nombre === elegido ? ' selected' : '') + '>' + p.nombre + ' (' + p.sigla + ')</option>';
          });
          if (elegido && !(listaProfesores || []).some(function (p) { return p.nombre === elegido; })) h += '<option value="' + elegido + '" selected>' + elegido + '</option>';
          return h + '</select>';
        };
        var html = '<div class="profe">';
        if (r.conTaller) {
          html += '<label>Cátedra: ' + opciones('selProfe', partes[0] || '', '— sin elegir —') + '</label><br>' +
            '<label>Taller: ' + opciones('selProfeTaller', partes[1] || '', '— el mismo de cátedra —') + '</label>';
        } else {
          html += '<label>¿Quién dicta este paralelo? ' + opciones('selProfe', actual, '— sin elegir —') + '</label>';
        }
        if (!listaProfesores) html += ' <span class="sub">cargando…</span>';
        if (actual) {
          html += '<div class="sub">Revisando su disponibilidad. Aún no está guardado.</div>' +
            '<button type="button" class="mini" onclick="guardarProfesor(false)">Guardar en CursosYProfes</button>';
        }
        return html + '<p class="err" id="errProfe"></p></div>';
      }

      function cargarProfesores() {
        if (listaProfesores) return;
        google.script.run
          .withSuccessHandler(function (l) { listaProfesores = l; if (ultimo && ultimo.sinProfesor && !eligiendo) pintar(ultimo); })
          .pfListaProfesores();
      }

      function elegirProfesor() {
        if (!ultimo) return;
        var v = $('selProfe').value, t = $('selProfeTaller') ? $('selProfeTaller').value : '';
        if (v && t && t !== v) v = v + ', ' + t;   // cátedra y taller
        else if (!v && t) v = t;                   // solo taller elegido: el mismo en ambas
        if (v) supuestos[ultimo.paralelo] = v; else delete supuestos[ultimo.paralelo];
        reanalizarAqui('Revisando la disponibilidad de ' + (v || 'nadie') + '…');
      }

      // Vuelve a analizar el mismo curso en la misma celda (útil tras elegir o guardar un profesor).
      function reanalizarAqui(texto) {
        if (!ultimo || !ultimo.origen) return;
        llamarConCelda('pfAnalizarEn', { fila: ultimo.origen.fila, columna: ultimo.origen.columna }, texto, !!ultimo.vista);
      }

      function guardarProfesor(reemplazar) {
        if (escribiendo || !ultimo) return;
        var nombre = supuestos[ultimo.paralelo];
        if (!nombre) return;
        var paralelo = ultimo.paralelo;
        empezarEscritura();
        ponerEstado('Guardando…');
        google.script.run
          .withSuccessHandler(function (res) {
            escribiendo = false;
            ponerEstado('');
            if (res.confirmar) {
              $('errProfe').innerHTML = res.error + ' <button type="button" class="mini" onclick="guardarProfesor(true)">Reemplazar</button>';
              return;
            }
            if (res.error) { $('errProfe').innerHTML = res.error; return; }
            delete supuestos[paralelo];
            avisarDespues = res.mensaje;
            reanalizarAqui('Actualizando…');
          })
          .withFailureHandler(function (e) { escribiendo = false; $('errProfe').innerHTML = e && e.message ? e.message : String(e); })
          .pfAsignarProfesor({ paralelo: paralelo, nombre: nombre, reemplazar: !!reemplazar });
      }

      // ---------------- resumen de la fotografía, siempre visible ----------------

      var verDetalleResumen = false;

      function cifrasResumen(res) {
        return [
          ['Alumnos con choque', fmt(res.alumnosConChoque) + ' (' + fmt(res.porcentajeConChoque) + '%)', res.alumnosConChoque],
          ['Choques', fmt(res.choques), res.choques],
          ['Ventanas por alumno', fmt(res.ventanasPorAlumno), res.ventanasPorAlumno],
          ['Desbalance entre paralelos', fmt(res.desbalance) + ' alumnos', res.desbalance]
        ];
      }

      function htmlResumenFoto(res) {
        if (!res) return '';
        resumenMostrado = res;
        var html = '<div class="bloque resumenfoto"><div class="titulo">Horario completo · ' + fmt(res.alumnos) +
          ' alumnos por semestre</div>';
        if (ultimo && ultimo.cambiosDesdeFoto) {
          html += '<div class="sub">⚠ ' + ultimo.cambiosDesdeFoto + (ultimo.cambiosDesdeFoto === 1 ? ' paralelo cambió' : ' paralelos cambiaron') +
            ' de bloque desde que se generó la fotografía: los alumnos esperados son del horario anterior. ' +
            '<button type="button" class="enlace chico" onclick="pedirRegenerarManual()">Regenerar…</button></div>';
        }
        html += '<table class="resumen">';
        cifrasResumen(res).forEach(function (f) { html += '<tr><td>' + f[0] + '</td><td class="num">' + f[1] + '</td></tr>'; });
        html += '</table><button type="button" class="enlace chico" onclick="alternarDetalle()">' +
          (verDetalleResumen ? 'ocultar detalle' : 'ver choques más conflictivos y desbalance') + '</button>';
        if (verDetalleResumen) html += htmlDetalleResumen(res);
        return html + '</div>';
      }

      function htmlDetalleResumen(res) {
        var html = '';
        if (res.choquesTop && res.choquesTop.length) {
          html += '<div class="titulo">Choques más conflictivos</div><table class="peores">';
          res.choquesTop.forEach(function (p, i) {
            html += '<tr><td>' + enlaceChoque(p, i, 'a') + ' con ' + enlaceChoque(p, i, 'b') +
              '<div class="tambien' + (p.bloques.length > 1 ? '' : ' gris') + '">' +
              p.bloques.map(function (x) { return x.bloque; }).join(', ') + (p.bloques.length > 1 ? ' · mover un bloque no basta' : '') +
              '</div></td><td class="num">' + fmt(p.alumnos) + '</td></tr>';
          });
          html += '</table>';
        }
        if (res.peores && res.peores.length) {
          html += '<div class="titulo">Asignaturas con mayor desbalance</div><table class="peores">';
          res.peores.forEach(function (p, i) {
            html += '<tr><td><b>' + p.curso + '</b></td><td>' + distribucionConEnlace(p, i) +
              '</td><td class="num">' + fmt(p.desviacion) + '</td></tr>';
          });
          html += '</table>';
        }
        return html;
      }

      function alternarDetalle() {
        verDetalleResumen = !verDetalleResumen;
        if (ultimo) pintar(ultimo);
      }

      // Antes → después del horario completo, para decidir un movimiento.
      function htmlComparacion(antes, despues) {
        var a = cifrasResumen(antes), d = cifrasResumen(despues);
        var html = '<table class="comparacion"><tr><th></th><th class="num">Ahora</th><th class="num">Después</th><th class="num">Dif.</th></tr>';
        for (var i = 0; i < a.length; i++) {
          var dif = d[i][2] - a[i][2];
          var cls = Math.abs(dif) < 0.05 ? '' : (dif < 0 ? 'mejor' : 'peor');
          html += '<tr><td>' + a[i][0] + '</td><td class="num">' + a[i][1].split(' ')[0] + '</td><td class="num">' +
            d[i][1].split(' ')[0] + '</td><td class="num ' + cls + '">' + signo(dif) + '</td></tr>';
        }
        return html + '</table>';
      }

      // ---------------- por qué se reparten así los alumnos ----------------

      var repartoAbierto = {};   // { curso: true/false } elegido a mano; si no, se decide solo

      // Datos del paralelo dentro de su asignatura: si tiene pocos alumnos y si la sección va abierta.
      function situacionReparto(r) {
        var rep = r.reparto;
        var propia = rep.filas.filter(function (f) { return f.paralelo === r.paralelo; })[0];
        var promedio = rep.filas.reduce(function (s, f) { return s + f.alumnos; }, 0) / rep.filas.length;
        var pocos = !!(propia && promedio > 0 && propia.alumnos < 0.8 * promedio);
        return { propia: propia, promedio: promedio, pocos: pocos,
                 abierto: (rep.curso in repartoAbierto) ? repartoAbierto[rep.curso] : pocos };
      }

      function htmlReparto(r) {
        var rep = r.reparto;
        if (!rep) return '';
        var R = r.replicas || 1;
        var sit = situacionReparto(r), propia = sit.propia, promedio = sit.promedio, pocos = sit.pocos, abierto = sit.abierto;
        var html = '<div class="bloque reparto"><div class="titulo">Reparto entre los paralelos de ' + rep.curso + '</div>';
        // Con pocos alumnos, la frase del diagnóstico se ve aunque la tabla esté cerrada.
        if (pocos && r.diagnosticoReparto && !abierto) html += '<div class="diagnostico">' + r.diagnosticoReparto + '</div>';
        html += '<button type="button" class="enlace chico" onclick="alternarReparto(' + "'" + rep.curso + "'" + ')">' +
          (abierto ? 'ocultar' : '¿por qué se reparten así?') + '</button>';
        if (!abierto) return html + '</div>';
        if (r.diagnosticoReparto) html += '<div class="diagnostico">' + r.diagnosticoReparto + '</div>';
        html += '<table class="peores reparto"><tr><th>Paralelo</th>' +
          '<th class="num" title="alumnos que quedaron en ese paralelo; suman el total de la asignatura">Asignados</th>' +
          '<th class="num" title="de todos los alumnos de la asignatura, qué parte tendría choque si estuviera en ese paralelo">Les chocaría</th>' +
          '<th class="num" title="para cuántos es la mejor opción: sin choque nuevo y con menos ventanas; suman el total">Mejor opción para</th></tr>';
        rep.filas.forEach(function (f) {
          var pct = rep.total ? Math.round(100 * f.chocarian / rep.total) : 0;
          var cls = f.paralelo === r.paralelo ? ' class="actual"' : '';
          html += '<tr' + cls + '><td class="dest"><b>-' + f.numero + '</b></td>' +
            '<td class="num">' + fmt(f.alumnos / R) + '</td><td class="num">' + pct + '%</td>' +
            '<td class="num">' + fmt(f.leConviene / R) + '</td></tr>' +
            '<tr' + cls + '><td colspan="4" class="causas">' + (f.causas.length ? 'chocaría con ' + f.causas.map(function (c) {
              return c.con + ' (' + c.bloques.join(', ') + '): ' + fmt(c.alumnos / R); }).join(' · ') : 'sin choques') +
            ' · ' + fmt(f.ventanas) + ' ventanas promedio</td></tr>';
        });
        html += '</table><div class="sub">Sobre los ' + fmt(rep.total / R) + ' alumnos de ' + rep.curso + ' por semestre. ' +
          '<b>Asignados</b> y <b>Mejor opción para</b> suman ese total; <b>Les chocaría</b> es la parte de esos alumnos que tendría choque en cada paralelo, ' +
          'con sus otros ramos como están.</div>';
        // Los esperados son de la fotografía: si el horario cambió desde entonces, no calzan con "Chocarían".
        var cambios = rep.cambiosDesdeFoto;
        var botonRegenerar = ' <button type="button" class="mini" onclick="pedirRegenerarManual()">Regenerar…</button>';
        if (cambios && cambios.length) {
          html += '<div class="aviso">Desde que se generó la fotografía cambiaron de bloque: ' + cambios.slice(0, 4).map(function (c) {
            return '<b>' + c.paralelo + '</b> (' + (c.antes.join(', ') || '—') + ' → ' + (c.ahora.join(', ') || '—') + ')'; }).join(' · ') +
            (cambios.length > 4 ? ' y ' + (cambios.length - 4) + ' más' : '') +
            '. Los asignados todavía reflejan el horario anterior; "Les chocaría" y "Mejor opción para" son con el actual.' + botonRegenerar + '</div>';
        } else if (cambios === null && !r.busquedaLocal && !rep.explicaChoques) {
          html += '<div class="aviso">Sin mejora local, este reparto debería salir parejo. Lo más probable es que el horario haya cambiado ' +
            'desde que se generó la fotografía (esta fotografía no guarda con qué horario se generó). Regenérala para recalcular el reparto.' +
            botonRegenerar + '</div>';
        }
        return html + '</div>';
      }

      function alternarReparto(curso) {
        if (!ultimo || !ultimo.reparto) return;
        repartoAbierto[curso] = !situacionReparto(ultimo).abierto;
        pintar(ultimo);
      }

      // Nombre de la asignatura y todos los bloques del paralelo, para ver cómo se distribuye.
      function htmlCabeceraCurso(r) {
        var R = r.replicas || 1;
        var html = '';
        if (r.nombreCurso) {
          html += '<div class="nombrecurso">' + r.nombreCurso + (r.semestreCurso ? ' <span class="sub">· semestre ' + r.semestreCurso + '</span>' : '') + '</div>';
        }
        if (r.bloquesParalelo && r.bloquesParalelo.length) {
          html += '<table class="bloquescurso">';
          r.bloquesParalelo.forEach(function (b, k) {
            var etiqueta = b.actual ? '<b>' + b.bloque + '</b>'
              : '<button type="button" class="enlace chico" title="Ir a este bloque" onclick="irABloque(' + k + ')">' + b.bloque + '</button>';
            html += '<tr' + (b.actual ? ' class="actual"' : '') + '><td class="dest">' + etiqueta + '</td><td>' + b.actividades.join(' / ') +
              (b.salas.length ? ' · ' + b.salas.join(', ') : '') + '</td><td class="num">' +
              (b.alumnosConChoque ? '<span class="peor" title="alumnos con choque en este bloque">' + fmt(b.alumnosConChoque / R) + '</span>' : '') +
              '</td></tr>';
          });
          html += '</table>';
        }
        if (r.horasMalla) {
          var hm = r.horasMalla;
          html += '<div class="horas' + (hm.faltan || hm.sobran ? (hm.impar ? ' impar' : ' mal') : '') + '">Horas según MALLAS: ' + hm.texto +
            (hm.faltan && !hm.impar ? ' · <b>faltan ' + hm.faltan + ' h</b>' : '') + (hm.sobran && !hm.impar ? ' · <b>sobran ' + hm.sobran + ' h</b>' : '') +
            (hm.impar ? ' · horas impares: revisar cómo se reparten' : '') + '</div>';
        }
        if (!r.externo && r.origen) {
          html += cambioSala ? htmlCambioSala() :
            '<button type="button" class="enlace chico" onclick="abrirCambioSala()">cambiar sala en ' + r.bloqueActual + '</button> · ';
          html += editandoClase ? htmlEditarClase() :
            '<button type="button" class="enlace chico" onclick="abrirEditarClase()">cambiar tipo o eliminar</button> · ';
          html += creando ? htmlCrearParalelo() :
            '<button type="button" class="enlace chico" onclick="proponerParalelo()">+ copiar este horario a otro paralelo</button>';
        }
        return html;
      }

      // ---------------- cambiar de sala en el mismo bloque ----------------

      var cambioSala = null;   // { cargando, opciones, error }

      function abrirCambioSala() {
        if (escribiendo || !ultimo || !ultimo.origen) return;
        cambioSala = { cargando: true };
        pintar(ultimo);
        google.script.run
          .withSuccessHandler(function (o) { if (!cambioSala) return; cambioSala = o.error ? { error: o.error } : { opciones: o }; pintar(ultimo); })
          .withFailureHandler(function (e) { cambioSala = { error: e && e.message ? e.message : String(e) }; pintar(ultimo); })
          .pfOpcionesSala({ paralelo: ultimo.paralelo, fila: ultimo.origen.fila, columna: ultimo.origen.columna, destino: ultimo.idBloque });
      }

      function htmlCambioSala() {
        var c = cambioSala, html = '<div class="crear"><b>Cambiar sala en ' + ultimo.bloqueActual + '</b>' +
          (ultimo.origen.sala ? ' <span class="sub">(hoy en ' + ultimo.origen.sala + ')</span>' : '') + '<br>';
        if (c.cargando) return html + 'Buscando salas libres…</div>';
        if (c.error) return html + '<span class="err">' + c.error + '</span> <button type="button" class="mini" onclick="cerrarCambioSala()">Cerrar</button></div>';
        var salas = c.opciones.salas || [];
        if (!salas.length) return html + 'No hay otra sala libre en ese bloque. <button type="button" class="mini" onclick="cerrarCambioSala()">Cerrar</button></div>';
        html += '<div class="salas">' + salas.map(function (s, k) {
          return '<button type="button" class="' + (s.cabe ? '' : 'chica') + '" onclick="cambiarSala(' + k + ')">' + s.nombre +
            (s.capacidad ? ' · ' + s.capacidad : '') + (s.genesis ? ' · Génesis' : '') + '</button>'; }).join(' ') + '</div>' +
          '<button type="button" class="mini" onclick="cerrarCambioSala()">Cancelar</button></div>';
        return html;
      }

      function cerrarCambioSala() { cambioSala = null; pintar(ultimo); }

      function cambiarSala(k) {
        if (escribiendo || !cambioSala || !cambioSala.opciones) return;
        var s = cambioSala.opciones.salas[k];
        empezarEscritura();
        ponerEstado('Cambiando ' + ultimo.paralelo + ' a ' + s.nombre + '…');
        google.script.run
          .withSuccessHandler(function (r) {
            escribiendo = false; cambioSala = null;
            if (r.error) { ponerEstado(''); pintar(ultimo); avisar(r.error, true); return; }
            avisarDespues = r.mensaje;
            llamarConCelda('pfAnalizarEn', { fila: r.fila, columna: r.columna });
          })
          .withFailureHandler(function (e) { escribiendo = false; cambioSala = null; pintar(ultimo); avisar(e && e.message ? e.message : String(e), true); })
          .pfMoverParalelo({ paralelo: ultimo.paralelo, fila: ultimo.origen.fila, columna: ultimo.origen.columna,
                             destino: ultimo.idBloque, columnaDestino: s.columna, reubicar: false, mantenerSeleccion: !!vistaActual });
      }

      // ---------------- cambiar el tipo de la clase o eliminarla ----------------

      var editandoClase = null;   // { confirmarEliminar }

      function abrirEditarClase() { if (!escribiendo && ultimo && ultimo.origen) { editandoClase = {}; pintar(ultimo); } }
      function cerrarEditarClase() { editandoClase = null; pintar(ultimo); }

      function htmlEditarClase() {
        var act = (ultimo.origen.actividad || '').toUpperCase();
        var nombres = { CATEDRA: 'cátedra', AYUDANTIA: 'ayudantía', TALLER: 'taller', LABORATORIO: 'laboratorio' };
        var html = '<div class="crear"><b>' + ultimo.paralelo + ' en ' + ultimo.bloqueActual + '</b> <span class="sub">(hoy: ' + (nombres[act] || act.toLowerCase() || 'sin tipo') + ')</span><br>' +
          'Cambiar a: ' + ['CATEDRA', 'AYUDANTIA', 'TALLER', 'LABORATORIO'].filter(function (t) { return t !== act; }).map(function (t) {
            return '<button type="button" class="mini" data-t="' + t + '" onclick="cambiarTipo(this.dataset.t)">' + ({ CATEDRA: 'Cátedra', AYUDANTIA: 'Ayudantía', TALLER: 'Taller', LABORATORIO: 'Laboratorio' })[t] + '</button>'; }).join(' ') + '<br>';
        html += editandoClase.confirmarEliminar
          ? '<span class="err">¿Eliminar esta clase de la grilla?</span> <button type="button" class="mini" onclick="eliminarClase()">Sí, eliminar</button> <button type="button" class="mini" onclick="editandoClase.confirmarEliminar=false; pintar(ultimo)">No</button>'
          : '<button type="button" class="mini" onclick="editandoClase.confirmarEliminar=true; pintar(ultimo)">Eliminar esta clase</button>';
        return html + ' <button type="button" class="mini" onclick="cerrarEditarClase()">Cerrar</button></div>';
      }

      function cambiarTipo(t) {
        if (escribiendo || !ultimo) return;
        empezarEscritura();
        ponerEstado('Cambiando el tipo…');
        google.script.run
          .withSuccessHandler(function (r) {
            escribiendo = false; editandoClase = null;
            if (r.error) { ponerEstado(''); pintar(ultimo); avisar(r.error, true); return; }
            avisarDespues = r.mensaje;
            llamarConCelda('pfAnalizarEn', { fila: r.fila, columna: r.columna });
          })
          .withFailureHandler(function (e) { escribiendo = false; editandoClase = null; pintar(ultimo); avisar(e && e.message ? e.message : String(e), true); })
          .pfCambiarActividadPanel({ paralelo: ultimo.paralelo, fila: ultimo.origen.fila, columna: ultimo.origen.columna, actividad: t });
      }

      function eliminarClase() {
        if (escribiendo || !ultimo) return;
        empezarEscritura();
        ponerEstado('Eliminando la clase…');
        google.script.run
          .withSuccessHandler(function (r) {
            escribiendo = false; editandoClase = null;
            if (r.error) { ponerEstado(''); pintar(ultimo); avisar(r.error, true); return; }
            avisarDespues = r.mensaje;
            if (r.quedan) llamarConCelda('pfAnalizarEn', { fila: r.fila, columna: r.columna });
            else { ponerEstado(''); $('salida').innerHTML = '<p class="ok">' + r.mensaje + '</p>'; ultimo = null; hayAnalisis = false; }
          })
          .withFailureHandler(function (e) { escribiendo = false; editandoClase = null; pintar(ultimo); avisar(e && e.message ? e.message : String(e), true); })
          .pfEliminarClasePanel({ paralelo: ultimo.paralelo, fila: ultimo.origen.fila, columna: ultimo.origen.columna });
      }

      // ---------------- crear un paralelo nuevo con el horario de este ----------------

      function proponerParalelo(origen, destino) {
        if (escribiendo || (!ultimo && !origen)) return;
        creando = { cargando: true };
        repintarCrear();
        google.script.run
          .withSuccessHandler(function (pr) {
            if (!creando) return;
            creando = pr.error ? { error: pr.error } : pr;
            if (!pr.error) {
              creando.elegidas = {};
              // Destino: el fijado (desde la fila sin horario), o un paralelo existente sin horario, o uno nuevo.
              creando.destino = pr.destinoFijo || (pr.existentes && pr.existentes.length ? pr.existentes[0].texto : '');
            }
            repintarCrear();
          })
          .withFailureHandler(function (e) { creando = { error: e && e.message ? e.message : String(e) }; repintarCrear(); })
          .pfPropuestaParaleloNuevo({ paralelo: origen || ultimo.paralelo, destino: destino || null });
      }

      // La caja se muestra dentro del análisis o, desde una fila sin horario, sola.
      function repintarCrear() {
        if (sinHorario) pintarSinHorario(); else if (ultimo) pintar(ultimo);
      }

      function elegirDestino(v) {
        if (!creando) return;
        creando.destino = v;
        repintarCrear();
      }

      function pintarSinHorario() {
        var s = sinHorario;
        atenuar(false);
        ponerEstado('');
        var html = '<div class="bloque"><h3>' + s.paralelo + '</h3>' +
          (s.nombreCurso ? '<div class="nombrecurso">' + s.nombreCurso + '</div>' : '') +
          '<div class="aviso">No tiene clases en HorariosYSalas.</div>';
        if (creando) html += htmlCrearParalelo();
        else if (s.hermanos.length) {
          html += '<div class="sub">Copiar el horario de:</div>';
          s.hermanos.forEach(function (h, k) {
            html += '<button type="button" class="opcionvista" onclick="copiarDe(' + k + ')"><b>' + h.paralelo + '</b><br>' +
              '<span class="sub">' + h.bloques.join(' · ') + '</span></button>';
          });
        } else {
          html += '<div class="sub">Ningún otro paralelo de ' + s.clave + ' tiene horario para copiar.</div>';
        }
        $('salida').innerHTML = html + '</div>';
      }

      function copiarDe(k) {
        if (!sinHorario) return;
        proponerParalelo(sinHorario.hermanos[k].paralelo, sinHorario.paralelo);
      }

      function htmlCrearParalelo() {
        var c = creando;
        var html = '<div class="crear">';
        if (c.cargando) return html + 'Buscando salas libres…</div>';
        if (c.error) return html + '<span class="err">' + c.error + '</span> <button type="button" class="mini" onclick="cancelarCrear()">Cerrar</button></div>';
        var existentes = c.existentes || [];
        var esNuevo = !c.destino;
        if (c.destinoFijo) {
          html += 'Copiar a <b>' + c.destino + '</b> el horario de ' + c.paralelo + ':';
        } else {
          html += 'Copiar el horario de ' + c.paralelo + ' a <select onchange="elegirDestino(this.value)">';
          existentes.forEach(function (x) {
            html += '<option value="' + x.texto + '"' + (c.destino === x.texto ? ' selected' : '') + '>' + x.texto + ' (en CursosYProfes, sin horario)</option>';
          });
          html += '<option value=""' + (esNuevo ? ' selected' : '') + '>' + c.nuevo + ' (paralelo nuevo)</option></select>';
        }
        c.clases.forEach(function (cl) {
          var elegida = (cl.k in c.elegidas) ? c.elegidas[cl.k] : cl.sugerida;
          var op = cl.opciones.filter(function (s) { return s.columna === elegida; })[0];
          html += '<div class="clase">' + cl.bloque + ' · ' + cl.nombreActividad + ' <span class="sub">(original en ' + cl.salaOrigen + ')</span><br>';
          if (!cl.opciones.length) {
            html += '<span class="err">No hay salas libres en ese bloque.</span></div>';
            return;
          }
          html += '<select onchange="elegirSalaNueva(' + cl.k + ', this.value)">';
          cl.opciones.forEach(function (s) {
            html += '<option value="' + s.columna + '"' + (s.columna === elegida ? ' selected' : '') + '>' + s.nombre +
              (s.capacidad ? ' · ' + s.capacidad : '') + (s.cabe ? '' : ' (chica)') + '</option>';
          });
          html += '</select>' + (op && !op.cabe ? ' <span class="err">más chica que el curso</span>' : '') + '</div>';
        });
        var faltan = c.clases.some(function (cl) { return !cl.opciones.length; });
        var destinoTexto = c.destino || c.nuevo;
        html += '<div class="sub">' + (esNuevo
            ? 'Se agrega a CursosYProfes copiando la fila de ' + c.paralelo + ', sin profesor. '
            : 'Solo se escribe en HorariosYSalas: ' + destinoTexto + ' ya está en CursosYProfes. ') +
          'Después hay que regenerar la fotografía para repartirle alumnos.</div>' +
          (faltan ? '' : '<button type="button" onclick="crearParalelo()">' + (esNuevo ? 'Crear ' : 'Copiar a ') + destinoTexto + '</button> ') +
          '<button type="button" onclick="cancelarCrear()">Cancelar</button></div>';
        return html;
      }

      function elegirSalaNueva(k, columna) {
        if (!creando || !creando.elegidas) return;
        creando.elegidas[k] = Number(columna);
        repintarCrear();
      }

      function cancelarCrear() {
        creando = null;
        repintarCrear();
      }

      function crearParalelo() {
        if (escribiendo || !creando || !creando.clases) return;
        var c = creando;
        var asignaciones = c.clases.map(function (cl) { return { k: cl.k, columna: (cl.k in c.elegidas) ? c.elegidas[cl.k] : cl.sugerida }; });
        empezarEscritura();
        ponerEstado((c.destino ? 'Copiando el horario a ' + c.destino : 'Creando ' + c.nuevo) + '…');
        google.script.run
          .withSuccessHandler(function (r) {
            escribiendo = false;
            if (r.error) { creando = { error: r.error }; ponerEstado(''); repintarCrear(); return; }
            creando = null;
            sinHorario = null;
            avisarDespues = r.mensaje;
            llamarConCelda('pfAnalizarEn', { fila: r.fila, columna: r.columna }, 'Abriendo ' + r.nuevo + '…');
          })
          .withFailureHandler(function (e) { escribiendo = false; creando = { error: e && e.message ? e.message : String(e) }; repintarCrear(); })
          .pfCrearParalelo({ paralelo: c.paralelo, numero: c.numero, asignaciones: asignaciones, mantenerSeleccion: !!vistaActual,
                             destinoExistente: c.destino || null });
      }

      function htmlOtrosBloques(r, R) {
        if (!r.otrosBloques || !r.otrosBloques.length) return '';
        return '<div class="sub">Otros bloques de ' + r.paralelo + ' con choque: ' +
          r.otrosBloques.map(function (b, k) {
            return '<button type="button" class="enlace chico" onclick="irABloque(' + k + ')">' + b.bloque +
              '</button> (' + fmt(b.alumnos / R) + ')';
          }).join(' · ') + '</div>';
      }

      function tablaChoques(c, R) {
        if (!c || !c.filas || !c.filas.length) return '';
        var html = '<div class="bloque"><div class="titulo">Choques en este bloque</div><table>' +
          '<tr><th>Choca con</th><th class="num">Alumnos</th></tr>';
        var mostrados = 0;
        c.filas.forEach(function (f, i) {
          mostrados += f.alumnos;
          html += '<tr><td><button type="button" class="enlace" title="Ir a ' + f.con + ' en ' + f.bloque +
            '" onclick="irA(' + i + ')">' + f.con + '</button>' + (f.externo ? ' <span class="etiqueta">servicio</span>' : '');
          // Si el mismo ramo choca también en otro bloque, mover solo este no basta.
          if (f.tambienEn && f.tambienEn.length) {
            html += '<div class="tambien">⚠ También choca en ' + f.tambienEn.map(function (t) {
              return t.bloque + ' (' + fmt(t.alumnos / R) + ')';
            }).join(', ') + ': mover solo este bloque no resuelve ese choque.</div>';
          }
          html += '</td><td class="num">' + fmt(f.alumnos / R) + '</td></tr>';
        });
        if (c.total > mostrados) {
          html += '<tr><td colspan="2" class="sub">y ' + fmt((c.total - mostrados) / R) +
            ' más con otros cursos</td></tr>';
        }
        return html + '</table></div>';
      }

      function distribucion(filas, titulo, R) {
        var max = 0;
        filas.forEach(function (f) { if (f.alumnos > max) max = f.alumnos; });
        var html = '<div class="bloque"><div class="titulo">' + titulo + '</div><table>';
        filas.forEach(function (f) {
          var ancho = max ? Math.round((f.alumnos / max) * 100) : 0;
          html += '<tr><td class="num">' + f.valor + '</td>' +
            '<td style="width:55%"><div class="barra"><div style="width:' + ancho + '%"></div></div></td>' +
            '<td class="num">' + fmt(f.alumnos / R) + '</td>' +
            '<td class="num">' + fmt(f.porcentaje) + '%</td></tr>';
        });
        return html + '</table></div>';
      }

      function pintar(r) {
        if (!r) return;
        var R = r.replicas || 1;
        var html = '';
        if (avisarDespues) { html += '<p class="ok">' + avisarDespues + '</p>'; avisarDespues = null; }
        if (historial.length) {
          var tope = historial[historial.length - 1];
          html += '<button type="button" class="mini volver" onclick="volver()">← ' +
            (tope.etiqueta || tope.paralelo) + '</button>';
        }
        if (r.vista) {
          html += '<div class="sub vistaorigen">Desde ' + r.vista.hoja + ' · ' + r.vista.bloque +
            (r.vista.opciones && r.vista.opciones.length > 1
              ? ' · <button type="button" class="enlace chico" onclick="volverAEleccion()">otras asignaturas del bloque</button>' : '') +
            '</div>';
        }
        html += '<div class="bloque"><h3>' + r.paralelo + '</h3>' + htmlCabeceraCurso(r) +
          // Con la tabla de bloques arriba, basta con los alumnos; sin ella, también bloque y sala.
          '<div class="sub">' + ((r.bloquesParalelo && r.bloquesParalelo.length) ? '' :
            r.bloqueActual + (r.origen && r.origen.sala ? ' · ' + r.origen.sala : '') + ' · ') +
          fmt(r.inscritos / R) + ' alumnos estimados</div>' +
          '<div class="sub">' + (r.choquesPropios
            ? 'En este bloque: <b class="peor">' + fmt(r.alumnosConChoque / R) + ' de ' + fmt(r.inscritos / R) +
              ' alumnos con choque</b> (' + porcentaje(r.alumnosConChoque, r.inscritos) + ') · ' +
              fmt(r.choquesPropios / R) + ' choques'
            : 'En este bloque: <b class="mejor">ningún alumno con choque</b>') + '</div>' +
          '' +
          '';

        if (r.profesores && r.profesores.length && !r.profesorSupuesto) {
          html += '<div class="sub">' + textoProfesores(r) + '</div>';
        }
        if (r.notaProfesor) html += '<div class="sub">' + r.notaProfesor + '</div>';
        if (r.sinProfesor) html += htmlElegirProfesor(r);
        (r.advertencias || []).forEach(function (a) {
          html += '<div class="aviso">' + a + '</div>';
        });

        html += htmlReparto(r);
        html += htmlResumenFoto(r.resumenFoto);
        html += tablaChoques(r.conflictos, R);

        if (r.sugerencias && r.sugerencias.length) {
          html += '<div class="bloque"><div class="titulo">Mover a — efecto sobre el horario completo' +
            (r.reubicar ? ', reubicando a los afectados' : '') + '</div><table class="destinos">' +
            '<tr><th>Destino</th>' + titulo2('Alum.', 'Alumnos con choque') + titulo2('Vent.', 'Ventanas') +
            '<th class="num solo-ancho">Choques</th>' +
            (r.reubicar ? '<th class="num solo-ancho" title="Alumnos con choque si nadie se reubica">Sin reubicar</th>' : '') +
            (r.reubicar ? titulo2('Reub.', 'Reubican') : titulo2('Camb.', 'Cambian')) + '<th></th></tr>';
          var separado = false;
          r.sugerencias.forEach(function (s, i) {
            if (!separado && s.conflictos && s.conflictos.length) {
              separado = true;
              html += '<tr><td colspan="7" class="grupo">Con conflicto de profesor</td></tr>';
            }
            html += fila(s, R, i, r.reubicar);
          });
          html += '</table></div>';
        }

        html += distribucion(r.distribucionVentanas, 'Ventanas por alumno (acumulado)', R);
        html += distribucion(r.distribucionChoques, 'Choques por alumno (acumulado)', R);
        if (cambiandoReplicas) {
          html += '<div class="pedir">Réplicas del semestre en PREDICCION: ' +
            '<input type="number" id="nrep" min="1" max="1000" step="1" value="' + R + '"> ' +
            '<button type="button" onclick="guardarReplicas()">Guardar</button>' +
            '<button type="button" onclick="cancelarReplicas()">Cancelar</button>' +
            '<div class="sub">' + (textoReplicas || 'Revisando PREDICCION…') + ' Cambiarlas no regenera la fotografía.</div>' +
            '<p class="err" id="errReplicas"></p></div>';
        } else {
          html += '<div class="nota">Cifras por semestre: promedio de ' + R +
            ' réplicas simuladas de PREDICCION. <button class="mini" type="button" onclick="pedirReplicas()">Cambiar</button>' +
            '<br>Fotografía ' + (r.busquedaLocal ? 'con' : 'sin') + ' mejora local de ventanas. ' +

            '<button class="mini" type="button" onclick="pedirRegenerarManual()">Regenerar…</button></div>';
        }
        html += '</div>';
        $('salida').innerHTML = html;
      }

      setInterval(sondear, INTERVALO_MS);
      sondear();
    </script>
  </body>
</html>
`;