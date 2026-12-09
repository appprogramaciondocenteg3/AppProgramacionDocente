# SPEC — herramienta de paridad (tools/paridad/)

## Encargo
- Funcionalidad y responsable: herramienta de paridad con el código antiguo. Felipe, Sesión 2.
- Tarjeta del tablero: «Script de paridad» (PROGRESO, primera entrada, «Sigue» 3).
- Usuario, situación concreta y decisión que necesita tomar: el equipo, al portar una función del motor, necesita saber si la versión Python da exactamente lo mismo que la de Apps Script.
- Estado: borrador. Es una herramienta interna y no tiene reglas académicas nuevas.
- Fecha y resultado de la revisión: —

## Comportamiento actual y cambio solicitado
Hoy la única referencia del comportamiento es `PF_Todo.gs`, que se ejecuta dentro de Google Sheets. Los anexos que guardaban sus resultados (HANDOFF §0) se perdieron. Se conserva el código antiguo tal cual, en solo lectura, y se agrega un harness en Node que lo ejecuta fuera de Sheets. No se porta ninguna función.

## Datos e interfaces
- Entrada: `fixtures/escenario-b/` (`horario.json` con la forma de HorariosYSalas, `prediccion.json` con la forma de PREDICCION y `config.json`).
- Salida: `tools/paridad/esperados/G-01.json … G-12.json` con `{ id, caso, entradas, resultado }`.
- Las producen los scripts de `tools/paridad/` y las consumirán las pruebas pytest de `backend/tests/`.

## Funciones antiguas que cubre
No porta funciones. Ejecuta, entre otras, `runTestsPF`, `pfRandom_`, `pfVentana_`, `pfVentanaCruda_`, `pfChoques_`, `pfNormalizarParalelo_`, `pfCursoDesdeParalelo_`, `pfNormalizarCurso_`, `pfFmt_`, `pfConstruirCatalogo_`, `pfCursosPorAlumno_`, `pfConstruirFotografia_`, `pfCodificarFotografia_`, `pfEstadoDesdeFotografia_`, `pfArmarResumen_`, `pfRazones_`, `pfRecursos_`, `pfContexto_`, `pfSugerencias_`, `pfCombinaciones_` y `pfSalasLibres_`. Las filas del INVENTARIO no cambian de estado.

## Reglas y decisiones abiertas
- Obligatoria [decisión del equipo, CLAUDE.md]: `legacy/` no se modifica. El harness lo lee como texto.
- Obligatoria: si una cifra de HANDOFF §11 difiere del código, manda el código. Se corrige el documento, no `esperados/`.
- [OBS] `simularCompleto` (G-11) está en `PF_App.html` y se reproduce con las mismas llamadas a `PF_Todo.gs` (ver tools/paridad/README.md).
- Resuelta: V-17. El harness confirma 293 = 292 afirmaciones + 1 línea vacía. La cifra de la bitácora venía de una ejecución cortada [CONF por el equipo].
- Simulación: semilla 12345, R = 1, V = 4.

## Criterios de aceptación
1. Dado `PF_Todo.gs` sin modificar, cuando se ejecuta `node tools/paridad/run-tests-pf.js`, entonces responde «TODO OK (293 comprobaciones)» y sale con 0.
2. Dado el escenario B, cuando se ejecuta `generar-esperados.js` dos veces, entonces los 12 archivos son idénticos byte a byte.
3. Dado `esperados/`, cuando se ejecuta `comparar-handoff.js`, entonces informa cada cifra de §11 como OK o DIFIERE y no modifica ningún archivo.
4. **Caso límite:** si una función del motor intentara usar una API de Google, el harness falla con un error visible (los stubs están vacíos) en vez de inventar un resultado.

## Verificación de punta a punta
Desde la raíz se ejecutan los tres comandos de `tools/paridad/README.md`. Resultado al 2026-12-09: TODO OK (293), 12 archivos deterministas y 112/112 cifras de §11 coinciden.

## Entrega
- Comprobaciones: las tres de arriba, más la comparación md5 de dos regeneraciones. Todas pasaron.
- Diferencias pendientes: ninguna con §11. V-17 resuelta.
- Revisó: —
