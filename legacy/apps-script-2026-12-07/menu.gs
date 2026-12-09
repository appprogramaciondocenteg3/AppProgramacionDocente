/**
 * Agrega un menú personalizado al abrir la planilla.
 */
function onOpen(e) {
  SpreadsheetApp.getUi()
    .createMenu("Evaluación FO")
    .addItem("Ejecutar evaluación", "evaluarFuncionObjetivo")
    .addSeparator()
    .addItem("Configurar parámetros…", "mostrarConfiguracionFO_")
    .addItem("Restaurar parámetros (usar hoja)", "restaurarConfiguracionFO_")
    .addToUi();
  SpreadsheetApp.getUi()
    .createMenu("Herramientas")
    .addItem("Actualizar Horarios Navegador", "activarScriptPython")
    .addItem('Predicción de inscripciones…', 'abrirPrediccion')
    .addItem('Copiar cursos a CursosYProfes', 'copiarCursosAProfes')
    .addToUi();

}