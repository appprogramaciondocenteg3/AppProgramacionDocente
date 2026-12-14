# tools/paridad/ — resultados esperados del código antiguo

Ejecuta el motor antiguo (`legacy/apps-script-2026-12-07/PF_Todo.gs`) en Node **sin modificarlo** y guarda sus salidas en `esperados/*.json`. Las pruebas de `backend/tests/` comparan el motor Python con esos archivos. Reemplaza los anexos que citaba HANDOFF §0 (`motor-referencia-pf.js` y `escenario-prueba-B.json`), que no se conservaron.

Requisitos: Node 18 o superior. No usa dependencias externas, solo `fs`, `path` y `vm`.

## Comandos (desde la raíz del repositorio)

| Comando | Qué hace | Resultado al 2026-12-09 |
|---|---|---|
| `node tools/paridad/run-tests-pf.js` | Ejecuta `runTestsPF` tal cual. Con `--detalle`, muestra cada línea. Sale con 0 si da «TODO OK». | «TODO OK (293 comprobaciones)»: 292 afirmaciones, 0 fallas |
| `node tools/paridad/generar-esperados.js` | Calcula G-01…G-12 sobre `fixtures/escenario-b/` y reescribe `esperados/`. Es determinista. | 12 archivos |
| `node tools/paridad/comparar-handoff.js` | Compara `esperados/` con las cifras de HANDOFF §11 (`handoff-11.js`). Solo informa y sale con 1 si algo difiere. | 112/112 cifras coinciden |

## Archivos

- `cargar-legacy.js`: `cargarMotor()` lee `PF_Todo.gs` y lo ejecuta en un contexto `vm`. Las APIs de Google (`SpreadsheetApp`, `CacheService`, `PropertiesService`, `Utilities`…) se reemplazan por objetos vacíos y `Logger.log` guarda lo que recibe. Devuelve el contexto, con todas las funciones `pf*` y las constantes `PF_*`. `plano(x)` copia una estructura del contexto vm a objetos normales.
- `run-tests-pf.js`, `generar-esperados.js`, `comparar-handoff.js`: ver la tabla.
- `handoff-11.js`: las cifras de §11 transcritas como datos, sin cálculo.
- `diferencial-resumen/`: comparador diferencial del resumen con casos al azar y el plugin de pytest que simula el `sort` de V8 12.4 (segunda revisión de la Sesión 8; ver su README).
- `diferencial-movimientos/`: comparador diferencial de los movimientos con grillas inventadas al azar, cadenas de movimientos (invariante incremental == recálculo) y separación de H8 (revisión de la Sesión 10; ver su README).
- `esperados/G-XX.json`: `{ id, caso, entradas, resultado }`. `resultado` es la salida de la función original sin retocar (por ejemplo, las sugerencias completas, no solo los deltas que cita §11).

## Reglas

- **Manda el código.** Si `comparar-handoff.js` encuentra una diferencia, no se toca `esperados/`: se corrige §11 o se anota la duda para Ignacio.
- `esperados/` solo se regenera con `generar-esperados.js`, nunca a mano. Si cambia `legacy/` o el escenario B, se regenera y se revisa el diff.

## Notas del comportamiento observado [OBS]

- **Recuento de `runTestsPF`** (V-17): agrega una línea vacía a la salida antes de contar (`PF_Todo.gs` l. 6474-6475). Por eso «293 comprobaciones» son 292 afirmaciones. La cifra distinta de la bitácora venía de una ejecución cortada y se descarta.
- **G-11 (verificación completa)** vive en `PF_App.html` (`simularCompleto` l. 1890 y `moverEnGrilla` l. 1867), que es código de navegador con estado global. `generar-esperados.js` la reproduce con las mismas llamadas a `PF_Todo.gs` (`pfConstruirCatalogo_` → `pfCursosPorAlumno_` → `pfConstruirFotografia_` → `pfEstadoDesdeFotografia_` → `pfArmarResumen_` con `pfOcupacionCompleta_`) sobre una copia de la grilla. En esa copia, la clase se mueve con los desplazamientos 0, 1, 2 y 4 (Sala no se mueve). El escenario B no tiene salas réplica ni marcas A3, así que el resto de `moverEnGrilla` no interviene. Desde la Sesión 11 el motor de Python reproduce G-11 con su propio `mover_en_grilla` y `simulacion_completa` (`backend/tests/test_cambios.py`); el resto de `moverEnGrilla` (réplicas y A3) se compara en vivo con `cargar-cliente.js`.
- **`cargar-cliente.js`** (Sesión 11): extrae de `PF_App.html` solo las funciones que nombra `FUNCIONES` (un escáner de llaves que respeta textos y comentarios) y las evalúa en el `vm` de `cargar-legacy.js` con las globales de la app (`cfg`, `ctx`, `grilla`, `catalogo`, `recursos`, `mov`, `asig`, `pendientes`, `pilaDeshacer`…). `filasPrediccion()` devuelve `__PREDICCION` y la interfaz (`pintar*`, `$`, `elegirClase`, `guardar`…) son funciones vacías. No modifica `legacy/`. Lo usa el fixture `legacy_cliente` de `backend/tests/conftest.py`. Desde la Sesión 12, `cargarCliente({ diagnosticos: true })` carga además `FUNCIONES_DIAGNOSTICOS` (diagnósticos y exportar, con el `horasFaltantes` real en vez del doble vacío) y las constantes `var` que leen (`VARIABLES_DIAGNOSTICOS`, con `extraerVariable`); lo usa el fixture `legacy_diagnosticos`. Desde la Sesión 11b, `cargarCliente({ ediciones: true })` carga además los diagnósticos, `FUNCIONES_EDICIONES` (`cambiarTipo`, `alternarA3`, `eliminarClase`, `eliminarFuera`, `intercambiarSalas`, `aplicarCambioSala`, `abrirCambioSala`, `cambiarSala`, `invertirProfesores` y las que aplican sugerencias) y la global `marcadosFuera`; lo usa el fixture `legacy_ediciones`.
- **Orden de la grilla**: el orden de `cursoParalelos` (R-CAT-03) sale del recorrido de la grilla: fila por fila y, dentro de cada fila, S1, S2, S3. El escenario B se reconstruyó con días Lu…Vi y bloques 1-2…13-14. Como G-04 coincide carácter por carácter, el orden es el mismo que el del anexo original.

## Siguiente paso

Hecho hasta la Sesión 12: los asertos de `runTestsPF` se portaron a pytest junto con cada módulo y las pruebas de `backend/tests/` leen `esperados/`. Lo que sigue es la Sesión 14a (`docs/HOJA-DE-RUTA.md`): cargar también `Prediccion.gs` y generar esperados nuevos (G-13 en adelante) sobre datos inventados de alumnos.
