# SPEC — prediccion-salida: réplicas, salida A:B, resumen y entrega a la fotografía

## Encargo
- Funcionalidad y responsable: predicción de inscripciones, parte de salida (componente D). Samuel, con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md`: **14b** · tipo **paridad** (sigue a la 14a, specs/prediccion).
- Tarjeta del tablero: «Predicción: optativos, réplicas y salida».
- Usuario, situación y decisión: la coordinación genera la predicción del semestre con sus parámetros (V-04: la app la genera siempre, PREDICCION no se importa) y la usa para regenerar la fotografía y ver la demanda por asignatura (matriz de co-ocurrencia y totales).
- Estado: borrador del equipo; las preguntas para Ignacio están abajo.
- Fecha: 2026-12-14.

## Comportamiento actual y cambio solicitado
`Prediccion.gs › ejecutarPrediccion_` (l. 105-195) lee MALLAS y ALUMNOS, prepara los incompatibles desde HorariosYSalas, cuenta `max_real` y le suma los ingresos de primer año, corre `N_SIMULACIONES` réplicas con un solo generador `mulberry32(SEMILLA)` y escribe en la hoja PREDICCION:
- `escribirAsignaciones_` (l. 534): A:B desde la fila 2, `[correlativo, "sigla, sigla…"]`, una fila por alumno simulado (alumnos de ALUMNOS e ingresos, réplica tras réplica).
- `escribirResumen_` (l. 545): etiquetas de fila (E:F) y de columna (filas 1-2 desde L), encabezado y totales G:K, y la matriz de co-ocurrencia desde L3. Además limpia, muestra u oculta filas y columnas y dibuja bordes.
- Devuelve un texto de resumen que se muestra en un `alert` (con `textoIncompatibles_`, l. 808) y deja en el `Logger` las claves pendientes que no están en la malla del alumno.

La fotografía lee PREDICCION!A:B (`PF_Todo.gs › pfLeerPrediccion_`) y la pasa a `pfCursosPorAlumno_`.

Se conserva todo el cálculo tal cual (paridad). Cambia la forma: el motor devuelve datos en vez de escribir una hoja. Fuera de esta entrega: guardar los parámetros, el lock y la huella de PREDICCION (13b), la pantalla (16h), dar formato a la hoja (no se migra).

## Datos e interfaces
Lógica pura, sin E/S, en `backend/motor/prediccion/`. Todo se importa desde `motor.prediccion`.

### Módulos [PROP]
| Módulo | Contenido |
|---|---|
| `salida.py` (nuevo) | `ejecutar_replicas`, `filas_asignaciones`, `resumen_matriz`, `generar_prediccion`, `matriz_prediccion` |
| `textos.py` (nuevo) | `texto_incompatibles`, `texto_ausentes`, `texto_resumen` |
| `parametros.py` | más `validar_parametros` |

### Entradas y salidas
- `generar_prediccion(mallas, alumnos, grilla, guardados, *, segundos=0, incompat_activo=True, solo_servicio=True, extra=())` → dict. `mallas` y `alumnos` son las filas de las hojas MALLAS y ALUMNOS (fila 0 = encabezados, como en la 14a); `grilla`, las filas de HorariosYSalas; `guardados`, lo que da `JSON.parse` de los parámetros guardados (`cargar_parametros`). Las claves del dict:
  - `asignaciones`: lo que `escribirAsignaciones_` escribe en A:B, `[[1, "ICI3170, ICI3150"], [2, "ICI3150"], [3, ""] …]`. Un alumno sin carrera da `""`.
  - `replicas`: R = `N_SIMULACIONES` convertido con `Number` (V-11: R sale de la predicción). Con parámetros validados es un entero de 1 a 200.
  - `semilla`: `SEMILLA` tal como está en los parámetros.
  - `etiquetas`: `[{clave, carrera, sem}]` de `leer_mallas`, el orden de las filas y columnas de la matriz.
  - `resumen`: `{encabezado, totales, matriz, nFilas, nCols}`. `encabezado` es `[["Malla", "Total sin HOM", "HOM", "max_real", "Reprueban"], ["prom.", "prom.", "prom.", "alumnos", "prom."]]`; cada fila de `totales` es `[malla/N, total sin HOM/N, HOM/N, max_real, reprueban/N]`; `matriz[i][j]` es la co-ocurrencia de la etiqueta `i` (cuenta solo a los alumnos de su malla) con la columna `j`.
  - `texto`: el resumen, letra por letra (abajo).
  - `registro`: la línea que el original deja en el `Logger` («Claves pendientes que no están en la malla del alumno: …»), o `None` si no hay.
  - `maxReal`: sigla → alumnos, con los ingresos sumados.
- `matriz_prediccion(asignaciones)` → `[["alumno", "asignaturas"]] + asignaciones`: la entrada de `fotografia.cursos_por_alumno` (que salta la fila 0). Mismo encabezado que `fixtures/escenario-b/prediccion.json`.
- `validar_parametros(p)` → dict limpio, o `ValueError` con el mensaje del original. La API (13b) la llama antes de guardar.

Quién produce y quién consume: el motor produce; la API 13b guarda `asignaciones` y `replicas` en el escenario, regenera la fotografía con `matriz_prediccion` y muestra `texto`; la pantalla 16h muestra parámetros, texto, totales y matriz.

## Funciones antiguas que cubre
Filas de `docs/INVENTARIO.md`: `ejecutarPrediccion_` (el bucle, los ingresos en `max_real`, el texto y el `Logger`; no el lock ni los `toast`), `escribirAsignaciones_` y `escribirResumen_` (como datos; limpiar, `showRows`, ocultar y bordes no se migran) y `textoIncompatibles_`. De `ParametrosPrediccion.gs`, la validación de `guardarParametrosPrediccion` (guardar es de la 13b, la ventana de la 16h).

## Reglas y decisiones abiertas

### Decisiones de esta sesión
- **El texto se porta letra por letra** [PROP]. La 16h lo muestra tal cual y es la referencia de paridad. Se portan sus `Math.round` de datos (ingresos, `fmt` de `textoIncompatibles_` con coma, el promedio de ausentes). No se portan los `toast`, el lock ni `flush`. Los segundos los mide quien llama (`segundos`; el original usa `Date.now`, y en los esperados vale 0). La última frase («Recuerda regenerar la Fotografía…») se conserva; si la 13b regenera sola, la 16h decide si la muestra.
- **Lo que entrega el motor a la API**: el dict de arriba (`asignaciones`, `replicas`, `etiquetas`, `resumen`, `texto`, `registro`, `maxReal`) [PROP].
- **Los alumnos se leen en cada corrida** (aviso de la revisión 14a): `generar_prediccion` recibe las filas y llama a `leer_alumnos` dentro, como el original relee la hoja. `simular_alumno` guarda `nivel` en el alumno de esa corrida y no queda en otra.
- **Validar antes del motor** (revisión 14a, H2): `validar_parametros` reproduce `guardarParametrosPrediccion`: enteros con `Math.round(Number(v))`, reales con `Number(String(v).replace(',', '.'))`, mismos rangos y mensajes, en el mismo orden (primero los ingresos de ICI, ICD e INF, luego `N_SIMULACIONES`, `SEMILLA`…). `PROB_DEL_CURSO_REAL` y `RESTRINGIR_HOM_ADELANTO` con `!!`; `PERIODO_IMPAR` solo con el texto `"true"` o `true`. Los ingresos de otra carrera se descartan.
  - Diferencia [PROP]: una lista u objeto en un campo numérico se rechaza con el mensaje del campo. El original lo convertiría con `Number` (`[5]` → 5); la ventana nunca lo manda y `numero_js` lanza con listas (SPEC motor-base).
- **Filas fantasma, no se reproducen** [PROP]. `pfLeerPrediccion_` lee A:B hasta `getLastRow()`, que cuenta también la matriz (de la fila 3 a la `etiquetas + 2`). Si hay menos alumnos simulados que eso, la hoja entrega filas vacías de más y la fotografía las cuenta como alumnos sin ramos. Es un efecto de la hoja: el motor entrega solo A:B. En la planilla real no ocurre (miles de filas contra decenas de etiquetas) y los casos de paridad tienen más filas que la matriz (el generador lo comprueba).

### Optativos `OPT_4CR_n` en la salida y en la fotografía [OBS]
- El sufijo es un índice (`_0` = primer optativo que falta), como confirmó la 14a (V-20). No se cambia.
- **En A:B sí aparecen**: en G-18, el alumno 3 de la primera réplica es `INF2000, QUI1000, OPT_4CR_0, OPT_4CR_1, OPT_4CR_2`.
- **En totales y matriz no**: las etiquetas son las filas SI de MALLAS y los optativos no lo son; `escribirResumen_` filtra cada fila por las etiquetas.
- **En la fotografía no**: `cursos_por_alumno` descarta lo que no está en el catálogo, y los optativos no tienen paralelo en la grilla. No ocupan bloque ni sala, no generan choques ni ventanas, y un alumno que solo toma optativos queda sin carga (lista vacía).

### Rarezas que se reproducen [OBS]
- Un `N_SIMULACIONES` guardado como texto funciona como en JS: el bucle compara `s < "3"`, `t / N` divide por número y `textoIncompatibles_` usa `N || 1`. Un decimal (2,5) corre 3 réplicas y divide por 2,5.
- Ingresos: `Math.max(0, Math.round(Number(x) || 0))` (2,5 → 3, `Math.round` de JS). El texto los filtra con `Number(x) > 0` y los redondea: con 0,3 dice «ICI: 0» aunque no simule ninguno. Una carrera de `INGRESOS` sin malla no cuenta; una con malla sin regla de `carreraDe_` (como `XYZ` del fixture) sí.
- `Object.keys` ordena `porCarrera`, `sinCarrera` e `INGRESOS` como objetos de JS (claves numéricas primero).
- La fila de un alumno sin carrera no tiene `reprobados` ni `viaHom` (`|| []`).
- Una sigla que está en varias mallas aparece una vez por malla en las etiquetas y en las columnas.
- Ausentes: los 20 con más veces, orden estable de mayor a menor, `Math.round(v / N)`.

### Preguntas para Ignacio
1. **(V-20, optativos en la fotografía)** Usted pidió que los optativos aparezcan en la simulación. Aparecen en las asignaciones de cada alumno simulado, pero no en la matriz de demanda ni en la fotografía: no tienen paralelo, así que no ocupan horario ni cuentan para choques o ventanas. Un alumno al que solo le quedan optativos queda sin carga. ¿Es lo que espera, o los optativos deberían ocupar algo en la fotografía (por ejemplo, los paralelos de optativos que se dictan)? Si es lo segundo, es una regla nueva (modo aparte, A10).

### Para el equipo
2. Encabezado de PREDICCION: la hoja antigua no lo escribe (A1:B1 queda como estaba). El motor usa `["alumno", "asignaturas"]` [PROP]. La huella de la predicción (`pfHuellaPrediccion_`, 13b) se calcula sobre `matriz_prediccion`.
3. La 13b decide si la frase final del texto se muestra cuando la API regenera la fotografía sola.

## Criterios de aceptación
- Dado el fixture `prediccion-a` y la grilla inventada, cuando se genera la predicción con los parámetros por defecto, entonces `asignaciones`, etiquetas, totales, matriz, texto (con 0 s) y registro son idénticos a lo que escribe y devuelve `ejecutarPrediccion_` (G-18).
- Dado lo anterior, cuando las asignaciones pasan por `matriz_prediccion` → `cursos_por_alumno` → `construir_fotografia`, entonces los cursos y la fotografía (con su ocupación) son idénticos a los de `pfLeerPrediccion_` → `pfCursosPorAlumno_` → `pfConstruirFotografia_` sobre la hoja que escribió el original (G-18, G-19).
- Caso límite: con `N_SIMULACIONES: "3"`, ingresos con 2,5 y una carrera sin regla (`XYZ`), semilla 99 y 2 optativos, lo mismo (G-19).
- `texto_incompatibles` en sus cuatro formas (inactivo, sin pares, sin alumnos afectados, con alumnos) y con `N_SIMULACIONES` 0 (G-20).
- `validar_parametros` con entradas válidas, en el borde y erróneas da los mismos valores o el mismo mensaje que `guardarParametrosPrediccion` (G-21).
- Dos corridas seguidas con semillas distintas dan lo mismo que cada una por separado.

## Verificación de punta a punta
`cd backend && pytest tests/test_prediccion_salida.py`: corre el motor sobre `fixtures/prediccion-a/` (mallas, alumnos y `grilla.json`) y compara con G-18…G-21, generados con el código antiguo sin modificarlo (`node tools/paridad/generar-esperados.js`). Igualdad exacta, incluido el orden.

## Entrega
2026-12-14, Sesión 14b (Samuel, con Claude Code), rama `sesion-14b-prediccion-salida`.
- Archivos: `backend/motor/prediccion/salida.py` y `textos.py` (nuevos, 204 y 124 líneas), `parametros.py` (`validar_parametros`), `__init__.py`; `backend/tests/test_prediccion_salida.py` (26 pruebas); `fixtures/prediccion-a/grilla.json`; `tools/paridad/esperados-prediccion-salida.js` (G-18…G-21) y, en `cargar-prediccion.js`, las opciones `hojas` y `conVentana` y `hojaEscribible`.
- `PERIODO_IMPAR` con una lista u objeto vale falso (en JS, `String([true])` daría `"true"`): parte de la misma diferencia [PROP] de las listas.
- Comprobaciones (Windows, Python 3.13, Node 22):
  - Las pruebas nuevas fallaron antes de portar (no existía el módulo) y pasan después: 26/26. La suite completa: 1044 pruebas en verde (1018 + 26).
  - Mutaciones a mano: con `round` de Python en `_fmt` fallan 3 pruebas de G-20; con un generador nuevo en cada réplica fallan 8 (G-18 y G-19). Recalcular el nivel en cada réplica no lo detectan G-18/G-19 (con estos datos no cambia nada); esa rareza la cubren G-16/G-17 de la 14a.
  - `node tools/paridad/generar-esperados.js`: 21 archivos; G-01…G-17 sin cambios de contenido (`git diff --stat` vacío; en Windows solo cambia el fin de línea y se restauran) y G-18…G-21 iguales en dos corridas (md5). `run-tests-pf.js` 292/0; `comparar-handoff.js` 112/112.
  - `git diff --stat main -- legacy`: vacío.
- Diferencias pendientes: ninguna de paridad. Quedan las decisiones [PROP] de arriba (listas u objetos en `validar_parametros`, filas fantasma, encabezado) y la pregunta 1 para Ignacio.
- Revisión: pendiente, en otro chat, antes de fusionar.
