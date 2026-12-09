

function activarScriptPython() {

        
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const sheet = ss.getSheetByName("ProgramacionEnNavegador");
    const celdaTrigger = sheet.getRange("K1");

    // 1. Validar si ya se está ejecutando para evitar doble click accidental
    if (celdaTrigger.getValue() === true) {
      SpreadsheetApp.getUi().alert("⚠️ El proceso está siendo ejecutado. Por favor, espera.");
      return;
    }
    
    // 2. Encender el interruptor
    celdaTrigger.setValue(true);

    SpreadsheetApp.getUi().alert("El proceso ha comenzado su ejecución. Por favor, espera.");
  
  
}

function CONTARACTIVIDADES(rango, codigoBuscado) {
  // Retorno temprano si faltan argumentos
  if (!rango || !codigoBuscado) return ["(sin datos)"];
  
  const codigoObjetivo = String(codigoBuscado).trim().toLowerCase();
  
  const detalles = [];
  
  // Usar un Set es más rápido y limpio que múltiples "===" para comparar
  const salasIgnoradas = new Set(["ibc 2-b"]);//, "lab 2-c", "piscis", "taller"]);

  for (let fila = 0; fila < rango.length; fila++) {
    // Calculamos el límite del bucle interno una sola vez
    const limiteColumnas = rango[fila].length - 2;
    
    for (let col = 1; col < limiteColumnas; col++) {
      
      // 1. FILTRO RÁPIDO: Evaluar solo el código primero
      const codigoActual = String(rango[fila][col - 1]).trim().toLowerCase();
      if (!codigoActual || codigoActual !== codigoObjetivo) continue;
      let sala = String(rango[fila][col + 2]).trim();
      if (salasIgnoradas.has(sala.toLowerCase())) continue;

      // 2. Si el código coincide, recién evaluamos el tipo
      const tipo = String(rango[fila][col]).trim().toLowerCase();
      let tipoFinal = tipo;

      // 4. Construimos el string y lo guardamos
      const dato0 = String(rango[fila][0]).trim();
      detalles.push(`${dato0} (${tipoFinal}, ${sala})`);
    }
  }

  // Devolvemos el resultado en formato de fila para Google Sheets
  // [Cátedras, Ayudantías, Talleres, Laboratorios, Detalle concatenado]
  return [detalles.join("; ")];
}
