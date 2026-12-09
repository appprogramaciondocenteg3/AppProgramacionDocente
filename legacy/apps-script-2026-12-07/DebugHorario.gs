/**
 * DEBUGHORARIO — reemplaza la función del mismo nombre en tu archivo de Apps Script.
 *
 * Cambios respecto a la versión anterior:
 *  - Con drop distinto de 0 (por asignatura), el código base se obtiene quitando
 *    lo que viene después del ÚLTIMO guion, tenga el largo que tenga. Antes se
 *    quitaban siempre 2 caracteres, y "MAT1002-XX" quedaba en "MAT1002-", así que
 *    ninguna MAT/FIS (ni paralelo de dos dígitos, como IER010-29) aparecía.
 *  - Con drop = 0 (por paralelo), ambos lados se comparan normalizados: "-X", "-XX"
 *    y "-XXX" valen lo mismo, y "-01" es igual a "-1". En Sinópticos los códigos
 *    están como "MAT1002-X" y en la grilla como "MAT1002-XX".
 *  - Las fórmulas que la usan no cambian.
 */

/** "MAT1002-XX" -> "MAT1002"; "FIN100-14-2" -> "FIN100-14"; sin guion, se quitan `drop` caracteres. */
function debugCodigoBase_(curso, drop) {
  const i = curso.lastIndexOf("-");
  if (i > 0) return curso.slice(0, i).trim();
  return curso.slice(0, -drop);
}

/** "MAT1002-XX" y "MAT1002-X" -> "MAT1002-X"; "ICI1241-01" -> "ICI1241-1". */
function debugParaleloNormal_(curso) {
  const i = curso.lastIndexOf("-");
  if (i <= 0) return curso;
  let seccion = curso.slice(i + 1).trim();
  if (/^X+$/.test(seccion)) seccion = "X";
  else seccion = seccion.replace(/^0+(?=\d)/, "");
  return curso.slice(0, i).trim() + "-" + seccion;
}

function DEBUGHORARIO(rangoHorarios, codigos, drop = 2) {
  const data = rangoHorarios;
  const porParalelo = Number(drop) === 0;

  // 1. Tomamos el string, lo dividimos por comas y lo convertimos en un Set
  //    (normalizado de la misma forma que se va a normalizar cada celda).
  const codsSet = new Set(
    String(codigos)                       // Aseguramos que sea texto (un rango se une con comas)
      .split(",")                         // Separamos por comas
      .map(c => c.trim().toUpperCase())   // Quitamos espacios extra y pasamos a mayúsculas
      .filter(c => c)                     // Eliminamos elementos vacíos (por si hay doble coma)
      .map(c => porParalelo ? debugParaleloNormal_(c) : c)
  );

  const resultados = [];

  for (let i = 1; i < data.length; i++) {
    const fila = data[i];
    const cursosFila = [];

    for (let j = 2; j < fila.length - 3; j++) {
      const celda = fila[j];
      if (!celda) continue;

      const curso = String(celda).trim().toUpperCase();
      if (curso.length < 3) continue;

      const clave = porParalelo ? debugParaleloNormal_(curso) : debugCodigoBase_(curso, drop);

      // Si el código existe dentro de nuestro Set de códigos separados por coma
      if (codsSet.has(clave)) {

        const tipo = String(fila[j + 1]).trim().toUpperCase().charAt(0);
        const profe = fila[j + 2];
        const sala = fila[j + 3];

        if (!porParalelo) {
          cursosFila.push(`${curso}(${tipo})\n${sala}`);
        } else {
          cursosFila.push(`${curso}(${tipo})\n${sala}\n${profe}`);
        }
      }
    }

    resultados.push(cursosFila.join("\n"));
  }

  const total = resultados.length;
  const filas = 5;
  const columnas = 7;
  const matriz = [];

  for (let i = 0; i < filas; i++) {
    const filaResultado = [];
    for (let j = 0; j < columnas; j++) {
      const index = i * columnas + j;
      filaResultado.push(index < total ? resultados[index] : "");
    }
    matriz.push(filaResultado);
  }

  return matriz;
}