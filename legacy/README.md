# legacy/ — código de la app anterior (solo lectura)

Copia del proyecto Apps Script vinculado a la planilla de programación, tal como estaba el 2026-12-07. Sirve para leer cómo funciona hoy la app y para generar los resultados esperados de las pruebas de paridad. **No se edita**: un hook de Claude Code (`.claude/hooks/proteger_legacy.py`) lo impide. Si la app antigua cambia, se agrega otra carpeta con la nueva fecha.

- Origen: carpeta de Drive «Codigo App Script Original», donde los archivos tienen extensión .txt. En Drive, `Prediccion.gs` se llama «Prediccon.gs.txt».
- Lo que se migra es la app de `pfAbrirApp`: `PF_Todo.gs` (servidor, motor y panel) y `PF_App.html` (interfaz).
- Qué hace cada función y adónde va: `docs/INVENTARIO.md`. Reglas de negocio: `docs/HANDOFF.md`.
- No contiene datos personales. `test.gs` tiene porcentajes de aprobación y cantidad de paralelos por sigla de 2026-1.

| Archivo | Líneas | Contenido |
|---|---|---|
| PF_Todo.gs | 7.945 | Servidor de la app, motor de métricas, panel de sugerencias y pruebas (`runTestsPF`) |
| PF_App.html | 2.876 | Interfaz de la app de horarios |
| evaluar_fo.gs, ConfiguracionFO.html | 1.723 | Función objetivo y sus paneles |
| Prediccion.gs, ParametrosPrediccion.gs | 1.080 | Predicción de inscripciones (genera PREDICCION) |
| copiarCursosAProfes.gs | 125 | Copia de paralelos a CursosYProfes |
| test.gs | 160 | Datos de 2026-1 escritos en el código |
| DebugHorario.gs, Código.gs, menu.gs, Dialogos.gs | 189 | Fórmulas, menús y diálogos de la planilla |
