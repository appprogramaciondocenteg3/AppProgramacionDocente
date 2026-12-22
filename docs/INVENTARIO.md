# INVENTARIO — funciones del código antiguo y su destino

Lista de control de la migración. Cada fila es una función de `legacy/apps-script-2026-12-07/`.
**Borrador generado automáticamente** el 2026-12-09 con un script que recorre el código: el destino y el estado son
una propuesta inicial que el equipo debe revisar. Nada aquí está confirmado por Ignacio.

## Cómo se usa

- Antes de portar una función: lee su original (archivo:línea), la sección del HANDOFF y esta fila.
- Al terminar, cambia el estado **de tus filas y nada más**. Una función no está «con paridad» hasta que su prueba compara
  contra los resultados del código antiguo (`tools/paridad/`).
- El «Resumen» de abajo no lo edita la sesión: lo pone al día la planificación con `python3 tools/resumen_inventario.py`.
  Cuántas filas cambió una sesión y por qué va en su entrada de `docs/progreso/`, no aquí.
  Las notas por sesión que siguen al resumen llegan hasta el 2026-12-16 y ya no se amplían.
- Si una función se divide, se fusiona o cambia de destino, anótalo en la fila.
- Las tarjetas del tablero (GitHub Projects) son funcionalidades; cada SPEC cita las filas que cubre.

**Estados:** `pendiente` → `portada` → `probada` → `con paridad` · `no migrar (…)` · `decisión pendiente (…)` · `portar como pruebas`

**Cómo se clasificó (heurística):**
- Una función que usa SpreadsheetApp, CacheService, PropertiesService, LockService, HtmlService, `getRange`,
  `google.script` u otras APIs de Apps Script quedó como «no migrar (plataforma Sheets)». Revisa las que mezclan
  lógica con lectura de hojas: la lógica sí se migra (por ejemplo, partes de `pfRegenerarFotografia_` o `pfGuardarTodoApp`).
- En `PF_App.html`, las funciones que calculan algo (diagnósticos, cambios, exportaciones) van al motor; el resto es interfaz.

## Resumen

| | Funciones |
|---|---|
| Total | 537 |
| Con paridad | 212 |
| Probada (interfaz) | 13 |
| Probada, sin paridad en vivo (API) | 16 |
| Portada (interfaz) | 67 |
| Portada (motor o API) | 0 |
| Pendiente (interfaz) | 50 |
| Pendiente (motor o API) | 53 |
| No migrar | 122 |
| Decisión pendiente | 0 |
| Portar como pruebas | 4 |
| Revisar (marcas en la hoja → capa visual) | 0 |

Sesión RC2 (2026-12-16): ninguna fila cambia de estado (es una regla confirmada, sin equivalente en el código antiguo). Las 6 filas cuyo código cambió o tiene un modo nuevo por V-07 y V-24 dicen dónde quedó; las demás que citan esas reglas no cambian.
Sesión 16c (2026-12-16): 29 filas de `PF_App.html` pasan a «portada (UI)»: los filtros, las tres pestañas de la lista, la descripción de lo que se ve y el reparto. `cargar`, `pintarLateral`, `pintarGrilla`, `pintarDetalle`, `pintarDetalleClase` y `elegirClase` siguen pendientes, con lo que ya está hecho y lo que falta en su fila.

Sesión 13b2 (2026-12-15): 9 filas de PF_Io dejan «pendiente». 5 pasan a «con paridad» (`pfNotaExcluida_`, `pfDemandaSinParalelo_`, `pfTextoFiltroAsignaturas_`, `pfUbicarParalelo_` y `pfArmarAnalisis_`, que va en `diagnosticos/` y no en `movimientos/`) y 4 a «probada», en `backend/app/escenarios/` (`pfVistaPrevia`, `pfListaProfesores`, `pfContextoDesdeHorario_` y `pfAnalizarCelda_`).

Sesión 16b (2026-12-15): 4 filas de `PF_App.html` pasan a «portada (UI)»: `fmt`, `signo`, `tono` y `arrancar`. `cargar`, `pintarCifras` y `pintarGrilla` siguen pendientes, con lo que ya está hecho y lo que falta en su fila.

Sesión 13b, primera parte (2026-12-15): 5 filas de PF_Io cambian de estado. 4 pasan de «pendiente» a «probada» (`pfHuellaPrediccion_`, `pfFijarMejoraLocal_`, `pfResumenDeContexto_`, `pfResumenFotografia`, en `backend/app/escenarios/`) y `pfSugerenciaReplicas_`, a «no migrar» (equipo). Las de vigencia, análisis, vista previa y lista de profesores pasan a la 13b2. Las 2 de «decisión pendiente» (`pfTextoFiltroAsignaturas_`, `pfUbicarParalelo_`) pasan a pendiente: el equipo las asignó a la 13b2.

Sesión 16a: 2 filas de `PF_App.html` cambian: `errorGeneral` pasa a «portada (UI)» y `esc` a «no migrar» (Angular escapa al interpolar). `arrancar` y `cargar` siguen pendientes: necesitan el escenario de la 13b.

Sesión 13a: 47 filas cambian. Las 37 de PF_Io marcadas «(revisar destino)» reciben destino: 26 «no migrar» (caché, vistas y selección de Sheets), 2 «probada» (`pfNombreHojaAsignaturas_`, `pfListasSemestre_`), 7 siguen «pendiente» (4 de la 13b y 3 de lógica pura sin sesión: `pfNotaExcluida_`, `pfDemandaSinParalelo_`, `pfArmarAnalisis_`) y 2 «decisión pendiente» (`pfTextoFiltroAsignaturas_`, `pfUbicarParalelo_`). Seis lecturas de hojas que estaban en «no migrar» pasan a «probada» en `backend/app/importacion/` (las lee la importación por encabezado; no hay paridad en vivo porque el original lee la hoja abierta). De `test.gs`, `calcularProbAprobacion_` y `calcularParalelos_` pasan a «con paridad» y sus dos funciones de menú a «no migrar».

Sesión 12: 58 filas cambian. 57 pasan a «con paridad»: 34 del motor (diagnósticos, exportar, `pfNumeroColumna_`, guardado), 22 ayudantes del navegador que estaban como interfaz y que los diagnósticos o la tabla necesitan (pasan al motor; ver specs/diagnosticos-exportar › Funciones que cubre) y `pfColorPorSeveridad_`, que estaba en «revisar». `pfAjustarMatriz_` pasa a «no migrar».

Sesión 11b: 9 filas de `PF_App.html` pasan de «pendiente (UI)» a «con paridad» (la lógica de las otras ediciones, en `cambios/ediciones.py`; el panel sigue en la interfaz). `pfIntercambiarCeldas_` sigue «no migrar».

2026-12-14: 23 filas reciben la nota «Decisión 2026-12-14» con las respuestas de Ignacio de ese día (HANDOFF §13). Ningún estado cambia.

Sesión 14a (2026-12-14): 22 filas de `Prediccion.gs` cambian. 16 pasan a «con paridad» (lectura, parámetros, incompatibles, simulación de un alumno, ingreso, max_real y utilidades; `mulberry32_` es `azar.mulberry32`) y 6 a «no migrar» (menú y formato de la hoja). `ejecutarPrediccion_`, `escribirAsignaciones_`, `escribirResumen_` y `textoIncompatibles_` siguen pendientes para la 14b.

Sesión 14b (2026-12-14): 5 filas pasan a «con paridad»: `ejecutarPrediccion_`, `escribirAsignaciones_`, `escribirResumen_` y `textoIncompatibles_` (de «pendiente», en `prediccion/salida.py` y `textos.py`) y `guardarParametrosPrediccion` (de «pendiente (UI)»: su validación, en `parametros.py`; guardar es de la 13b). G-18…G-21, specs/prediccion-salida.

## PF_Todo.gs › PF_Indice

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfConfigPorDefecto` | PF_Todo.gs:40 | PF_Indice | backend/motor/config.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 3: igual a Node en claves, orden y valores) |
| `pfFmt_` | PF_Todo.gs:109 | PF_Indice | backend/motor/formato.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 3: G-03 `fmt` y runTestsPF) |
| `pfMiles_` | PF_Todo.gs:120 | PF_Indice | backend/motor/formato.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 3: runTestsPF y casos en vivo) |
| `pfLeerReplicas_` | PF_Todo.gs:131 | PF_Indice | backend/motor/catalogo/normalizacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: runTestsPF l. 5885-5889 y 22 respuestas, comparado en vivo con Node) · Decisión 2026-12-10: V-11, R se toma automáticamente de la predicción; se sigue portando por paridad, pero la interfaz no pide R · Decisión 2026-12-14: V-11 y V-04, no hay celda que guarde R: la app guarda R junto con la predicción que genera, y la hoja PREDICCION no se importa |
| `pfTexto_` | PF_Todo.gs:139 | PF_Indice | backend/motor/catalogo/normalizacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 4: G-03 y runTestsPF a través del núcleo, y casos en vivo) |
| `pfRandom_` | PF_Todo.gs:144 | PF_Indice | backend/motor/azar.py (antes fotografia.py; cambio decidido en la Sesión 3, ver specs/motor-base) | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 3: G-01) |
| `pfBarajar_` | PF_Todo.gs:155 | PF_Indice | backend/motor/azar.py (antes catalogo.py; cambio decidido en la Sesión 5, ver specs/catalogo-grilla) | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: misma permutación que con pfRandom_, 5 semillas × 7 largos, comparado en vivo con Node) |
| `pfNormalizarDia_` | PF_Todo.gs:163 | PF_Indice | backend/motor/catalogo/normalizacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: a través del catálogo y 12 celdas, comparado en vivo con Node) |
| `pfNormalizarParalelo_` | PF_Todo.gs:169 | PF_Indice | backend/motor/catalogo/normalizacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 4: G-03 `paralelos`, runTestsPF y casos en vivo) · Decisión 2026-12-10: V-09 parcial, Ignacio pide corregir B-01 (`FIN100-14` es la asignatura) y B-03 (`MAT1002-X` = paralelo 1); se mantiene la paridad G-03 y la corrección va en una sesión futura de «normalización corregida» · Decisión 2026-12-14: V-09 resuelta, `IER010-100` es la asignatura `IER010`, paralelo 100; `MAT1002-X` es el paralelo 01 y conserva la marca de servicio; `FIN100-14-01` es el formato correcto y `FIN100-1401` un error de datos que se salta con aviso. Va como modo aparte en la Sesión RC1; la paridad G-03 no cambia · Sesión RC1 (2026-12-14): modo `"v09"` hecho (specs/normalizacion-corregida); el estado sigue «con paridad» porque el modo antiguo, por defecto, no cambió · Sesión RC1b (2026-12-14): el resto del motor la llama con el modo del catálogo o de la configuración (`catalogo/modo.py`, specs/modo-corregido-motor); `tests/test_llamados_con_modo.py` falla si queda un llamado sin modo |
| `pfCursoDesdeParalelo_` | PF_Todo.gs:184 | PF_Indice | backend/motor/catalogo/normalizacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 4: G-03 `paralelos`, runTestsPF y casos en vivo) · Decisión 2026-12-10: V-09 parcial, Ignacio pide corregir B-01 (`FIN100-14` es la asignatura) y B-03 (`MAT1002-X` = paralelo 1); se mantiene la paridad G-03 y la corrección va en una sesión futura de «normalización corregida» · Decisión 2026-12-14: V-09 resuelta, `IER010-100` es la asignatura `IER010`, paralelo 100; `MAT1002-X` es el paralelo 01 y conserva la marca de servicio; `FIN100-14-01` es el formato correcto y `FIN100-1401` un error de datos que se salta con aviso. Va como modo aparte en la Sesión RC1; la paridad G-03 no cambia · Sesión RC1 (2026-12-14): modo `"v09"` hecho (specs/normalizacion-corregida); el estado sigue «con paridad» porque el modo antiguo, por defecto, no cambió · Sesión RC1b (2026-12-14): el resto del motor la llama con el modo del catálogo o de la configuración (`catalogo/modo.py`, specs/modo-corregido-motor); `tests/test_llamados_con_modo.py` falla si queda un llamado sin modo |
| `pfEsExterno_` | PF_Todo.gs:193 | PF_Indice | backend/motor/catalogo/normalizacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 4: runTestsPF y casos en vivo) · Decisión 2026-12-10: V-09 parcial, Ignacio pide corregir B-01 (`FIN100-14` es la asignatura) y B-03 (`MAT1002-X` = paralelo 1); se mantiene la paridad G-03 y la corrección va en una sesión futura de «normalización corregida» · Decisión 2026-12-14: V-09 resuelta, `IER010-100` es la asignatura `IER010`, paralelo 100; `MAT1002-X` es el paralelo 01 y conserva la marca de servicio; `FIN100-14-01` es el formato correcto y `FIN100-1401` un error de datos que se salta con aviso. Va como modo aparte en la Sesión RC1; la paridad G-03 no cambia · Sesión RC1 (2026-12-14): modo `"v09"` hecho (specs/normalizacion-corregida); el estado sigue «con paridad» porque el modo antiguo, por defecto, no cambió · Sesión RC1b (2026-12-14): el resto del motor la llama con el modo del catálogo o de la configuración (`catalogo/modo.py`, specs/modo-corregido-motor); `tests/test_llamados_con_modo.py` falla si queda un llamado sin modo |
| `pfNormalizarCurso_` | PF_Todo.gs:202 | PF_Indice | backend/motor/catalogo/normalizacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 4: G-03 `token`, runTestsPF y casos en vivo) · Decisión 2026-12-10: V-09 parcial, Ignacio pide corregir B-01 (`FIN100-14` es la asignatura) y B-03 (`MAT1002-X` = paralelo 1); se mantiene la paridad G-03 y la corrección va en una sesión futura de «normalización corregida» · Decisión 2026-12-14: V-09 resuelta, `IER010-100` es la asignatura `IER010`, paralelo 100; `MAT1002-X` es el paralelo 01 y conserva la marca de servicio; `FIN100-14-01` es el formato correcto y `FIN100-1401` un error de datos que se salta con aviso. Va como modo aparte en la Sesión RC1; la paridad G-03 no cambia · Sesión RC1 (2026-12-14): modo `"v09"` hecho (specs/normalizacion-corregida); el estado sigue «con paridad» porque el modo antiguo, por defecto, no cambió · Sesión RC1b (2026-12-14): el resto del motor la llama con el modo del catálogo o de la configuración (`catalogo/modo.py`, specs/modo-corregido-motor); `tests/test_llamados_con_modo.py` falla si queda un llamado sin modo |
| `pfColumnasDeSala_` | PF_Todo.gs:213 | PF_Indice | backend/motor/catalogo/grilla.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: runTestsPF l. 5843 y 11 grillas, comparado en vivo con Node) |
| `pfValidarColumnas_` | PF_Todo.gs:229 | PF_Indice | backend/motor/catalogo/grilla.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: runTestsPF l. 5840-5844 y 11 grillas, comparado en vivo con Node) |
| `pfLetraColumna_` | PF_Todo.gs:254 | PF_Indice | backend/motor/catalogo/grilla.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: runTestsPF l. 5845 y los índices 0-999, comparado en vivo con Node) |
| `pfConstruirCatalogo_` | PF_Todo.gs:272 | PF_Indice | backend/motor/catalogo/construccion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: runTestsPF, escenario B y 33 grillas límite (revisión: números en asignaturasSemestre), JSON con orden, comparado en vivo con Node) · Sesión RC1b (2026-12-14): modo `"v09"` aparte (A10) si la configuración trae `modoNormalizacion`; registra `normalizacion` (con el conjunto `servicio`) e `invalidas`; sin la clave, igual que antes |
| `pfCursosPorAlumno_` | PF_Todo.gs:357 | PF_Indice | backend/motor/fotografia/asignacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 7: G-04/G-05 de punta a punta, runTestsPF l. 5729 y 6111, 3 matrices de matrícula (14 filas raras) × 5 valores de corregir en vivo con Node) |
| `pfConstruirFotografia_` | PF_Todo.gs:381 | PF_Indice | backend/motor/fotografia/asignacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 7: G-04 y G-05 con ==, runTestsPF l. 5732-5740 y 6147-6150, 14 catálogos inventados × 4 semillas × con/sin mejora × 2 ventanas en vivo con Node, JSON con orden) |
| `pfAsignarAlumno_` | PF_Todo.gs:402 | PF_Indice | backend/motor/fotografia/asignacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 7: por pfConstruirFotografia_; claves del prototipo y ocupación externa en vivo con Node. Su uso para reubicar se prueba en las Sesiones 10 y 11) |
| `pfOcupacionDesdeFotografia_` | PF_Todo.gs:436 | PF_Indice | backend/motor/catalogo/ocupacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: 9 fotografías, revisión: 5 y "5" misma clave; JSON con orden, comparado en vivo con Node) |
| `pfOcupacionCompleta_` | PF_Todo.gs:450 | PF_Indice | backend/motor/catalogo/ocupacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: runTestsPF l. 6087-6089 y 8 fotografías, comparado en vivo con Node) |
| `pfCambiarOcupacion_` | PF_Todo.gs:458 | PF_Indice | backend/motor/catalogo/ocupacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: 3 signos, comparado en vivo con Node; tercera revisión: dict con claves int) |
| `pfCeros_` | PF_Todo.gs:464 | PF_Indice | backend/motor/catalogo/ocupacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: a través de pfSumarBloques_, comparado en vivo con Node) |
| `pfSumarBloques_` | PF_Todo.gs:470 | PF_Indice | backend/motor/catalogo/ocupacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: 7 casos, comparado en vivo con Node) |
| `pfBacktrack_` | PF_Todo.gs:485 | PF_Indice | backend/motor/fotografia/asignacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 7: máscaras como un int; NaN = bloque 32 y decimales truncados, 11 casos en vivo con Node; pila explícita, 1 500 cursos) |
| `pfBusquedaLocal_` | PF_Todo.gs:519 | PF_Indice | backend/motor/fotografia/asignacion.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 7: por pfConstruirFotografia_ con mejora local, G-04 y runTestsPF l. 6149-6150) |
| `pfVentanaDeConteos_` | PF_Todo.gs:562 | PF_Indice | backend/motor/metricas/ (Sesión 6: va a métricas porque depende de pfVentanaDia_, pfUmbralVentana_ y pfPenalizarVentana_) | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 6: runTestsPF l. 6026-6031 (2 000 casos con mulberry32(99), cifras iguales a Node) y 15 conteos × 9 inicios en vivo) · Sesión RC3 (2026-12-18): modo aparte `v23` (V-23) con `modo_ventanas=` o `config["modoVentanas"]`; el antiguo sigue por defecto y su paridad no cambia (specs/ventanas-corregidas) |
| `pfBloquesDesdeConteos_` | PF_Todo.gs:568 | PF_Indice | backend/motor/metricas/ (Sesión 6: va a métricas porque depende de pfVentanaDia_, pfUmbralVentana_ y pfPenalizarVentana_) | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 6: runTestsPF l. 6026-6031 y 15 conteos en vivo con Node (null, negativos, decimales)) |
| `pfColumnasReplica_` | PF_Todo.gs:580 | PF_Indice | backend/motor/catalogo/salas.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: runTestsPF l. 6388 y 20 configuraciones, comparado en vivo con Node; segunda revisión: `salasReplica` que no es objeto) |
| `pfIdsBloques_` | PF_Todo.gs:597 | PF_Indice | backend/motor/catalogo/grilla.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 5: runTestsPF l. 6262 y 11 listas, comparado en vivo con Node; revisión: objeto, número y bool sin largo) |
| `pfEtiquetaBloque_` | PF_Todo.gs:608 | PF_Indice | backend/motor/constantes.py | §4.1–4.2, §5.1–5.2 | con paridad (Sesión 8: reclasificada [PROP], era «no migrar (plataforma Sheets)»: es pura, sin APIs de Sheets, y da la etiqueta «Lu 3 - 4» de choquesTop en G-06/G-07; la usan 40+ sitios. Ids −2…36, decimales, NaN, ±∞, texto y null en vivo con Node: «undefined» como JS) |

## PF_Todo.gs › PF_Metricas

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfVentana_` | PF_Todo.gs:628 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: G-02, runTestsPF l. 5711-5717 y 20 listas × 13 ventanaIdeal en vivo con Node; NaN fijado (V8 14.6)) · Sesión RC3 (2026-12-18): modo aparte `v23` (V-23) con `modo_ventanas=` o `config["modoVentanas"]`; el antiguo sigue por defecto y su paridad no cambia (specs/ventanas-corregidas) |
| `pfVentanaCruda_` | PF_Todo.gs:657 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: G-02, runTestsPF l. 5713 y 6020-6025 (3 000 casos) y 20 listas en vivo con Node) · Sesión RC3 (2026-12-18): modo aparte `v23` (V-23) con `modo_ventanas=` o `config["modoVentanas"]`; el antiguo sigue por defecto y su paridad no cambia (specs/ventanas-corregidas) |
| `pfVentanaDia_` | PF_Todo.gs:686 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: runTestsPF l. 6020-6025 (3 000 casos, cifras iguales a Node) y 15 conteos × 9 inicios en vivo) · Decisión 2026-12-14: V-23, la ventana ideal vale al menos 1 y las clases en el mismo bloque cuentan como choque, no como ventana (hecho en la Sesión RC3, 2026-12-18: modo aparte `v23`, con `modo_ventanas=` o `config["modoVentanas"]`; G-02 y G-08 no cambian; specs/ventanas-corregidas) |
| `pfUmbralVentana_` | PF_Todo.gs:708 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: 13 valores de ventanaIdeal en vivo con Node ("", null, "4", 0, -1, Infinity, true, NaN…)) · Sesión RC3 (2026-12-18): modo aparte `v23` (V-23) con `modo_ventanas=` o `config["modoVentanas"]`; el antiguo sigue por defecto y su paridad no cambia (specs/ventanas-corregidas) |
| `pfPenalizarVentana_` | PF_Todo.gs:712 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: G-02 y 8 casos en vivo con Node; revisión: cuadrado en double con enteros > 2⁵³) |
| `pfBloquesDeAlumno_` | PF_Todo.gs:716 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: 4 fotografías en vivo con Node, incluidas claves del prototipo; constructor & co. lanzan NotImplementedError (inalcanzable)) |
| `pfChoques_` | PF_Todo.gs:726 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: G-02, runTestsPF l. 5722-5723 y 20 listas en vivo con Node (5 y "5" misma clave; NaN con NaN choca); revisión: claves del prototipo cuentan como choque, como en JS) |
| `pfMetricasAlumno_` | PF_Todo.gs:736 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: runTestsPF l. 6033-6041 (35 destinos, frente a pfMetricasTrasMover_ de Node) y 4 fotografías en vivo) |
| `pfEstadoDesdeFotografia_` | PF_Todo.gs:750 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: G-06/G-07 (estado) y G-08 con fotografía de Node; runTestsPF l. 5733, 5763, 5805, 5832, 5942, 5997, 6148 con las entradas de Node) |
| `pfDesbalanceAsignatura_` | PF_Todo.gs:773 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: 5 ocupaciones × 6 listas × 4 cvIdeal en vivo con Node (NaN, null, true, 1e20); revisión: suma de la ocupación en double, como en JS) |
| `pfDesbalancePromedio_` | PF_Todo.gs:798 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: runTestsPF l. 6143-6144 y 5 ocupaciones en vivo con Node) |
| `pfRazones_` | PF_Todo.gs:810 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: G-08 (las 5 cifras con ==, fotografía de Node hasta la Sesión 7) y 220 combinaciones en vivo con Node; Math.pow exacto con alfa 1 y 2, ≤ 1 ulp con otro alfa [PROP]) · Decisión 2026-12-10: V-12 parcial, la FO no se muestra en la app (sí los choques y las ventanas); el equipo decide si E sigue en el alcance o basta con calcularla internamente · Decisión 2026-12-14: V-23, la ventana ideal vale al menos 1 y las clases en el mismo bloque cuentan como choque, no como ventana (hecho en la Sesión RC3, 2026-12-18: modo aparte `v23`, con `modo_ventanas=` o `config["modoVentanas"]`; G-02 y G-08 no cambian; specs/ventanas-corregidas) |
| `pfDistribucion_` | PF_Todo.gs:834 | PF_Metricas | backend/motor/metricas/ | §4.3, §5.3 | con paridad (Sesión 6: 12 histogramas en vivo con Node (claves "05", "-0", "1e3", "0x10", null); NaN fijado (V8 14.6)) |

## PF_Todo.gs › PF_Recursos

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfProfesoresDeClase_` | PF_Todo.gs:879 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) · Decisión 2026-12-10: V-10, el profesor se registra por actividad (reemplaza «A, B»); se porta por paridad y falta saber cómo se lee del XLSX actual · Decisión 2026-12-14: V-10 resuelta, la regla antigua da un valor deducido y corregible y, si viene la hoja «ProfesoresPorActividad», esa manda (Sesión RC5) · Hecho en la Sesión RC5 (2026-12-17, specs/profesor-actividad): `motor/profesor_actividad.py` y `construir_recursos(tabla=…)`; esta función sigue con paridad |
| `pfParalelosConTaller_` | PF_Todo.gs:896 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) · Decisión 2026-12-10: V-10, el profesor se registra por actividad (reemplaza «A, B»); se porta por paridad y falta saber cómo se lee del XLSX actual · Decisión 2026-12-14: V-10 resuelta, la regla antigua da un valor deducido y corregible y, si viene la hoja «ProfesoresPorActividad», esa manda (Sesión RC5) · Hecho en la Sesión RC5 (2026-12-17, specs/profesor-actividad): `motor/profesor_actividad.py` y `construir_recursos(tabla=…)`; esta función sigue con paridad |
| `pfNombreComparable_` | PF_Todo.gs:907 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfBuscarColumna_` | PF_Todo.gs:913 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfSepararIniciales_` | PF_Todo.gs:920 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfRecursos_` | PF_Todo.gs:934 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos); no muta el catálogo y el respaldo PF_MEMO.config.horasMallas lo pasa quien llama [PROP]; recursos del escenario B iguales a Node (G-09/G-10) |
| `pfProfesorDelParalelo_` | PF_Todo.gs:1005 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfOtrosEn_` | PF_Todo.gs:1024 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfConflictos_` | PF_Todo.gs:1038 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos); barrido completo y escenario B (CCC3003-01 desde el bloque 1 a los 35 destinos) iguales a Node · Decisión 2026-12-10: V-07 parcial, «no disponible» avisa y al aceptar se modifica la disponibilidad; un profesor con dos clases a la vez bloquea; la clave protegida sigue abierta. La paridad sigue con el comportamiento antiguo (todo blando) · Decisión 2026-12-14: V-07 resuelta en lo de Ignacio, la clave protegida bloquea salvo que el administrador lo confirme, con registro; los destinos bloqueados van al final, deshabilitados y con su motivo (Sesión RC2). La paridad sigue con el comportamiento antiguo · Hecho en la RC2 (2026-12-16): `movimientos/detalle.py`, modo `"v07"` |
| `pfSiglaDeProfesor_` | PF_Todo.gs:1072 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfPuedeEnBloque_` | PF_Todo.gs:1082 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) · Decisión 2026-12-10: V-07 parcial, «no disponible» avisa y al aceptar se modifica la disponibilidad; un profesor con dos clases a la vez bloquea; la clave protegida sigue abierta. La paridad sigue con el comportamiento antiguo (todo blando) · Decisión 2026-12-14: V-07 resuelta en lo de Ignacio, la clave protegida bloquea salvo que el administrador lo confirme, con registro; los destinos bloqueados van al final, deshabilitados y con su motivo (Sesión RC2). La paridad sigue con el comportamiento antiguo |
| `pfListaProfesores_` | PF_Todo.gs:1090 | PF_Recursos | backend/motor/recursos.py | §4.5 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |

## PF_Todo.gs › PF_Delta

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfIndiceInverso_` | PF_Todo.gs:1110 | PF_Delta | backend/motor/movimientos/estado.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: en vivo con Node (escenario B y grillas inventadas)) |
| `pfClonarEstado_` | PF_Todo.gs:1122 | PF_Delta | backend/motor/movimientos/estado.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: dentro de pfAplicarMovimiento_, en vivo con Node) |
| `pfMoverEnHistograma_` | PF_Todo.gs:1136 | PF_Delta | backend/motor/movimientos/estado.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: en vivo con Node, también casillas que se borran) |
| `pfBloquesConMovimiento_` | PF_Todo.gs:1143 | PF_Delta | backend/motor/movimientos/estado.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: en vivo con Node; runTestsPF l. 5804 y 6036) |
| `pfPrepararMovimiento_` | PF_Todo.gs:1165 | PF_Delta | backend/motor/movimientos/incremental.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 6034-6046 y en vivo con Node) |
| `pfMetricasTrasMover_` | PF_Todo.gs:1201 | PF_Delta | backend/motor/movimientos/incremental.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 6034-6041: Python contra Python y Node en los 35 destinos) |
| `pfAplicarMovimiento_` | PF_Todo.gs:1228 | PF_Delta | backend/motor/movimientos/aplicar.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: sin reubicar y reubicando; runTestsPF l. 5761-5767, 5933-5953 y 5996-6007; en vivo con Node; incremental == recálculo) · Decisión 2026-12-10: V-08, se implementan las dos formas (repartir de nuevo a todos y mover solo a los afectados) para compararlas (ARQUITECTURA A8) · Decisión 2026-12-14: V-24, un laboratorio en dos salas del mismo bloque se mueve con las dos salas juntas (Sesión RC2, modo aparte) · Hecho en la RC2 (2026-12-16): esta función no cambió (ya quita el bloque entero); la otra forma mueve las dos salas con `cambios.mover_juntas` |
| `pfSugerencias_` | PF_Todo.gs:1348 | PF_Delta | backend/motor/movimientos/sugerencias.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: G-09 y G-10 con ==; los 35 destinos en vivo con Node; runTestsPF l. 5790-5793, 5955 y 6263-6273) · Decisión 2026-12-14: V-07 resuelta en lo de Ignacio, la clave protegida bloquea salvo que el administrador lo confirme, con registro; los destinos bloqueados van al final, deshabilitados y con su motivo (Sesión RC2). La paridad sigue con el comportamiento antiguo · Hecho en la RC2 (2026-12-16): `sugerencias_detalladas(..., modo="v07")`, que pide la API |
| `pfCompararSugerencias_` | PF_Todo.gs:1379 | PF_Delta | backend/motor/movimientos/sugerencias.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: ordenar_v8; runTestsPF l. 6009-6012 y 6057-6063; con NaN, H8) · Decisión 2026-12-14: V-07 resuelta en lo de Ignacio, la clave protegida bloquea salvo que el administrador lo confirme, con registro; los destinos bloqueados van al final, deshabilitados y con su motivo (Sesión RC2). La paridad sigue con el comportamiento antiguo |
| `pfSugerenciaMejora_` | PF_Todo.gs:1388 | PF_Delta | backend/motor/movimientos/sugerencias.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 6013-6015) |
| `pfMejorDestino_` | PF_Todo.gs:1398 | PF_Delta | backend/motor/movimientos/sugerencias.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 5807 y 5834-5837; en vivo con Node) |
| `pfChoquesDelParalelo_` | PF_Todo.gs:1415 | PF_Delta | backend/motor/movimientos/analisis.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 5771-5776, 5806 y 5909; en vivo con Node) |
| `pfConflictosDelParalelo_` | PF_Todo.gs:1442 | PF_Delta | backend/motor/movimientos/analisis.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 5899-5908; en vivo con Node) |
| `pfChoquesPorBloque_` | PF_Todo.gs:1486 | PF_Delta | backend/motor/movimientos/analisis.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 6066-6070; en vivo con Node) |
| `pfConflictosDelBloque_` | PF_Todo.gs:1508 | PF_Delta | backend/motor/movimientos/analisis.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 6071-6079; en vivo con Node) |
| `pfBloquesDelParalelo_` | PF_Todo.gs:1535 | PF_Delta | backend/motor/movimientos/analisis.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 6276-6286; en vivo con Node, réplicas incluidas) |
| `pfPorQueReparto_` | PF_Todo.gs:1564 | PF_Delta | backend/motor/diagnosticos/reparto.py | §4.6, §4.9, §5.4 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pfCambiosDesdeFoto_` | PF_Todo.gs:1640 | PF_Delta | backend/motor/movimientos/analisis.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: runTestsPF l. 6312-6317; en vivo con Node) |
| `pfDiagnosticoReparto_` | PF_Todo.gs:1661 | PF_Delta | backend/motor/diagnosticos/reparto.py | §4.6, §4.9, §5.4 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pfCombinaciones_` | PF_Todo.gs:1722 | PF_Delta | backend/motor/diagnosticos/combinaciones.py | §4.6, §4.9, §5.4 | con paridad (Sesión 12: G-12, runTestsPF y en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pfHorasDelParalelo_` | PF_Todo.gs:1823 | PF_Delta | backend/motor/diagnosticos/horas.py | §4.6, §4.9, §5.4 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pfComparaHoras_` | PF_Todo.gs:1835 | PF_Delta | backend/motor/diagnosticos/horas.py | §4.6, §4.9, §5.4 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pfRevisarHoras_` | PF_Todo.gs:1851 | PF_Delta | backend/motor/diagnosticos/horas.py | §4.6, §4.9, §5.4 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pfTextoHoras_` | PF_Todo.gs:1871 | PF_Delta | backend/motor/diagnosticos/horas.py | §4.6, §4.9, §5.4 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pfContexto_` | PF_Todo.gs:1877 | PF_Delta | backend/motor/movimientos/estado.py | §4.6, §4.9, §5.4 | con paridad (Sesión 10: en vivo con Node (índice y ocupación)) |

## PF_Todo.gs › PF_Marcas

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfColorPorSeveridad_` | PF_Todo.gs:1910 | PF_Marcas | backend/motor/diagnosticos/comun.py | §2.2 (C) | con paridad (Sesión 12: runTestsPF; `severidad` devuelve alto/medio/bajo y `COLORES_SEVERIDAD` guarda los colores de referencia, specs/diagnosticos-exportar) |
| `pfRangoGrilla_` | PF_Todo.gs:1918 | PF_Marcas | — | §2.2 (C) | no migrar (plataforma Sheets) |
| `pfAjustarMatriz_` | PF_Todo.gs:1923 | PF_Marcas | — | §2.2 (C) | no migrar (plataforma Sheets: solo la usa `pfQuitarMarcas` para devolver colores y notas a la hoja; Sesión 12, specs/diagnosticos-exportar) |
| `pfGuardarFormatoPrevio_` | PF_Todo.gs:1937 | PF_Marcas | — | §2.2 (C) | no migrar (plataforma Sheets) |
| `pfLeerFormatoPrevio_` | PF_Todo.gs:1954 | PF_Marcas | — | §2.2 (C) | no migrar (plataforma Sheets) |
| `pfMarcarChoques` | PF_Todo.gs:1970 | PF_Marcas | — | §2.2 (C) | no migrar (plataforma Sheets) |
| `pfQuitarMarcas` | PF_Todo.gs:2094 | PF_Marcas | — | §2.2 (C) | no migrar (plataforma Sheets) |

## PF_Todo.gs › PF_Io

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfInstalar` | PF_Todo.gs:2145 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfAgregarMenu` | PF_Todo.gs:2160 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfEmpezar_` | PF_Todo.gs:2187 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: vacía PF_MEMO, memoria de una ejecución de Apps Script) |
| `pfLibro_` | PF_Todo.gs:2191 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfHojaOpcional_` | PF_Todo.gs:2197 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfOlvidarHojas_` | PF_Todo.gs:2204 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: plataforma Sheets, hojas memorizadas) |
| `pfNombreHojaAsignaturas_` | PF_Todo.gs:2209 | PF_Io | backend/app/importacion/listas.py › elegir_hoja_asignaturas | §4.2, §4.4, §4.10 | probada (Sesión 13a: regla «auto» con casos a mano, test_importacion.py; sin paridad en vivo porque lee getSheets(); specs/importacion) |
| `pfLeerParalelosCursos_` | PF_Todo.gs:2222 | PF_Io | backend/app/importacion/listas.py › leer_cursos, completar_con_cursos | §4.2, §4.4, §4.10 | probada (Sesión 13a: por encabezado «Paralelo» y en modo v09; test_importacion.py) |
| `pfListasSemestre_` | PF_Todo.gs:2244 | PF_Io | backend/app/importacion/listas.py e importar.py | §4.2, §4.4, §4.10 | probada (Sesión 13a: listas del semestre por encabezado y en modo v09, sin la caché PF_LISTAS; test_importacion.py › test_listas_del_semestre) |
| `pfSumarCursosFueraDeLista_` | PF_Todo.gs:2275 | PF_Io | backend/app/importacion/listas.py › completar_con_cursos | §4.2, §4.4, §4.10 | probada (Sesión 13a: tipo «OTRAS ESCUELAS»; los errores van al informe en vez del try/catch vacío; test_importacion.py) |
| `pfLeerHorasMallas_` | PF_Todo.gs:2307 | PF_Io | backend/app/importacion/importar.py (llama a diagnosticos.horas_de_mallas) | §4.2, §4.4, §4.10 | probada (Sesión 13a: la parte pura, pfHorasDeMallas_, ya tenía paridad) |
| `pfHorasDeMallas_` | PF_Todo.gs:2320 | PF_Io | backend/motor/diagnosticos/horas.py | §4.2, §4.4, §4.10 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pfLeerAsignaturasSemestre_` | PF_Todo.gs:2338 | PF_Io | backend/app/importacion/listas.py › leer_asignaturas | §4.2, §4.4, §4.10 | probada (Sesión 13a: por encabezado en vez de por letra, specs/importacion pregunta P1; test_importacion.py) |
| `pfLeerConfig_` | PF_Todo.gs:2367 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfGuardarConfig` | PF_Todo.gs:2404 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfHoja_` | PF_Todo.gs:2416 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: plataforma Sheets; la hoja obligatoria que falta es un error del informe, hoja_faltante) |
| `pfHashFilas_` | PF_Todo.gs:2444 | PF_Io | backend/motor/vigencia.py | §4.2, §4.4, §4.10 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfHuellaParalelos_` | PF_Todo.gs:2462 | PF_Io | backend/motor/vigencia.py | §4.2, §4.4, §4.10 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfHuellaConfigFoto_` | PF_Todo.gs:2472 | PF_Io | backend/motor/vigencia.py | §4.2, §4.4, §4.10 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfClaveHuellaPrediccion_` | PF_Todo.gs:2484 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 9 [PROP]: clave de CacheService) |
| `pfLeerPrediccion_` | PF_Todo.gs:2488 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfHuellaPrediccion_` | PF_Todo.gs:2495 | PF_Io | backend/app/escenarios/servicio.py | §4.2, §4.4, §4.10 | probada (Sesión 13b: `hash_filas` sobre `matriz_prediccion`, guardada en el origen de la fotografía; sin la caché. La revisa `Escenario.vigencia`, Sesión 13b2) |
| `pfCompararOrigen_` | PF_Todo.gs:2508 | PF_Io | backend/motor/vigencia.py | §4.2, §4.4, §4.10 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfLeerMetaFotografia_` | PF_Todo.gs:2520 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfOlvidarMeta_` | PF_Todo.gs:2536 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 9 [PROP]: vacía PF_MEMO, caché de Sheets) |
| `pfRevisarFotografia_` | PF_Todo.gs:2541 | PF_Io | backend/motor/vigencia.py (decisión) + backend/app/ (leer la meta, Sesión 13) | §4.2, §4.4, §4.10 | con paridad (Sesión 9 [PROP]: revisar_fotografia recibe la meta leída y la huella de PREDICCION; en Node se sustituyen pfLeerMetaFotografia_ y pfHuellaPrediccion_) |
| `pfSugerenciaReplicas_` | PF_Todo.gs:2561 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (equipo, 2026-12-15, SPEC fotografia 2: R sale de la predicción) · Decisión 2026-12-10: V-11, R se toma automáticamente de la predicción; se sigue portando por paridad, pero la interfaz no pide R · Decisión 2026-12-14: V-11 y V-04, no hay celda que guarde R: la app guarda R junto con la predicción que genera, y la hoja PREDICCION no se importa |
| `pfPreguntarRegeneracionUi_` | PF_Todo.gs:2588 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfFijarMejoraLocal_` | PF_Todo.gs:2603 | PF_Io | backend/app/escenarios/servicio.py | §4.2, §4.4, §4.10 | probada (Sesión 13b: `PATCH /escenarios/{id}/configuracion`; regenera la fotografía) |
| `pfChoquesPrincipales_` | PF_Todo.gs:2617 | PF_Io | backend/motor/resumen/choques.py | §4.2, §4.4, §4.10 | con paridad (Sesión 8 [PROP]: se adelanta de diagnosticos.py porque solo la usa pfArmarResumen_ y forma choquesTop de G-06/G-07; runTestsPF l. 6168-6179; 4 fotografías × 8 límites en vivo con Node: «|» en el paralelo, emoji, bloques NaN/decimales/fuera de rango, dos de servicio, más de 10 pares) |
| `pfArmarResumen_` | PF_Todo.gs:2669 | PF_Io | backend/motor/resumen/cifras.py | §4.2, §4.4, §4.10 | con paridad (Sesión 8: G-06 y G-07 de punta a punta con ==, runTestsPF l. 6154-6160, 6180-6185 y 6258; 8 valores de R × 96 combinaciones de ocupación, estado, fotografía y límite en vivo con Node, JSON con orden; σ NaN mezclada fijada en V8 14.6, H8) |
| `pfFilasResumen_` | PF_Todo.gs:2706 | PF_Io | backend/motor/resumen/texto.py | §4.2, §4.4, §4.10 | con paridad (Sesión 8 [PROP]: al motor para exportar el resumen, V-16; letra por letra con Node) |
| `pfDistribucionTexto_` | PF_Todo.gs:2717 | PF_Io | backend/motor/resumen/texto.py | §4.2, §4.4, §4.10 | con paridad (Sesión 8 [PROP]: runTestsPF l. 6161-6162; letra por letra con Node) |
| `pfBloquesTexto_` | PF_Todo.gs:2721 | PF_Io | backend/motor/resumen/texto.py | §4.2, §4.4, §4.10 | con paridad (Sesión 8 [PROP]: runTestsPF l. 6172-6175; letra por letra con Node) |
| `pfTextoResumen_` | PF_Todo.gs:2726 | PF_Io | backend/motor/resumen/texto.py | §4.2, §4.4, §4.10 | con paridad (Sesión 8 [PROP]: texto para exportar el resumen, V-16; runTestsPF l. 6163-6164 y 6186; letra por letra con Node) |
| `pfEscaparHtml_` | PF_Todo.gs:2744 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 8 [PROP]: Angular escapa por defecto) |
| `pfHtmlResumen_` | PF_Todo.gs:2750 | PF_Io | frontend/ (pantalla del resumen) | §4.2, §4.4, §4.10 | pendiente (UI) (Sesión 8 [PROP]: diálogo de Sheets hecho con cadenas de HTML; Angular dibuja las tablas con las cifras de armar_resumen, sin innerHTML. Su aserto, runTestsPF l. 6165-6167, no se porta) |
| `pfMostrarResumenUi_` | PF_Todo.gs:2799 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfVerResumen` | PF_Todo.gs:2810 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfResumenDeContexto_` | PF_Todo.gs:2821 | PF_Io | backend/app/escenarios/servicio.py | §4.2, §4.4, §4.10 | probada (Sesión 13b: G-06 y G-07 por HTTP; sin la caché de Sheets) |
| `pfResumenTrasMovimiento_` | PF_Todo.gs:2836 | PF_Io | backend/motor/movimientos/aplicar.py | §4.2, §4.4, §4.10 | con paridad (Sesión 10 [PROP]: entra con pfAplicarMovimiento_; runTestsPF l. 6245-6256 y en vivo con Node) |
| `pfVistaPrevia` | PF_Todo.gs:2854 | PF_Io | backend/app/escenarios/consultas.py | §4.2, §4.4, §4.10 | probada (Sesión 13b2: `POST /escenarios/{id}/simular` con `forma: "afectados"`; igual a la sugerencia del mismo destino. Valida también el destino, specs/escenario-consultas) |
| `pfResumenFotografia` | PF_Todo.gs:2872 | PF_Io | backend/app/escenarios/servicio.py | §4.2, §4.4, §4.10 | probada (Sesión 13b: `GET /escenarios/{id}/fotografia`, G-06 y G-07 por HTTP) |
| `pfTextoModo_` | PF_Todo.gs:2884 | PF_Io | backend/motor/resumen/texto.py | §4.2, §4.4, §4.10 | con paridad (Sesión 8 [PROP]: línea de modo para la respuesta de regenerar, Sesión 13; runTestsPF l. 6151; letra por letra con Node) |
| `pfPreguntarReplicasUi_` | PF_Todo.gs:2895 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfRegenerarFotografia_` | PF_Todo.gs:2917 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfPintarExcluidas_` | PF_Todo.gs:3025 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfNotaExcluida_` | PF_Todo.gs:3076 | PF_Io | backend/motor/catalogo/filtro.py | §4.2, §4.4, §4.10 | con paridad (Sesión 13b2: en vivo con Node y runTestsPF l. 6139; mensaje de `paralelo_excluido`) |
| `pfDemandaSinParalelo_` | PF_Todo.gs:3090 | PF_Io | backend/motor/catalogo/filtro.py | §4.2, §4.4, §4.10 | con paridad (Sesión 13b2: en vivo con Node y runTestsPF l. 6109-6110 y 6132-6134) |
| `pfTextoFiltroAsignaturas_` | PF_Todo.gs:3121 | PF_Io | backend/motor/catalogo/filtro.py | §4.2, §4.4, §4.10 | con paridad (Sesión 13b2: `datos_filtro_asignaturas` entrega los datos y no el texto (equipo, 2026-12-15); la prueba arma el texto con ellos y es el del original) |
| `pfNumeroColumna_` | PF_Todo.gs:3169 | PF_Io | backend/motor/catalogo/grilla.py | §4.2, §4.4, §4.10 | con paridad (Sesión 12: en vivo con Node; la usa `columnas_resumen`, specs/diagnosticos-exportar) |
| `pfEstimacionesPorFila_` | PF_Todo.gs:3182 | PF_Io | backend/motor/fotografia/estimacion.py | §4.2, §4.4, §4.10 | con paridad (Sesión 7: runTestsPF l. 6083-6086 y 15 casos en vivo con Node: prototipo, orden UTF-16, R 0/"20"/null/NaN) · Decisión 2026-12-10: V-22, la columna Est. no es necesaria; la app calcula la estimación por su cuenta |
| `pfTramos_` | PF_Todo.gs:3204 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: agrupa escrituras en la hoja; solo la usan pfEscribirEstimacion_ y pfRestaurarEstimacion, V-22) |
| `pfLeerRespaldoEstimacion_` | PF_Todo.gs:3222 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfGuardarRespaldoEstimacion_` | PF_Todo.gs:3237 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfFormulaOriginal_` | PF_Todo.gs:3254 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: respaldo _EstimacionOriginal de la hoja, V-22) |
| `pfEscribirEstimacion_` | PF_Todo.gs:3266 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfResumenEstimacion_` | PF_Todo.gs:3316 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 8 [PROP]: frase sobre la columna Est. de la hoja) · Decisión 2026-12-10: V-22, la columna Est. no es necesaria; la app calcula la estimación por su cuenta |
| `pfRestaurarEstimacion` | PF_Todo.gs:3323 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfRegenerarFotografia` | PF_Todo.gs:3344 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 7 [PROP]: menú de Sheets; lo reemplaza `POST /escenarios/{id}/fotografia`, Sesión 13c; su mensaje es del resumen, Sesión 8) |
| `pfFijarReplicas_` | PF_Todo.gs:3371 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfDatosRegenerar` | PF_Todo.gs:3383 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: V-11, la interfaz no pide R; usarBusquedaLocal es configuración del escenario, 13b) |
| `pfListaProfesores` | PF_Todo.gs:3390 | PF_Io | backend/app/escenarios/vistas.py | §4.2, §4.4, §4.10 | probada (Sesión 13b2: `profesores` de `GET /escenarios/{id}`) |
| `pfFilaDeCurso_` | PF_Todo.gs:3401 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: busca la fila de CursosYProfes para escribir; la importación indexa por paralelo) |
| `pfAsignarProfesor` | PF_Todo.gs:3413 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfTextoReplicas` | PF_Todo.gs:3450 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 7 [PROP]: panel de Sheets; con V-11 la interfaz no pide R) |
| `pfCambiarReplicas` | PF_Todo.gs:3456 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 7 [PROP]: panel de Sheets; con V-11 la interfaz no cambia R) · Decisión 2026-12-10: V-11, R se toma automáticamente de la predicción; se sigue portando por paridad, pero la interfaz no pide R · Decisión 2026-12-14: V-11 y V-04, no hay celda que guarde R: la app guarda R junto con la predicción que genera, y la hoja PREDICCION no se importa |
| `pfRegenerarDesdePanel` | PF_Todo.gs:3468 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: panel de Sheets; lo reemplazan la fotografía de la 13b y el regenerar de la 13c; texto_modo y leer_replicas ya están portados) |
| `pfEscribirFotografia_` | PF_Todo.gs:3480 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfClavesFoto_` | PF_Todo.gs:3515 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: CacheService; la codificación PF1 está en fotografia/codificacion.py) |
| `pfCodificarFotografia_` | PF_Todo.gs:3522 | PF_Io | backend/motor/fotografia/codificacion.py | §4.2, §4.4, §4.10 | con paridad (Sesión 7: G-04/G-05, runTestsPF l. 6049-6052, 13 fotografías y > 46 656 paralelos en vivo con Node) |
| `pfDecodificarFotografia_` | PF_Todo.gs:3544 | PF_Io | backend/motor/fotografia/codificacion.py | §4.2, §4.4, §4.10 | con paridad (Sesión 7: runTestsPF l. 6049-6053, 48 textos malformados y 8 entradas que no son texto en vivo con Node) |
| `pfGuardarFotoCache_` | PF_Todo.gs:3565 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: CacheService; persistencia D3/V-14, 13b) |
| `pfLeerFotoCache_` | PF_Todo.gs:3580 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: CacheService) |
| `pfLeerFotografia_` | PF_Todo.gs:3595 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfHash_` | PF_Todo.gs:3617 | PF_Io | backend/motor/vigencia.py | §4.2, §4.4, §4.10 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfHuellaEstado_` | PF_Todo.gs:3628 | PF_Io | backend/motor/vigencia.py | §4.2, §4.4, §4.10 | con paridad (Sesión 9: en vivo con Node, specs/vigencia-recursos) |
| `pfMarcaFotografia_` | PF_Todo.gs:3633 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfCache_` | PF_Todo.gs:3639 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfCacheGet_` | PF_Todo.gs:3643 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: CacheService) |
| `pfCachePrecargar_` | PF_Todo.gs:3653 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: CacheService) |
| `pfCachePut_` | PF_Todo.gs:3678 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: CacheService) |
| `pfContextoVivo_` | PF_Todo.gs:3689 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfContextoDesdeHorario_` | PF_Todo.gs:3703 | PF_Io | backend/app/escenarios/consultas.py | §4.2, §4.4, §4.10 | probada (Sesión 13b2: `contexto_vigente`, con la vigencia y `avisosForma`; 409 si la fotografía no está al día. Sin la caché) |
| `pfPanelHtml_` | PF_Todo.gs:3747 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfAbrirPanel` | PF_Todo.gs:3754 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfAbrirPanelAncho` | PF_Todo.gs:3766 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfCeldaActiva_` | PF_Todo.gs:3775 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfEsHojaVista_` | PF_Todo.gs:3791 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: vistas de la planilla, GeneraHorarios y Sinópticos) |
| `pfClaveCelda_` | PF_Todo.gs:3801 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: selección de Sheets) |
| `pfBloqueDeVista_` | PF_Todo.gs:3815 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: vistas de la planilla) |
| `pfParsearVista_` | PF_Todo.gs:3831 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: vistas con fórmulas DEBUGHORARIO) |
| `pfResolverVista_` | PF_Todo.gs:3851 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfResolverCurso_` | PF_Todo.gs:3904 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfCeldaSeleccionada` | PF_Todo.gs:3938 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: plataforma Sheets) |
| `pfSalaDeColumna_` | PF_Todo.gs:3947 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: la API recibe {paralelo, bloqueDesde}, HANDOFF §9.2, no una columna de la hoja) |
| `pfClaveAnalisis_` | PF_Todo.gs:3959 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: clave de CacheService) |
| `pfAnalizarSeleccion` | PF_Todo.gs:3970 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: lee la selección de Sheets) |
| `pfAnalizarEn` | PF_Todo.gs:3982 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: punto de entrada del panel; lo reemplaza el endpoint de la 13b) |
| `pfDesdeVista_` | PF_Todo.gs:3996 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: vistas y clave de selección) |
| `pfPrecargar` | PF_Todo.gs:4006 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: llena la caché de Sheets; rendimiento V-13/D2) |
| `pfUbicarParalelo_` | PF_Todo.gs:4026 | PF_Io | backend/motor/movimientos/ubicacion.py | §4.2, §4.4, §4.10 | con paridad (Sesión 13b2: en vivo con Node y runTestsPF l. 5985-5993) |
| `pfIrAParalelo` | PF_Todo.gs:4047 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfSeleccionarCelda` | PF_Todo.gs:4069 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (plataforma Sheets) |
| `pfAnalizarEnCelda_` | PF_Todo.gs:4076 | PF_Io | — | §4.2, §4.4, §4.10 | no migrar (Sesión 13a: selección de Sheets y meta de _Fotografia; R y búsqueda local salen del escenario, V-11) |
| `pfAnalizarCelda_` | PF_Todo.gs:4105 | PF_Io | backend/app/escenarios/consultas.py | §4.2, §4.4, §4.10 | probada (Sesión 13b2: `POST /escenarios/{id}/analisis`; sin caché, celda activa ni hojas de vista) |
| `pfArmarAnalisis_` | PF_Todo.gs:4185 | PF_Io | backend/motor/diagnosticos/analisis.py | §4.2, §4.4, §4.10 | con paridad (Sesión 13b2: en vivo con Node y runTestsPF l. 6224-6243) |

## PF_Todo.gs › PF_Mover

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfIdBloqueDeFila_` | PF_Todo.gs:4314 | PF_Mover | backend/motor/cambios/grilla.py | §4.6–4.7 | con paridad (Sesión 11: runTestsPF y en vivo con Node sobre grillas inventadas, specs/cambios) |
| `pfFilaDeBloque_` | PF_Todo.gs:4322 | PF_Mover | backend/motor/cambios/grilla.py | §4.6–4.7 | con paridad (Sesión 11: runTestsPF y en vivo con Node sobre grillas inventadas, specs/cambios) |
| `pfSalas_` | PF_Todo.gs:4333 | PF_Mover | backend/motor/catalogo/salas.py (antes cambios.py; cambio decidido en la Sesión 5, ver specs/catalogo-grilla) | §4.6–4.7 | con paridad (Sesión 5: runTestsPF l. 5961, 6399-6401, 6467 y 10 grillas, comparado en vivo con Node) |
| `pfEsMarcaA3_` | PF_Todo.gs:4358 | PF_Mover | backend/motor/catalogo/salas.py (antes cambios.py; cambio decidido en la Sesión 5, ver specs/catalogo-grilla) | §4.6–4.7 | con paridad (Sesión 5: runTestsPF l. 6465 y 19 celdas, comparado en vivo con Node) |
| `pfOffsetsAMover_` | PF_Todo.gs:4364 | PF_Mover | backend/motor/cambios/grilla.py | §4.6–4.7 | con paridad (Sesión 11: runTestsPF y en vivo con Node sobre grillas inventadas, specs/cambios) |
| `pfOffsetsALimpiar_` | PF_Todo.gs:4377 | PF_Mover | backend/motor/cambios/grilla.py | §4.6–4.7 | con paridad (Sesión 11: runTestsPF y en vivo con Node sobre grillas inventadas, specs/cambios) |
| `pfSalasLibres_` | PF_Todo.gs:4387 | PF_Mover | backend/motor/cambios/grilla.py | §4.6–4.7 | con paridad (Sesión 11: G-12 parcial `salasLibres`, runTestsPF y en vivo con Node; `combinaciones` de G-12 sigue en la Sesión 12) |
| `pfValidarOrigen_` | PF_Todo.gs:4415 | PF_Mover | backend/motor/cambios/grilla.py | §4.6–4.7 | con paridad (Sesión 11: runTestsPF y en vivo con Node sobre grillas inventadas, specs/cambios) |
| `pfEstudiantesDeCelda_` | PF_Todo.gs:4426 | PF_Mover | backend/motor/cambios/grilla.py | §4.6–4.7 | con paridad (Sesión 11: runTestsPF y en vivo con Node sobre grillas inventadas, specs/cambios) |
| `pfOpcionesSala` | PF_Todo.gs:4432 | PF_Mover | backend/motor/cambios/grilla.py | §4.6–4.7 | con paridad (Sesión 11: la parte pura `opciones_sala`, en vivo con Node; leer la hoja queda en la API, Sesión 13. Revisión: la prueba en vivo no llamaba a `pfOpcionesSala`; ahora se compara con la hoja simulada en `test_cambios_revision.py`) |
| `pfIntercambiarCeldas_` | PF_Todo.gs:4454 | PF_Mover | — | §4.6–4.7 | no migrar (plataforma Sheets) |
| `pfAplicarReubicaciones_` | PF_Todo.gs:4486 | PF_Mover | — | §4.6–4.7 | no migrar (plataforma Sheets) |
| `pfEscribirColumnaFotografia_` | PF_Todo.gs:4506 | PF_Mover | — | §4.6–4.7 | no migrar (plataforma Sheets) |
| `pfMoverParalelo` | PF_Todo.gs:4517 | PF_Mover | — | §4.6–4.7 | no migrar (plataforma Sheets) · Decisión 2026-12-10: V-08, se implementan las dos formas (repartir de nuevo a todos y mover solo a los afectados) para compararlas (ARQUITECTURA A8); la lógica del panel está en `pfAplicarMovimiento_`, así que esta fila sigue sin migrar (lectura y escritura de la hoja) |

## PF_Todo.gs › PF_Nuevo

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfSiguienteNumero_` | PF_Todo.gs:4657 | PF_Nuevo | backend/motor/cambios/nuevo.py | §4.8 | con paridad (Sesión 11: runTestsPF y en vivo con Node, con números con huecos y paralelos repetidos) |
| `pfPropuestaNuevo_` | PF_Todo.gs:4681 | PF_Nuevo | backend/motor/cambios/nuevo.py | §4.8 | con paridad (Sesión 11: runTestsPF y en vivo con Node, con números con huecos y paralelos repetidos) |
| `pfParalelosSinHorario_` | PF_Todo.gs:4709 | PF_Nuevo | backend/motor/cambios/nuevo.py | §4.8 | con paridad (Sesión 11: runTestsPF y en vivo con Node, con números con huecos y paralelos repetidos) |
| `pfValoresParalelosCursos_` | PF_Todo.gs:4723 | PF_Nuevo | — | §4.8 | no migrar (plataforma Sheets) |
| `pfPropuestaParaleloNuevo` | PF_Todo.gs:4731 | PF_Nuevo | — | §4.8 | no migrar (plataforma Sheets) |
| `pfCrearParalelo` | PF_Todo.gs:4763 | PF_Nuevo | — | §4.8 | no migrar (plataforma Sheets) |

## PF_Todo.gs › PF_Congelar

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfHojaDeFormulas_` | PF_Todo.gs:4880 | PF_Congelar | — | §8 | no migrar (plataforma Sheets) |
| `pfTramosConFormula_` | PF_Todo.gs:4883 | PF_Congelar | — | §8 | no migrar (plataforma Sheets) |
| `pfRespaldoDeFormulas_` | PF_Todo.gs:4894 | PF_Congelar | — | §8 | no migrar (plataforma Sheets) |
| `pfFormulasDeRespaldo_` | PF_Todo.gs:4897 | PF_Congelar | — | §8 | no migrar (plataforma Sheets) |
| `pfEscribirPorTramos_` | PF_Todo.gs:4904 | PF_Congelar | — | §8 | no migrar (plataforma Sheets) |

## PF_Todo.gs › PF_ResumenHorarios

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfColumnasResumen_` | PF_Todo.gs:4932 | PF_ResumenHorarios | backend/motor/exportar/resumen_horarios.py | §4.11 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas, specs/diagnosticos-exportar) |
| `pfTextosResumen_` | PF_Todo.gs:4944 | PF_ResumenHorarios | backend/motor/exportar/resumen_horarios.py | §4.11 | con paridad (Sesión 12: runTestsPF y en vivo con Node sobre grillas inventadas, specs/diagnosticos-exportar) · Decisión 2026-12-10: V-16, se exporta lo útil (horarios seleccionados, resumen, ocupación de salas); no hace falta la forma completa de la planilla |
| `pfActualizarResumenHorarios` | PF_Todo.gs:4970 | PF_ResumenHorarios | — | §4.11 | no migrar (plataforma Sheets) |
| `pfAvisarResumen_` | PF_Todo.gs:5012 | PF_ResumenHorarios | — | §4.11 | no migrar (plataforma Sheets) |

## PF_Todo.gs › PF_App (servidor)

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfMotorJs_` | PF_Todo.gs:5054 | PF_App (servidor) | backend/app/ (API) | §4.10, §7.1 | pendiente |
| `pfHtmlApp_` | PF_Todo.gs:5066 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfAbrirApp` | PF_Todo.gs:5073 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfAppWeb` | PF_Todo.gs:5082 | PF_App (servidor) | backend/app/ (API) | §4.10, §7.1 | pendiente |
| `pfHuellaGrilla_` | PF_Todo.gs:5090 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (Sesión 13c2: la huella y el lock de R-GUA-02 los reemplaza la versión del escenario, A11; no hay «Guardar», A18) |
| `pfFotoGrilla_` | PF_Todo.gs:5106 | PF_App (servidor) | backend/app/ (API) | §4.10, §7.1 | pendiente |
| `pfLeerUltimaGrilla_` | PF_Todo.gs:5116 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfGuardarUltimaGrilla_` | PF_Todo.gs:5124 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfHuellaApp` | PF_Todo.gs:5133 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfProfesoresDeCursos_` | PF_Todo.gs:5144 | PF_App (servidor) | backend/app/importacion/listas.py › completar_con_cursos (profesoresCursos) | §4.10, §7.1 | probada (Sesión 13a: test_importacion.py) |
| `pfLeerDirectorio_` | PF_Todo.gs:5163 | PF_App (servidor) | backend/app/importacion/hojas.py › leer_directorio | §4.10, §7.1 | probada (Sesión 13a: una fila sin nombre se salta con aviso; test_importacion.py) |
| `pfDatosApp` | PF_Todo.gs:5182 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfAgregarClase_` | PF_Todo.gs:5239 | PF_App (servidor) | backend/motor/cambios/nuevo.py | §4.10, §7.1 | no migrar (plataforma Sheets); sus validaciones, en `validar_agregar` (Sesión 13c) |
| `pfGuardarFotografiaApp` | PF_Todo.gs:5273 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (Sesión 13c2: la fotografía ya queda guardada en el escenario con cada cambio, A11 y A18; escribía la hoja) |
| `pfCeldaDeClase_` | PF_Todo.gs:5294 | PF_App (servidor) | backend/app/ (API) | §4.10, §7.1 | pendiente |
| `pfCambiarActividad_` | PF_Todo.gs:5306 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfEliminarClase_` | PF_Todo.gs:5322 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfCambiarActividadPanel` | PF_Todo.gs:5343 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfEliminarClasePanel` | PF_Todo.gs:5353 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfExportarTablaApp` | PF_Todo.gs:5376 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) · Decisión 2026-12-10: V-16, se exporta lo útil (horarios seleccionados, resumen, ocupación de salas); no hace falta la forma completa de la planilla |
| `pfEscribirMarcasA3_` | PF_Todo.gs:5410 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfEscribirProfesores_` | PF_Todo.gs:5444 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfGuardarTodoApp` | PF_Todo.gs:5469 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (plataforma Sheets) |
| `pfGuardarCambiosApp` | PF_Todo.gs:5586 | PF_App (servidor) | — | §4.10, §7.1 | no migrar (Sesión 13c2: ruta de respaldo R-GUA-05, propia de la planilla; lo que cambió se exporta, specs/escenario-exportar) |

## PF_Todo.gs › PF_Tests

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfFixture_` | PF_Todo.gs:5648 | PF_Tests | backend/tests/ | §11 | portar como pruebas |
| `pfMatriculaFixture_` | PF_Todo.gs:5679 | PF_Tests | backend/tests/ | §11 | portar como pruebas |
| `pfAfirmar_` | PF_Todo.gs:5689 | PF_Tests | backend/tests/ | §11 | portar como pruebas |
| `runTestsPF` | PF_Todo.gs:5696 | PF_Tests | — | §11 | portar como pruebas |

## PF_App.html (cliente de la app)

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `$` | PF_App.html:224 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `R` | PF_App.html:225 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `fmt` | PF_App.html:226 | PF_App.html (cliente) | frontend/src/app/shared/pipes/cifra.pipe.ts | §4.12, §6 | portada (UI) (Sesión 16b: `\| cifra`; comparada con valores del código antiguo, comun.spec.ts) |
| `signo` | PF_App.html:227 | PF_App.html (cliente) | frontend/src/app/shared/pipes/cifra.pipe.ts | §4.12, §6 | portada (UI) (Sesión 16b: `\| cifra: 'signo'`; comparada con valores del código antiguo, comun.spec.ts. La usará la 16d) |
| `signo2` | PF_App.html:229 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `esc` | PF_App.html:230 | PF_App.html (cliente) | — | §4.12, §6 | no migrar (Sesión 16a: Angular escapa al interpolar, igual que `pfEscaparHtml_`) |
| `tono` | PF_App.html:231 | PF_App.html (cliente) | frontend/src/app/shared/utils/tono.ts | §4.12, §6 | portada (UI) (Sesión 16b: comparada con valores del código antiguo, comun.spec.ts) |
| `arrancar` | PF_App.html:240 | PF_App.html (cliente) | frontend/src/app/escenario/services/escenario.service.ts y horario/pages/horario-page/horario-page.ts | §4.12, §6 | portada (UI) (Sesión 16b: lee `GET /escenarios/{id}`; horario.spec.ts) |
| `difPlanilla` | PF_App.html:250 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `htmlListaCambios` | PF_App.html:288 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `grillaDesdeFoto` | PF_App.html:296 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `cerrarVentana` | PF_App.html:305 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI; reemplazar llamada al servidor por la API) |
| `pedirCerrar` | PF_App.html:311 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `recargar` | PF_App.html:326 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `errorGeneral` | PF_App.html:339 | PF_App.html (cliente) | frontend/src/app/importar/ (pages/importar-page/importar-page.html y services/importar.service.ts) | §4.12, §6 | portada (UI) (Sesión 16a: mensajes de falla de la pantalla de importar, como texto; importar.spec.ts) |
| `cargar` | PF_App.html:343 | PF_App.html (cliente) | frontend/src/app/horario/pages/horario-page/horario-page.ts | §4.12, §6 | pendiente (UI; Sesión 16c: el escenario y el primer semestre marcado. Faltan los cambios desde la última vez) |
| `usarFotografia` | PF_App.html:391 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `filasPrediccion` | PF_App.html:403 | PF_App.html (cliente) | backend/app/ (decodificar `D.prediccion` es transporte, Sesión 13) | §4.12, §6 | pendiente (Sesión 11: el motor recibe las filas ya decodificadas, `prediccion`) |
| `generarFotografia` | PF_App.html:418 | PF_App.html (cliente) | frontend/src/app/horario/services/cambios.service.ts | §4.12, §6 | portada (UI) (Sesión 16d: `regenerar`; el servidor la calcula y la guarda, `app/escenarios/servicio.regenerar`, Sesión 13c) |
| `guardarFotografia` | PF_App.html:453 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI; reemplazar llamada al servidor por la API) |
| `pedirRegenerar` | PF_App.html:474 | PF_App.html (cliente) | frontend/src/app/horario/pages/horario-page/horario-page.* | §4.12, §6 | portada (UI) (Sesión 16d: «Regenerar fotografía» en la franja, sin pedir réplicas, V-11) |
| `confirmarRegenerar` | PF_App.html:490 | PF_App.html (cliente) | frontend/src/app/horario/services/cambios.service.ts | §4.12, §6 | portada (UI) (Sesión 16d: `POST …/fotografia`, sin réplicas, V-11; mover.spec.ts) |
| `avisoDetalle` | PF_App.html:498 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `reconstruir` | PF_App.html:505 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI; la lógica que usan los cambios está en `cambios.contexto_de_trabajo`, Sesión 11) |
| `calcularResumen` | PF_App.html:518 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI; la lógica que usan los cambios está en `cambios.resumen_de_trabajo`, Sesión 11) |
| `armarSalas` | PF_App.html:523 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: `info_salas`, el `salasInfo` completo; pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `asignaturasConHorario` | PF_App.html:541 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `asignaturasDelSemestre` | PF_App.html:545 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `semestreDe` | PF_App.html:551 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `nombreDe` | PF_App.html:552 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `semestresDisponibles` | PF_App.html:553 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `paralelosSinHorario` | PF_App.html:559 | PF_App.html (cliente) | backend/motor/diagnosticos/horas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; en el motor se llama `paralelos_sin_clases`; no repite `pfParalelosSinHorario_`) |
| `textoParalelo` | PF_App.html:570 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `horasFaltantes` | PF_App.html:572 | PF_App.html (cliente) | backend/motor/diagnosticos/horas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; no repite `pfParalelosSinHorario_`) |
| `textoFaltantes` | PF_App.html:577 | PF_App.html (cliente) | frontend/src/app/horario/utils/agregar.ts | §4.12, §6 | portada (UI) (Sesión 16e2: `listaCandidatos`, con las horas que entrega `agregar/candidatos`) |
| `esPrestacion` | PF_App.html:581 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `totalFaltante` | PF_App.html:582 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `textoSinHorario` | PF_App.html:584 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `plegar` | PF_App.html:593 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts; no recuerda lo plegado al cambiar de pestaña, specs/interfaz-lista-detalle) |
| `tituloPlegable` | PF_App.html:595 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts; no recuerda lo plegado al cambiar de pestaña, specs/interfaz-lista-detalle) |
| `carrerasDe` | PF_App.html:604 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `carrerasDisponibles` | PF_App.html:608 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `deLasCarreras` | PF_App.html:618 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `esDeOtrasEscuelas` | PF_App.html:625 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `grupoTipo` | PF_App.html:626 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `delTipo` | PF_App.html:627 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `aplicarFiltros` | PF_App.html:628 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `alternarTipo` | PF_App.html:639 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `alternarSemestre` | PF_App.html:644 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `alternarCarrera` | PF_App.html:649 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `alternarAsignatura` | PF_App.html:654 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `codigoTabla` | PF_App.html:664 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar, 8 selecciones) |
| `carrerasTabla` | PF_App.html:668 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar, 8 selecciones) |
| `alternarCampoTabla` | PF_App.html:681 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | portada (UI) (Sesión 16g: columnas de la tabla Horarios, specs/interfaz-exportar) |
| `paralelosDeProfesoresMarcados` | PF_App.html:683 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `audienciasTabla` | PF_App.html:690 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar, 8 selecciones) |
| `alternarFuenteTabla` | PF_App.html:703 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `tablaHorarios` | PF_App.html:708 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar, 8 selecciones) · Decisión 2026-12-10: V-16, se exporta lo útil (horarios seleccionados, resumen, ocupación de salas); no hace falta la forma completa de la planilla |
| `gruposParaExportar` | PF_App.html:774 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: lo usan la tabla y la semana; pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `mostrarTablaProfesores` | PF_App.html:781 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | portada (UI) (Sesión 16g: fusionada en el diálogo «Exportar») |
| `mostrarTablaAsignaturas` | PF_App.html:782 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | portada (UI) (Sesión 16g: fusionada en el diálogo «Exportar») |
| `mostrarTabla` | PF_App.html:783 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | portada (UI) (Sesión 16g: diálogo «Exportar», specs/interfaz-exportar; sin vista previa ni «Incluye») |
| `htmlTabla` | PF_App.html:811 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `copiarTabla` | PF_App.html:820 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `tablaAPlanilla` | PF_App.html:830 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | portada (UI) (Sesión 16g: ahora baja un archivo, specs/interfaz-exportar) |
| `limpiarAsignaturas` | PF_App.html:842 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `combinacionesElegidas` | PF_App.html:845 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `verCombinacion` | PF_App.html:851 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `quitarCombinacion` | PF_App.html:860 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `htmlCombinaciones` | PF_App.html:862 | PF_App.html (cliente) | frontend/src/app/diagnosticos/components/combinaciones/ | §4.12, §6 | probada (UI; Sesión 16f, specs/interfaz-diagnosticos: sin el aviso de carreras distintas, pedido 1, ni «Ver», que es de la semana) |
| `buscarAsignatura` | PF_App.html:898 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `directorio` | PF_App.html:900 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: fusionada en `tabla_horarios`, que recibe `directorio`; la caché no se migra; pasa de interfaz al motor, specs/diagnosticos-exportar) |
| `correoDe` | PF_App.html:907 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: fusionada en `tabla_horarios`, que recibe `directorio`; la caché no se migra; pasa de interfaz al motor, specs/diagnosticos-exportar) |
| `siglasPorTipo` | PF_App.html:909 | PF_App.html (cliente) | backend/motor/diagnosticos/consultas.py | §4.12, §6 | con paridad (Sesión 13e: en vivo con Node sobre grillas inventadas, specs/consultas-interfaz; pasa de interfaz al motor, sin la caché) |
| `tipoProfesor` | PF_App.html:921 | PF_App.html (cliente) | backend/motor/diagnosticos/consultas.py | §4.12, §6 | con paridad (Sesión 13e: en vivo con Node sobre grillas inventadas con DIRECTORIO, specs/consultas-interfaz; la API lo da en `profesores[].tipo`) · y en `profesoresSinSigla[].tipo` a quien tiene clases sin sigla (Sesión 13h) |
| `marcarTipoProfesores` | PF_App.html:931 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts (`marcarTipo`) y lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16i: lista-detalle.spec.ts y profesores.spec.ts, specs/interfaz-profesores) |
| `elegirProfesor` | PF_App.html:938 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts y lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `ningunProfesor` | PF_App.html:943 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts y lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `verProfesor` | PF_App.html:945 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `estaMarcado` | PF_App.html:946 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts y lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `profesoresElegidos` | PF_App.html:947 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: lo usan la tabla y la semana; pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `siglaDe` | PF_App.html:949 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: lo usan la tabla y la semana; pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `pestana` | PF_App.html:950 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `esA3Celda` | PF_App.html:953 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `esA3` | PF_App.html:954 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `salaVisible` | PF_App.html:956 | PF_App.html (cliente) | frontend/src/app/horario/components/semana/semana.ts | §4.12, §6 | portada (UI) (Sesión 16c: lo entrega la API en `entradas[].salaVisible`; lista-detalle.spec.ts) |
| `salaParaTexto` | PF_App.html:958 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `solicitudesA3` | PF_App.html:960 | PF_App.html (cliente) | backend/motor/diagnosticos/salas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `alternarA3` | PF_App.html:965 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`alternar_a3`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: pedir o quitar A3; en la interfaz, Sesión 16e: el detalle de la clase, specs/interfaz-otras-ediciones) |
| `marcasA3Cambiadas` | PF_App.html:977 | PF_App.html (cliente) | backend/motor/cambios/guardado.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; arma el paquete de «Guardar», que la Sesión 13 lleva a la API) |
| `alternarSala` | PF_App.html:993 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts y lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `ningunaSala` | PF_App.html:994 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts y lista-lateral.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `esDeSalaMarcada` | PF_App.html:995 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: lo usan la tabla y la semana; pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `profesores` | PF_App.html:1001 | PF_App.html (cliente) | frontend/src/app/horario/utils/filtros.ts | §4.12, §6 | portada (UI) (Sesión 16c: 39 000 comparaciones con el código antiguo en Node; lista-detalle.spec.ts) |
| `esDelProfesor` | PF_App.html:1017 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: fusionada en `clases_visibles`/`semana_como_tabla` y en el filtro de `tabla_horarios`, con `profesores_de_la_clase`; pasa de interfaz al motor, specs/diagnosticos-exportar) |
| `profesoresDeLaClase` | PF_App.html:1019 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: lo usan la tabla y la semana; pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `siglasDeLaClase` | PF_App.html:1025 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: fusionada en `clases_visibles`/`semana_como_tabla`; pasa de interfaz al motor, specs/diagnosticos-exportar) |
| `pintarTodo` | PF_App.html:1030 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `pintarCifras` | PF_App.html:1032 | PF_App.html (cliente) | frontend/src/app/horario/components/barra-cifras/barra-cifras.* | §4.12, §6 | pendiente (UI; Sesión 16b: las cifras. Faltan las diferencias con cambios pendientes, 16d, y los botones, 16d y 16g) |
| `pintarLateral` | PF_App.html:1055 | PF_App.html (cliente) | frontend/src/app/horario/components/lista-lateral/lista-lateral.* | §4.12, §6 | pendiente (UI; Sesión 16c: las tres pestañas. Los paralelos sin horario y los que les faltan horas: Sesión 16e2, en «Horas que faltan» del panel de diagnóstico (`components/panel-diagnostico/`). Faltan la tabla, 16g; y Génesis y planta o agregados, pedidos 1 y 2 a la 13c) |
| `choquesDeMalla` | PF_App.html:1190 | PF_App.html (cliente) | backend/motor/diagnosticos/malla.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; `textoChoqueMalla` sin HTML) |
| `fueraDePlanilla` | PF_App.html:1213 | PF_App.html (cliente) | backend/motor/diagnosticos/fuera.py | §4.12, §6 | con paridad (Sesión 12: modo "antiguo" en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; modo "v21" aparte) · Decisión 2026-12-10: V-21, «RESERVADO …» se muestra como bloqueo de sala, no como excluida · Decisión 2026-12-14: V-21, bloquea todo texto que empiece por «RESERV», sin importar mayúsculas; sale como «Reservada» en la ocupación exportada y se puede borrar en lote (hecho en la Sesión RC4, modo "v21", specs/reservas-bloqueo) |
| `tipoFuera` | PF_App.html:1223 | PF_App.html (cliente) | backend/motor/diagnosticos/fuera.py | §4.12, §6 | con paridad (Sesión 12: modo "antiguo" en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; modo "v21" aparte) · Decisión 2026-12-10: V-21, «RESERVADO …» se muestra como bloqueo de sala, no como excluida · Decisión 2026-12-14: V-21, bloquea todo texto que empiece por «RESERV», sin importar mayúsculas; sale como «Reservada» en la ocupación exportada y se puede borrar en lote (hecho en la Sesión RC4, modo "v21", specs/reservas-bloqueo) |
| `htmlFueraDePlanilla` | PF_App.html:1228 | PF_App.html (cliente) | frontend/src/app/diagnosticos/components/fuera/ | §4.12, §6 | probada (UI; Sesión 16f, specs/interfaz-diagnosticos; marcar y eliminar: Sesión 16f3, specs/interfaz-diagnosticos-edicion) |
| `alternarFuera` | PF_App.html:1252 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion: una casilla por grupo y por reserva) |
| `marcarFuera` | PF_App.html:1253 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion: «Marcar todos» por tipo y para las reservas) |
| `eliminarFuera` | PF_App.html:1259 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`eliminar_fuera` y `eliminar_varios`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: cambio `eliminarVarios`; `eliminar_varios` recibe los grupos de cualquier modo; el panel sigue pendiente (UI)) · V-21: las reservas se borran con `eliminar_reservas` (Sesión RC4, specs/reservas-bloqueo) · el panel: probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion, un solo `eliminarVarios` con fuera y reservas) |
| `choquesDeMallaTodos` | PF_App.html:1280 | PF_App.html (cliente) | backend/motor/diagnosticos/malla.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; `textoChoqueMalla` sin HTML) |
| `htmlChoquesDeMalla` | PF_App.html:1293 | PF_App.html (cliente) | frontend/src/app/diagnosticos/components/choques-malla/ | §4.12, §6 | probada (UI; Sesión 16f, specs/interfaz-diagnosticos, con `textoChoqueMalla` de la API) |
| `textoChoqueMalla` | PF_App.html:1325 | PF_App.html (cliente) | backend/motor/diagnosticos/malla.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; `textoChoqueMalla` sin HTML) |
| `chocanEntre` | PF_App.html:1347 | PF_App.html (cliente) | backend/motor/diagnosticos/malla.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; `textoChoqueMalla` sin HTML) |
| `descripcionVista` | PF_App.html:1355 | PF_App.html (cliente) | frontend/src/app/horario/pages/horario-page/horario-page.ts | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `alumnosConClase` | PF_App.html:1373 | PF_App.html (cliente) | backend/motor/diagnosticos/consultas.py | §4.12, §6 | con paridad (Sesión 13e: en vivo con Node, specs/consultas-interfaz; sin la caché y en alumnos simulados: la interfaz divide por R; `GET …/alumnos-con-clase`) |
| `clasesVisibles` | PF_App.html:1392 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: lo usan la tabla y la semana; pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `semanaComoTabla` | PF_App.html:1404 | PF_App.html (cliente) | backend/motor/exportar/tablas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar, 8 selecciones) · Decisión 2026-12-10: V-16, se exporta lo útil (horarios seleccionados, resumen, ocupación de salas); no hace falta la forma completa de la planilla |
| `copiarSemana` | PF_App.html:1419 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `semanaAPlanilla` | PF_App.html:1436 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI; reemplazar llamada al servidor por la API) |
| `pintarGrilla` | PF_App.html:1446 | PF_App.html (cliente) | frontend/src/app/horario/components/semana/semana.* | §4.12, §6 | pendiente (UI; Sesión 16c: filtros, clics, choques, malla, A3 y clave protegida. Faltan los bloques rayados, pedido 3 a la 13c; Génesis libres, «Alumnos con clase», la combinación y A3 pedida dos veces, 16f. Sesión 16d: el modo mover. Sesión 16d2: las clases con alumnos en común, en toda la semana, con `GET …/alumnos-en-comun`. Sesión 16e2: el modo asignar, con «Sin estimar» si la API no estima) |
| `elegirClase` | PF_App.html:1622 | PF_App.html (cliente) | frontend/src/app/horario/pages/horario-page/horario-page.ts | §4.12, §6 | portada (UI) (Sesión 16c: abre el detalle. Sesión 16d: de ahí se pasa a mover, con un botón. Sesión 13e2: el cálculo de `mov.comunes` está en `backend/motor/movimientos/consultas.py › alumnos_en_comun`, con paridad en vivo, y en `GET …/alumnos-en-comun`) |
| `lineaReubicacion` | PF_App.html:1666 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI; Sesión 16d: los reubicados de «solo a los afectados». Falta «sin eso», que `/simular` no entrega) |
| `etiquetaConflicto` | PF_App.html:1675 | PF_App.html (cliente) | frontend/src/app/horario/components/mover/destino/ | §4.12, §6 | portada (UI) (Sesión 16d: por el `codigo` de la API, no por el texto) |
| `iniciarAsignacion` | PF_App.html:1687 | PF_App.html (cliente) | frontend/src/app/horario/services/agregar.service.ts | §4.12, §6 | portada (UI) (Sesión 16e2: entrar: una sola estimación, el tipo con [PROP 1] de specs/interfaz-agregar) |
| `estimarAgregar` | PF_App.html:1703 | PF_App.html (cliente) | backend/motor/cambios/simulacion.py | §4.12, §6 | con paridad (Sesión 11: en vivo con Node, varias semillas y el escenario B) · Sesión 13e2: `GET …/agregar/estimacion`, todos los bloques en un pedido |
| `terminarAsignacion` | PF_App.html:1712 | PF_App.html (cliente) | frontend/src/app/horario/services/agregar.service.ts | §4.12, §6 | portada (UI) (Sesión 16e2: cerrar; Esc y Cancelar en la página) |
| `profesoresAsig` | PF_App.html:1717 | PF_App.html (cliente) | backend/motor/diagnosticos/profesores.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) · la API los da en `agregar/estimacion › profesorDeLaClase` (Sesión 13h, specs/pedidos-pantallas) |
| `conflictosProfesorAsig` | PF_App.html:1726 | PF_App.html (cliente) | backend/motor/diagnosticos/profesores.py | §4.12, §6 | con paridad (Sesión 12: modo "antiguo" en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; modo "v07" aparte) · Decisión 2026-12-10: V-07 parcial, «no disponible» avisa y al aceptar se modifica la disponibilidad; un profesor con dos clases a la vez bloquea; la clave protegida sigue abierta. La paridad sigue con el comportamiento antiguo (todo blando) · Decisión 2026-12-14: V-07 resuelta en lo de Ignacio, la clave protegida bloquea salvo que el administrador lo confirme, con registro; los destinos bloqueados van al final, deshabilitados y con su motivo (Sesión RC2). La paridad sigue con el comportamiento antiguo · la API los da en `agregar/estimacion › profesorDeLaClase` (Sesión 13h, specs/pedidos-pantallas) |
| `elegirTipoAsig` | PF_App.html:1738 | PF_App.html (cliente) | frontend/src/app/horario/components/agregar/panel-agregar/ | §4.12, §6 | portada (UI) (Sesión 16e2: el select de tipo; cambiarlo corta las simulaciones del anterior) |
| `grillaConClase` | PF_App.html:1741 | PF_App.html (cliente) | backend/motor/cambios/simulacion.py | §4.12, §6 | con paridad (Sesión 11: en vivo con Node, varias semillas y el escenario B) |
| `simularAgregar` | PF_App.html:1748 | PF_App.html (cliente) | backend/motor/cambios/simulacion.py | §4.12, §6 | con paridad (Sesión 11: en vivo con Node, varias semillas y el escenario B) |
| `bloquesPosiblesAsig` | PF_App.html:1757 | PF_App.html (cliente) | frontend/src/app/horario/utils/agregar.ts | §4.12, §6 | portada (UI) (Sesión 16e2: los bloques de la estimación, o todos menos los suyos si no se estima) |
| `claveAsig` | PF_App.html:1762 | PF_App.html (cliente) | frontend/src/app/horario/components/agregar/panel-agregar/ | §4.12, §6 | portada (UI) (Sesión 16e2: la caja de clave protegida; el bloque lo dice la API) |
| `tocarBloqueAsig` | PF_App.html:1763 | PF_App.html (cliente) | frontend/src/app/horario/services/agregar.service.ts | §4.12, §6 | portada (UI) (Sesión 16e2: elegir: verifica con `agregar/simular`) |
| `elegirSalaAsig` | PF_App.html:1781 | PF_App.html (cliente) | frontend/src/app/horario/components/agregar/panel-agregar/ | §4.12, §6 | portada (UI) (Sesión 16e2: las salas libres con la matrícula, de a 4; propone la primera que cabe) |
| `verificarTodosAsig` | PF_App.html:1782 | PF_App.html (cliente) | frontend/src/app/horario/services/agregar.service.ts | §4.12, §6 | portada (UI) (Sesión 16e2: de a una, la del elegido primero; Detener) |
| `agregarClase` | PF_App.html:1798 | PF_App.html (cliente) | backend/motor/cambios/pendientes.py (`agregar_clase`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11: la lógica, en vivo con Node: paralelo existente y nuevo con su cambio `foto`; el panel sigue pendiente (UI)) |
| `soltarClase` | PF_App.html:1836 | PF_App.html (cliente) | frontend/src/app/horario/services/mover.service.ts | §4.12, §6 | portada (UI) (Sesión 16d: `cerrar`) |
| `tocarBloque` | PF_App.html:1838 | PF_App.html (cliente) | frontend/src/app/horario/services/mover.service.ts | §4.12, §6 | portada (UI) (Sesión 16d: `elegir`; las salas de un bloque, Sesión 16c2) |
| `elegirSala` | PF_App.html:1860 | PF_App.html (cliente) | frontend/src/app/horario/components/mover/panel-mover/ | §4.12, §6 | portada (UI) (Sesión 16d: la lista de salas libres. Sesión 16d2: con la matrícula, propone la misma o la primera que cabe con capacidad conocida, [PROP] 4 de specs/interfaz-mover-consultas) |
| `moverEnGrilla` | PF_App.html:1867 | PF_App.html (cliente) | backend/motor/cambios/mover.py | §4.12, §6 | con paridad (Sesión 11: G-11 y en vivo con Node: 35 destinos × salas, con réplica, A3 y destino ocupado; no muta) · RC2 (2026-12-16): `mover_juntas` la aplica a cada clase del laboratorio (V-24, modo `"v07"`) |
| `simularCompleto` | PF_App.html:1890 | PF_App.html (cliente) | backend/motor/cambios/simulacion.py | §4.12, §6 | con paridad (Sesión 11: G-11 con `==` y en vivo con Node, con y sin mejora local) |
| `repartirDeNuevo` | PF_App.html:1907 | PF_App.html (cliente) | backend/motor/cambios/simulacion.py | §4.12, §6 | con paridad (Sesión 11: en vivo con Node; igual a la simulación completa sobre la misma grilla) · Decisión 2026-12-10: V-08, se implementan las dos formas (repartir de nuevo a todos y mover solo a los afectados) para compararlas (ARQUITECTURA A8) · Decisión 2026-12-14: V-24, un laboratorio en dos salas del mismo bloque se mueve con las dos salas juntas (Sesión RC2, modo aparte) |
| `simulacionActual` | PF_App.html:1920 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `simularDestino` | PF_App.html:1929 | PF_App.html (cliente) | backend/motor/cambios/simulacion.py | §4.12, §6 | con paridad (Sesión 11: en vivo con Node, varias semillas y el escenario B) · RC2 (2026-12-16): con `clases=` mueve todas las del bloque (V-24); sin él, el modo antiguo |
| `lineaDesbalance` | PF_App.html:1948 | PF_App.html (cliente) | frontend/src/app/horario/components/mover/panel-mover/ | §4.12, §6 | portada (UI) (Sesión 16d: en la tabla de antes y después) |
| `verificarDestino` | PF_App.html:1955 | PF_App.html (cliente) | frontend/src/app/horario/services/mover.service.ts | §4.12, §6 | portada (UI) (Sesión 16d: pide `POST …/simular`; mover.spec.ts) |
| `verificarTodos` | PF_App.html:1973 | PF_App.html (cliente) | frontend/src/app/horario/services/mover.service.ts | §4.12, §6 | portada (UI) (Sesión 16d: de a uno, con «Detener»; mover.spec.ts) |
| `aplicarMovimiento` | PF_App.html:1992 | PF_App.html (cliente) | backend/motor/cambios/pendientes.py (`mover_clase`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11: la lógica, en vivo con Node en cadenas de movimientos y deshacer; el panel, portado en la Sesión 16d, `horario/components/mover/`) · RC2 (2026-12-16): `mover_clase(..., modo="v07")` valida, bloquea y registra la excepción (V-07, V-24) |
| `aplicarCambioSala` | PF_App.html:2024 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`aplicar_cambio_sala`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: cambio de sala en el mismo bloque, también desde las sugerencias de distribución y de salas propias; el panel sigue pendiente (UI)) · desde Diagnósticos (salas propias y distribución): probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion) |
| `cambiarSala` | PF_App.html:2038 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`cambiar_sala`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: con la sala de `salas_mismo_bloque`; en la interfaz, Sesión 16e: el detalle de la clase, specs/interfaz-otras-ediciones) |
| `prioridadAct` | PF_App.html:2052 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `sugerenciasSalasPropias` | PF_App.html:2060 | PF_App.html (cliente) | backend/motor/diagnosticos/salas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `conflictosDeProfesores` | PF_App.html:2095 | PF_App.html (cliente) | backend/motor/diagnosticos/profesores.py | §4.12, §6 | con paridad (Sesión 12: modo "antiguo" en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; modo "v07" aparte) · Decisión 2026-12-10: V-07 parcial, «no disponible» avisa y al aceptar se modifica la disponibilidad; un profesor con dos clases a la vez bloquea; la clave protegida sigue abierta. La paridad sigue con el comportamiento antiguo (todo blando) · Decisión 2026-12-14: V-07 resuelta en lo de Ignacio, la clave protegida bloquea salvo que el administrador lo confirme, con registro; los destinos bloqueados van al final, deshabilitados y con su motivo (Sesión RC2). La paridad sigue con el comportamiento antiguo |
| `corregirTipo` | PF_App.html:2119 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion: no edita, abre la clase en el horario, y eso ya lo hace el paralelo subrayado; cambiar el tipo en el detalle es de la 16e) |
| `htmlSalaA3` | PF_App.html:2124 | PF_App.html (cliente) | frontend/src/app/diagnosticos/components/salas/ | §4.12, §6 | probada (UI; Sesión 16f, specs/interfaz-diagnosticos) |
| `htmlConflictosProfesores` | PF_App.html:2135 | PF_App.html (cliente) | frontend/src/app/diagnosticos/components/profesores/ y frontend/src/app/horario/components/panel-diagnostico/ | §4.12, §6 | probada (UI; Sesión 16c2: «no disponible» en el panel; Sesión 16f: todo en la pantalla Diagnósticos, sin «¿otro tipo?», pedido 2) |
| `clasesMoviblesDeSala` | PF_App.html:2167 | PF_App.html (cliente) | backend/motor/diagnosticos/salas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `grupoSala` | PF_App.html:2177 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `sobra` | PF_App.html:2178 | PF_App.html (cliente) | backend/motor/diagnosticos/comun.py | §4.12, §6 | con paridad (Sesión 12: ayudante de los diagnósticos, pasa de interfaz al motor; en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `sugerenciasDistribucion` | PF_App.html:2184 | PF_App.html (cliente) | backend/motor/diagnosticos/salas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `sobrecupoTotal` | PF_App.html:2233 | PF_App.html (cliente) | backend/motor/diagnosticos/salas.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar) |
| `htmlDistribucion` | PF_App.html:2242 | PF_App.html (cliente) | frontend/src/app/diagnosticos/components/salas/ | §4.12, §6 | probada (UI; Sesión 16f, specs/interfaz-diagnosticos; «Aplicar»: Sesión 16f3, specs/interfaz-diagnosticos-edicion; «Aplicar los n cambios» espera specs/otras-ediciones, pregunta 3) |
| `intercambiarSalas` | PF_App.html:2262 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`intercambiar_salas`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: cambio `intercambio`, contra `aplicarDistribucion`; el panel sigue pendiente (UI)) · desde Diagnósticos: probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion) |
| `aplicarOpDistribucion` | PF_App.html:2271 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion: `sala` o `intercambio` según la sugerencia) |
| `aplicarDistribucion` | PF_App.html:2275 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion: solo la primera sugerencia de cada bloque) |
| `aplicarDistribucionTodas` | PF_App.html:2282 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `htmlSalasPropias` | PF_App.html:2290 | PF_App.html (cliente) | frontend/src/app/diagnosticos/components/salas/ | §4.12, §6 | probada (UI; Sesión 16f, specs/interfaz-diagnosticos; «Cambiar a …»: Sesión 16f3, specs/interfaz-diagnosticos-edicion; «Cambiar las n» espera specs/otras-ediciones, pregunta 3) |
| `aplicarSugerenciaSala` | PF_App.html:2315 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | probada (UI; Sesión 16f3, specs/interfaz-diagnosticos-edicion) |
| `aplicarTodasSalas` | PF_App.html:2323 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `cambiarTipo` | PF_App.html:2334 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`cambiar_tipo`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: cambio `actividad`, con la réplica; en la interfaz, Sesión 16e: el detalle de la clase, specs/interfaz-otras-ediciones) |
| `eliminarClase` | PF_App.html:2358 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`eliminar_clase`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: cambio `eliminar` y, si era la última clase, `foto`; en la interfaz, Sesión 16e: el detalle de la clase, specs/interfaz-otras-ediciones) |
| `invertirProfesores` | PF_App.html:2396 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`invertir_profesores`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: cambio `profesores`; la condición del botón, `se_puede_invertir`; en la interfaz, Sesión 16e: el detalle de la clase, specs/interfaz-otras-ediciones) |
| `abrirCambioSala` | PF_App.html:2415 | PF_App.html (cliente) | backend/motor/cambios/ediciones.py (`salas_mismo_bloque`; el panel, frontend/) | §4.12, §6 | con paridad (Sesión 11b: la lógica, en vivo con Node en cadenas de ediciones y deshacer paso a paso, specs/otras-ediciones: las salas libres del bloque; en la interfaz, Sesión 16e: el detalle de la clase, specs/interfaz-otras-ediciones) |
| `deshacerUltimo` | PF_App.html:2422 | PF_App.html (cliente) | backend/motor/cambios/pendientes.py (`deshacer`; el botón, frontend/) | §4.12, §6 | con paridad (Sesión 11: en vivo con Node: cadenas, agregar y la entrada de una regeneración; no muta); el botón y Ctrl + Z, Sesión 16d |
| `cambiarReubicar` | PF_App.html:2441 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `celdasCambiadas` | PF_App.html:2444 | PF_App.html (cliente) | backend/motor/cambios/guardado.py | §4.12, §6 | con paridad (Sesión 12: en vivo con Node sobre grillas inventadas y el escenario B, specs/diagnosticos-exportar; arma el paquete de «Guardar», que la Sesión 13 lleva a la API) |
| `guardarIgual` | PF_App.html:2456 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `guardar` | PF_App.html:2457 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | portada (UI) (Sesión 16g: la reemplaza «Exportar», ARQUITECTURA A18; no vacía los cambios) |
| `guardarDeAUno` | PF_App.html:2505 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI; reemplazar llamada al servidor por la API) |
| `actualizarResumenHorarios` | PF_App.html:2539 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI; reemplazar llamada al servidor por la API) |
| `alertaDetalle` | PF_App.html:2551 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `pintarDetalle` | PF_App.html:2556 | PF_App.html (cliente) | frontend/src/app/horario/components/detalle-clase/detalle-clase.* | §4.12, §6 | pendiente (UI; Sesión 16c: una clase, solo lectura. Sesión 16c2: sin clase elegida y salas del bloque. Sesión 16d: mover. Faltan los otros modos, 16e y 16f) |
| `alternarDer` | PF_App.html:2565 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `plegarSecciones` | PF_App.html:2567 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `pintarDetalleResumen` | PF_App.html:2584 | PF_App.html (cliente) | frontend/src/app/horario/components/panel-diagnostico/panel-diagnostico.* | §4.12, §6 | pendiente (UI; Sesión 16c2: choques, sobrecupo, profesor no disponible, clave protegida y horas. Falta el resto, 16f. Sesión 16c4: todos los pares, el sobrecupo por clase y «sin datos» con `hayDatos`) |
| `primerBloque` | PF_App.html:2628 | PF_App.html (cliente) | frontend/src/app/horario/pages/horario-page/horario-page.ts | §4.12, §6 | portada (UI) |
| `enlaceClase` | PF_App.html:2629 | PF_App.html (cliente) | frontend/src/app/horario/components/detalle-clase/detalle-clase.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `irAClase` | PF_App.html:2633 | PF_App.html (cliente) | frontend/src/app/horario/pages/horario-page/horario-page.ts | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts) |
| `pintarDetalleAsig` | PF_App.html:2639 | PF_App.html (cliente) | frontend/src/app/horario/components/agregar/panel-agregar/ | §4.12, §6 | portada (UI) (Sesión 16e2: la vista previa con la tabla de la API; sin profesor, pedido 1 de specs/interfaz-agregar) |
| `pintarDetalleBloque` | PF_App.html:2679 | PF_App.html (cliente) | frontend/src/app/horario/components/salas-bloque/salas-bloque.* | §4.12, §6 | pendiente (UI; Sesión 16c2: modo Normal. Faltan las salas Génesis libres y los choques de malla del bloque. Sesión 16c4: Génesis, Est. y réplicas) |
| `pintarDetalleClase` | PF_App.html:2705 | PF_App.html (cliente) | frontend/src/app/horario/components/detalle-clase/detalle-clase.* | §4.12, §6 | pendiente (UI; Sesión 16c: lo que entrega `POST …/analisis`, de solo lectura. Faltan los choques de malla de la clase, 16f; y las ediciones, 16e. Sesión 16d: los destinos, en `components/mover/`. Sesión 16c4: Est., sala Génesis, tipo del profesor y bloques donde no puede; el análisis, sin destinos) |
| `htmlReparto` | PF_App.html:2820 | PF_App.html (cliente) | frontend/src/app/horario/components/detalle-clase/detalle-clase.* | §4.12, §6 | portada (UI) (Sesión 16c: lista-detalle.spec.ts. «Les chocaría», en alumnos y no en %) |
| `htmlVerificacion` | PF_App.html:2851 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |
| `tablaComparacion` | PF_App.html:2864 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | §4.12, §6 | pendiente (UI) |

## Otros archivos

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `recalcularPrediccion` | Prediccion.gs:100 | Prediccion.gs | — | §2.2 (D), §12 | no migrar (menú y aviso de Sheets; la app llama a la predicción desde la API, 13b/16h) |
| `ejecutarPrediccion_` | Prediccion.gs:105 | Prediccion.gs | backend/motor/prediccion/salida.py y textos.py | §2.2 (D), §12 | con paridad (Sesión 14b: `generar_prediccion`, con el bucle de réplicas, los ingresos en max_real, el texto y la línea del Logger; G-18 y G-19 de punta a punta hasta la fotografía, specs/prediccion-salida. El lock y los toast no se migran: la API, 13b) · Decisión 2026-12-10: V-20 parcial, `OPT_4CR_0…2` = optativos faltantes, que se obtienen del porcentaje de avance y de la cantidad de optativos por carrera (por lo general 4); faltan las preguntas de V-20 · Decisión 2026-12-14: V-04, la predicción la genera siempre la app y la hoja PREDICCION no se importa; V-20, la columna P es el porcentaje de avance, el sufijo es la cantidad de optativos que faltan y en la simulación sí aparecen. Falta revisar en este código por qué el máximo es `_2` y qué significa `_0` (Sesión 14a) · Sesión 14a: el cuerpo de una réplica quedó con paridad como prediccion.simular_replica (G-16, G-17); el bucle de N réplicas, el texto del resumen y la entrega con R quedan para la 14b. V-20 confirmado en el código: el sufijo es un índice (specs/prediccion, pregunta 1) |
| `leerMallas_` | Prediccion.gs:199 | Prediccion.gs | backend/motor/prediccion/lectura.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion; recibe las filas de MALLAS) |
| `leerAlumnos_` | Prediccion.gs:302 | Prediccion.gs | backend/motor/prediccion/lectura.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion; recibe las filas de ALUMNOS) |
| `carreraDe_` | Prediccion.gs:337 | Prediccion.gs | backend/motor/prediccion/lectura.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion; NFD y el «.» de JS) |
| `simularAlumno_` | Prediccion.gs:350 | Prediccion.gs | backend/motor/prediccion/simulacion.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion; el nivel queda guardado en el alumno, como el original) |
| `simularIngreso_` | Prediccion.gs:450 | Prediccion.gs | backend/motor/prediccion/simulacion.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion) |
| `cursandoEnMalla_` | Prediccion.gs:476 | Prediccion.gs | backend/motor/prediccion/simulacion.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion) |
| `contarMaxReal_` | Prediccion.gs:494 | Prediccion.gs | backend/motor/prediccion/simulacion.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion. Sumar los ingresos a max_real es de ejecutarPrediccion_, 14b) |
| `cargarParametrosGuardados_` | Prediccion.gs:519 | Prediccion.gs | backend/motor/prediccion/parametros.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion; recibe lo que da JSON.parse y devuelve un dict nuevo, sin estado global) |
| `escribirAsignaciones_` | Prediccion.gs:534 | Prediccion.gs | backend/motor/prediccion/salida.py | §2.2 (D), §12 | con paridad (Sesión 14b: `filas_asignaciones`, G-18 y G-19; `matriz_prediccion` arma la entrada de la fotografía) · Antes: pendiente (Sesión 14b: A:B como lista de filas con correlativo y siglas, lo que consume la fotografía) |
| `escribirResumen_` | Prediccion.gs:545 | Prediccion.gs | backend/motor/prediccion/salida.py | §2.2 (D), §12 | con paridad (Sesión 14b: `resumen_matriz`, G-18 y G-19) · Antes: pendiente (Sesión 14b: totales G:K y matriz de co-ocurrencia como datos; limpiar, ocultar y bordes no se migran) |
| `dejarVisibleSoloMatriz_` | Prediccion.gs:640 | Prediccion.gs | — | §2.2 (D), §12 | no migrar (plataforma Sheets: formato de la hoja PREDICCION) |
| `mostrarTodoPrediccion` | Prediccion.gs:654 | Prediccion.gs | — | §2.2 (D), §12 | no migrar (plataforma Sheets: formato de la hoja PREDICCION) |
| `dibujarBordesSemestre_` | Prediccion.gs:664 | Prediccion.gs | — | §2.2 (D), §12 | no migrar (plataforma Sheets: formato de la hoja PREDICCION) |
| `prepararIncompatibles_` | Prediccion.gs:723 | Prediccion.gs | backend/motor/prediccion/incompatibles.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion; recibe la grilla de HorariosYSalas y devuelve Incompatibles en vez de variables globales) |
| `paresIncompatibles_` | Prediccion.gs:750 | Prediccion.gs | backend/motor/prediccion/incompatibles.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion) |
| `chocaConTomados_` | Prediccion.gs:794 | Prediccion.gs | backend/motor/prediccion/incompatibles.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion) |
| `textoIncompatibles_` | Prediccion.gs:808 | Prediccion.gs | backend/motor/prediccion/textos.py | §2.2 (D), §12 | con paridad (Sesión 14b: `texto_incompatibles`, G-20 y dentro del texto de G-18 y G-19) |
| `mulberry32_` | Prediccion.gs:839 | Prediccion.gs | backend/motor/azar.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion: idéntica a pfRandom_, se usa motor.azar.mulberry32) |
| `hoja_` | Prediccion.gs:850 | Prediccion.gs | — | §2.2 (D), §12 | no migrar (plataforma Sheets) |
| `indiceColumnas_` | Prediccion.gs:856 | Prediccion.gs | backend/motor/prediccion/lectura.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion) |
| `texto_` | Prediccion.gs:867 | Prediccion.gs | backend/motor/prediccion/lectura.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion) |
| `numero_` | Prediccion.gs:871 | Prediccion.gs | backend/motor/prediccion/lectura.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion; parseFloat de JS) |
| `lista_` | Prediccion.gs:879 | Prediccion.gs | backend/motor/prediccion/lectura.py | §2.2 (D), §12 | con paridad (Sesión 14a: G-13…G-17 sobre fixtures/prediccion-a y 60 escenarios al azar en vivo con Node, specs/prediccion) |
| `avisar_` | Prediccion.gs:883 | Prediccion.gs | — | §2.2 (D), §12 | no migrar (plataforma Sheets) |
| `abrirPrediccion` | ParametrosPrediccion.gs:9 | ParametrosPrediccion.gs | frontend/src/app/prediccion/pages/prediccion-page/prediccion-page.* y components/formulario-parametros/ | §2.2 (D), §12 | portada (UI) (Sesión 16h: la ruta `/prediccion` y el formulario de la ventana; prediccion-page.spec.ts) |
| `obtenerParametrosPrediccion` | ParametrosPrediccion.gs:15 | ParametrosPrediccion.gs | frontend/src/app/escenario/services/escenario.service.ts | §2.2 (D), §12 | portada (UI) (Sesión 16h: `leerPrediccion`, sobre `GET /escenarios/{id}/prediccion`; prediccion-page.spec.ts) |
| `obtenerValoresPorDefectoPrediccion` | ParametrosPrediccion.gs:23 | ParametrosPrediccion.gs | frontend/src/app/prediccion/ | §2.2 (D), §12 | portada (UI; Sesión 16h: el formulario. Sesión 16c4: el botón «Valores por defecto», con `parametrosPorDefecto` de la API) |
| `guardarParametrosPrediccion` | ParametrosPrediccion.gs:30 | ParametrosPrediccion.gs | backend/motor/prediccion/parametros.py (validación); guardar, API 13b | §2.2 (D), §12 | con paridad (Sesión 14b: `validar_parametros`, G-21; una lista u objeto se rechaza [PROP], specs/prediccion-salida. Guardar: `POST /escenarios/{id}/prediccion`, Sesión 13b; la ventana, de la 16h) |
| `ejecutarPrediccionDesdeVentana` | ParametrosPrediccion.gs:63 | ParametrosPrediccion.gs | frontend/src/app/prediccion/pages/prediccion-page/prediccion-page.* | §2.2 (D), §12 | portada (UI) (Sesión 16h: `EscenarioService.predecir` con `parametros`; prediccion-page.spec.ts) |
| `_pairKey_` | evaluar_fo.gs:16 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_splitPairKey_` | evaluar_fo.gs:22 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_acumularMapaDeMapasNumericos_` | evaluar_fo.gs:27 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_topBlocksSummary_` | evaluar_fo.gs:38 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_pct_` | evaluar_fo.gs:43 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_topPairs_` | evaluar_fo.gs:50 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_topPairsWithRates_` | evaluar_fo.gs:72 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_defaultConfigEvaluacion_` | evaluar_fo.gs:127 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_normalizarConfigEvaluacion_` | evaluar_fo.gs:138 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_getUIConfigOverride_` | evaluar_fo.gs:151 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_setUIConfigOverride_` | evaluar_fo.gs:169 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `mostrarConfiguracionFO_` | evaluar_fo.gs:174 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `guardarConfiguracionFO_` | evaluar_fo.gs:188 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `guardarConfiguracionFO` | evaluar_fo.gs:202 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `restaurarConfiguracionFO_` | evaluar_fo.gs:206 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_leerConfigEvaluacion_` | evaluar_fo.gs:221 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_numOrDefault_` | evaluar_fo.gs:260 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_textOrDefault_` | evaluar_fo.gs:265 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_bool01OrDefault_` | evaluar_fo.gs:270 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_asegurarPlantillaConfigEvaluacion_` | evaluar_fo.gs:288 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_calcularVentana` | evaluar_fo.gs:339 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_obtenerBloquesDeParalelo` | evaluar_fo.gs:393 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_construirCatalogoDesdeHorario_` | evaluar_fo.gs:422 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_normalizarDiaClaveADia_` | evaluar_fo.gs:480 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_normalizarMateriaACurso_` | evaluar_fo.gs:488 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_normalizarMateriaAParalelo_` | evaluar_fo.gs:513 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_buildParalelosDesdeMatricula_` | evaluar_fo.gs:540 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_buildBloquesYOcupacionDesdeParalelos_` | evaluar_fo.gs:561 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_buildCursoParalelosMap_` | evaluar_fo.gs:578 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_shuffleInPlace_` | evaluar_fo.gs:590 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_bloquesDesdeConteos_` | evaluar_fo.gs:600 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_resolverSegmentacionEstudiantes_` | evaluar_fo.gs:609 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `evaluarFuncionObjetivo` | evaluar_fo.gs:793 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente · Decisión 2026-12-10: V-12 parcial, la FO no se muestra en la app (sí los choques y las ventanas); el equipo decide si E sigue en el alcance o basta con calcularla internamente. Se aplica a las 46 funciones de `evaluar_fo.gs` (`fo.py`) · Decisión 2026-12-14: V-12, semilla fija 12345. El equipo sigue decidiendo si E está en el alcance |
| `_escribirComparativaTierDesbalance_` | evaluar_fo.gs:876 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_ejecutarCorridaEvaluacion_` | evaluar_fo.gs:924 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente· Nota de la revisión de la Sesión 6: usa `Math.pow(…, alfa)` con ALFA editable (celda I3); `metricas.pow_js` puede diferir 1 ulp de V8 con alfa distinto de 1 y 2. Al portarla, decidir si se porta el `pow` de fdlibm (`e_pow.c`) o se acepta la diferencia (SPEC metricas, «Math.pow») |
| `_calcularAnaliticasAdicionales` | evaluar_fo.gs:1034 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_calcularMetricasEstudianteDetalladas` | evaluar_fo.gs:1234 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_acumularMapaNumerico` | evaluar_fo.gs:1388 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_cursoDesdeParalelo` | evaluar_fo.gs:1395 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_topFromMap` | evaluar_fo.gs:1401 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_escribirPanelAnaliticas` | evaluar_fo.gs:1411 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_mapToSortedPairs` | evaluar_fo.gs:1562 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_mapToCumulativePairsWithPct_` | evaluar_fo.gs:1582 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_mapToSortedPairsByValueDesc_` | evaluar_fo.gs:1595 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_tryParseNumber` | evaluar_fo.gs:1605 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| `_round` | evaluar_fo.gs:1610 | evaluar_fo.gs | backend/motor/fo.py | §4.3, §2.2 (E), V-12 | pendiente |
| (archivo completo) | ConfiguracionFO.html | ConfiguracionFO.html | frontend/ (configuración de la FO) | §2.2 (E) | pendiente (UI) |
| `copiarCursosAProfes` | copiarCursosAProfes.gs:23 | copiarCursosAProfes.gs | backend/ (revisar destino: copia de cursos sobre CursosYProfes importada) | §2.2 (F) | pendiente (Sesión 13c2: ninguna tabla de exportar lo cubre; pregunta para Ignacio en specs/escenario-exportar, pregunta 1) |
| `letraAColumna_` | copiarCursosAProfes.gs:122 | copiarCursosAProfes.gs | backend/ (revisar destino: copia de cursos sobre CursosYProfes importada) | §2.2 (F) | pendiente |
| `actualizarProbAprobacion` | test.gs:73 | test.gs | — | §2.2 (G) | no migrar (Sesión 13a: diálogo y escritura de Sheets; lo reemplaza la importación con la hoja AprobacionAnterior) |
| `calcularProbAprobacion_` | test.gs:92 | test.gs | backend/app/importacion/aprobacion.py › calcular_prob_aprobacion | §2.2 (G) | con paridad (Sesión 13a: en vivo con Node sobre test.gs sin modificar, 21 MALLAS inventadas; test_importacion_aprobacion.py) |
| `actualizarParalelos2026` | test.gs:123 | test.gs | — | §2.2 (G) | no migrar (Sesión 13a: diálogo y escritura de Sheets; lo reemplaza la importación) |
| `calcularParalelos_` | test.gs:138 | test.gs | backend/app/importacion/aprobacion.py › calcular_paralelos | §2.2 (G) | con paridad (Sesión 13a: en vivo con Node sobre test.gs sin modificar; el encabezado «Paralelos 2026» pasa a ser un parámetro) |
| `debugCodigoBase_` | DebugHorario.gs:16 | DebugHorario.gs | — | §2.2 (H) | no migrar (fórmula de la planilla) |
| `debugParaleloNormal_` | DebugHorario.gs:23 | DebugHorario.gs | — | §2.2 (H) | no migrar (fórmula de la planilla) |
| `DEBUGHORARIO` | DebugHorario.gs:32 | DebugHorario.gs | — | §2.2 (H) | no migrar (fórmula de la planilla) |
| `activarScriptPython` | Código.gs:3 | Código.gs | — | §2.2 (H, I) | no migrar (fórmula de la planilla / interruptor externo) |
| `CONTARACTIVIDADES` | Código.gs:24 | Código.gs | — | §2.2 (H, I) | no migrar (fórmula de la planilla / interruptor externo) |
| `onOpen` | menu.gs:4 | menu.gs | — | §2.2 (C) | no migrar (menús de Sheets) |
| `confirmar_` | Dialogos.gs:7 | Dialogos.gs | — | — | no migrar (diálogos de Sheets) |
| `avisarUi_` | Dialogos.gs:17 | Dialogos.gs | — | — | no migrar (diálogos de Sheets) |
