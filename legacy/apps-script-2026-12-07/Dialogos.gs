/**
 * Diálogos que funcionan tanto desde el menú como desde el editor de Apps Script.
 * Desde el editor (o un activador) no hay ventana disponible: el mensaje queda en
 * Ver → Registros y la acción se aplica sin confirmación.
 */

function confirmar_(mensaje) {
  let ui = null;
  try { ui = SpreadsheetApp.getUi(); } catch (e) { ui = null; }
  if (!ui) {
    Logger.log(mensaje + '\n\n(Ejecutado sin interfaz: se aplica sin confirmar.)');
    return true;
  }
  return ui.alert(mensaje, ui.ButtonSet.YES_NO) === ui.Button.YES;
}

function avisarUi_(mensaje) {
  try { SpreadsheetApp.getUi().alert(mensaje); } catch (e) { Logger.log(mensaje); }
}