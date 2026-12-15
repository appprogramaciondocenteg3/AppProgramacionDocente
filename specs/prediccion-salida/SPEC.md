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
  - Diferencia [PROP]: una lista u objeto en un campo numérico se rechaza con el mensaje del campo. El original lo convertiría con `Number` (`[5]` → 5); la ventana nunca lo manda y `numero_js` lanza con listas (SPEC motor-base). La revisión precisó que solo las listas difieren: con un objeto el original da el mismo error (`Number({})` es `NaN`) y en `PERIODO_IMPAR` también vale falso (revisión, H2).
- **Sin filas simuladas no hay predicción** [OBS] (revisión, H1): si no hay ningún alumno simulado (ALUMNOS sin alumnos y sin ingresos con malla, o 0 réplicas con parámetros sin validar), `escribirAsignaciones_` pide a Sheets un rango de 0 filas y la corrida falla. `generar_prediccion` lanza `ValueError`; el mensaje es del motor [PROP].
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
2. Encabezado de PREDICCION: la hoja antigua no lo escribe (A1:B1 queda como estaba). El motor usa `["alumno", "asignaturas"]` [PROP]. La huella de la predicción (`pfHuellaPrediccion_`, 13b) se calcula sobre `matriz_prediccion`. **Respondida (2026-12-15, equipo):** se aceptan el encabezado y la huella sobre `matriz_prediccion`. Sesión 13b.
3. La 13b decide si la frase final del texto se muestra cuando la API regenera la fotografía sola. **Respondida (2026-12-15, equipo):** la API regenera la fotografía después de la predicción y no muestra la frase; el texto del motor no cambia. Sesión 13b.
4. (Revisión, H2) ¿`validar_parametros` acepta las listas como el original (`[5]` → 5, `[]` → 0) o las sigue rechazando [PROP]? La ventana nunca las manda; solo importa si la API 13b recibe parámetros sin tipar. **Respondida (2026-12-15, equipo):** las sigue rechazando.
5. (Revisión, H1) Sin alumnos simulados, `generar_prediccion` lanza `ValueError`. La 13b decide qué muestra y si conserva la predicción anterior del escenario (el original dejaba A:B borrada y la matriz anterior en la hoja). **Respondida (2026-12-15, equipo):** la API responde con el mensaje de error y conserva la predicción anterior. Sesión 13b.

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
- Revisión: hecha el 2026-12-15 (abajo). Corrigió una diferencia de paridad (H1).

## Revisión
2026-12-15, revisión independiente (Claude Code, otro chat) en la rama `revision-sesion-14b`, desde la rama local `sesion-14b-prediccion-salida` (`ebe715b`). Cambio revisado: `git diff main...sesion-14b-prediccion-salida`. `salida.py` y `textos.py` se leyeron contra `ejecutarPrediccion_` (l. 105-195), `escribirAsignaciones_`, `escribirResumen_` y `textoIncompatibles_`; `validar_parametros`, contra `guardarParametrosPrediccion`; y también `cargar-prediccion.js`, `esperados-prediccion-salida.js` y `test_prediccion_salida.py`. Las sospechas se comprobaron en vivo con Node 26.13.0 y Python 3.13.14 mediante un comparador propio fuera del repositorio: corre `ejecutarPrediccion_` sin modificar sobre la hoja falsa y `generar_prediccion` con 27 corridas hechas a mano, 61 entradas de validación y 12 estados de `textoIncompatibles_`, todo con datos inventados. Este SPEC solo se usó para saber qué regla es [OBS], [PROP] o [CONF].

### Hallazgos
- **H1 (paridad, corregido).** Sin filas simuladas, el original falla y el motor entregaba una predicción vacía.
  - Cuándo pasa: si no hay ningún alumno simulado, `escribirAsignaciones_` llama a `getRange(2, 1, 0, 2)` y Sheets lanza «The number of rows in the range must be at least 1.». No se escribe la predicción: A:B queda borrada y la matriz anterior sigue en la hoja. El motor devolvía `asignaciones` vacías y un texto («0 alumnos × 2 réplicas = 0 filas»), que la 13b habría guardado como una predicción válida.
  - Casos: ALUMNOS solo con encabezados y sin ingresos; ingresos solo de carreras sin malla (`ABC`, `10`); `N_SIMULACIONES` `"abc"`, `""`, `null` o −3 (parámetros sin validar). Con parámetros validados, solo el primero y el segundo.
  - Por qué no lo vio la sesión: `hojaEscribible` aceptaba rangos de 0 filas.
  - Corrección: `generar_prediccion` lanza `ValueError` si no hay filas (el mensaje es del motor [PROP]). `hojaEscribible` lanza ahora como Sheets con 0 filas o columnas y con coordenadas fuera de la hoja, en `getRange` y al ocultar o mostrar. Prueba nueva `test_sin_alumnos_simulados_falla_como_en_sheets` (3 casos, en vivo con Node con el fixture nuevo `legacy_ejecutar_prediccion`), que fallaba antes del arreglo. G-18…G-21 no cambian (el generador corre con la hoja más estricta y da lo mismo).
- **H2 (diferencia [PROP], documentado; más estrecha de lo que decía el SPEC).** En `validar_parametros`, solo las **listas** difieren del original. Un objeto da el mismo error que en JS (`Number({})` y `Number(String({}))` son `NaN`), y en `PERIODO_IMPAR` vale falso igual que en JS (`String({})` es `"[object Object]"`). Con listas, el original acepta `[5]` → 5, `[]` → 0, `[[7]]` → 7, `[null]` → 0, `RUIDO_PROB: []` → 0, `INGRESOS.ICI: []` → 0 y `PERIODO_IMPAR: [true]` → verdadero; el motor las rechaza con el mensaje del campo (o falso, en `PERIODO_IMPAR`). Se comprobó en vivo con 14 entradas.
  - La justificación se sostiene: la ventana del original solo manda números, textos y booleanos, y rechazar es el lado seguro.
  - Si se quiere igualdad exacta, basta convertir la lista como `String` de JS (`join(",")`, con `null` como texto vacío) antes de `Number`. Son unas diez líneas y no tocan `numero_js`. Queda para el equipo (pregunta 4).
- **H3 (V-20, la explicación es correcta; dos precisiones).** Se comprobó en el código y en vivo:
  - A:B: los `OPT_4CR_n` salen en la columna B como cualquier ramo tomado (`r.join(', ')`).
  - Matriz y totales: las etiquetas son las filas SI de MALLAS, leídas antes de que `leerMallas_` agregue los optativos virtuales (l. 287-296). `escribirResumen_` filtra cada fila por esas etiquetas, así que los optativos no cuentan en G:K ni en la matriz.
  - Fotografía: `pfNormalizarCurso_("OPT_4CR_0")` devuelve el texto tal cual (9 caracteres y no termina en dos dígitos) y `pfCursosPorAlumno_` lo descarta porque no está en `setAsignaturas`. El alumno sigue en la fotografía, con lista vacía si solo tenía optativos.
  - Precisiones:
    1. Se descartan porque la grilla no tiene una asignatura con ese nombre exacto, no por ser optativos. Si HorariosYSalas tuviera un paralelo `OPT_4CR_0-01`, contarían.
    2. No son gratis en la simulación: cada uno ocupa `CREDITOS_OPTATIVO` (4) del tope. Como tienen prioridad 0, solo usan los créditos que sobran, salvo los empates que describió la revisión 14a (H3.2).
  - Nada de esto cambia la pregunta 1 para Ignacio.
- **H4 (herramienta, comprobado sin cambios).** La copia de las l. 117-130 que calcula `maxReal` en `esperados-prediccion-salida.js` es fiel: se comparó con el argumento real que recibe `escribirResumen_` (un espía en el contexto, sin tocar el original) con los guardados de G-18, de G-19 y con ingresos en las tres carreras, y es igual. Omite `cargarParametrosGuardados_` y `prepararIncompatibles_`, que no cambian el resultado: los parámetros ya están cargados en ese contexto y `contarMaxReal_` no usa los incompatibles.

### Sospechas no confirmadas (se probaron y dan lo mismo)
Todas se compararon en vivo con Node: texto, `Logger`, A:B, etiquetas, totales, matriz y cursos de la fotografía.
- **`N_SIMULACIONES`:** 2,5, `"2.5"`, 0,5, `true` y `" 0x2 "`: mismas réplicas (`s < N` de JS), misma división y el texto con el valor tal cual. `"abc"`, `""`, `null` y −3 dan 0 réplicas (ahora error, H1).
- **Ingresos:** `constructor: 0,3` junto a `ICI: 2` (el texto dice «ICI: 2, constructor: 0»); `constructor: 1` y `toString: 2` lanzan `TypeError` en los dos; `__proto__` no queda como clave; `"2,5"`, `" 3 "`, `"0x2"`, 0,5, −0,5, 1,5, −2, 2,4999 y `"-0"`.
- **Claves numéricas:** mallas `10` y `2` con ingresos (el texto los pone primero: «2: 1, 10: 2, ICI: 1, ICD: 1»); `sinCarrera` con `2024`, `100`, `7`, `0`, `01`, `constructor` dos veces («function Object() { [native code] }11»), `toString` y `__proto__`.
- **Ausentes:** 25 claves con empates: orden estable, tope de 20 y `Math.round(v / 2,5)`.
- **Semilla:** `"0x1F"` y −1.
- **`textoIncompatibles_`:** `N_SIMULACIONES` `"0"` (Infinity), `"abc"` (NaN), 2,5, `null`, `""`, `true`, −3, 7, `"0x3"`, `" 6 "` y 0,3; claves sin `|`, vacías, `|Q`, `Q|` y `A|B|C`; totales empatados (orden estable).
- **`guardarParametrosPrediccion`:** 61 entradas: `"0b11"`, `"0o7"`, espacios de JS (` `, `﻿`), `"+5"`, `"5."`, `".5"`, `"1_0"`, `"1e400"`, `"-Infinity"`, `"0x"`, dígitos arábigos, `1e21`, `5e-324`, `"23,"`, `",5e1"`, `"-0,0"`, `INGRESOS` como lista, `true`, 0, `""` o texto, con `__proto__` y `constructor`, claves que faltan y el orden de los errores con varios campos mal.
- **La hoja PREDICCION:** dos y tres corridas seguidas en la misma hoja falsa, con menos filas la segunda vez: `escribirAsignaciones_` y `escribirResumen_` borran lo anterior y la fotografía lee lo mismo que con una hoja nueva.
- **Revisión 14a:** cada corrida lee MALLAS y ALUMNOS de nuevo (`generar_prediccion` llama a `leer_mallas` y `leer_alumnos`) y `test_corridas_seguidas_no_arrastran_el_nivel` lo cubre. Con parámetros validados no llega a `numero_js` ninguna lista ni objeto: todos los valores son números, booleanos o el dict de ingresos de enteros.

Diferencias de la hoja que no afectan al motor:
- **Filas fantasma** [PROP]: se reprodujo con 2 alumnos y 1 réplica (la hoja entrega 26 filas y A:B tiene 2). La decisión está bien justificada: `pfSugerenciaReplicas_` y `evaluar_fo.gs` leen PREDICCION con el mismo `getLastRow()`, así que es un efecto de la hoja, y en la planilla real A:B tiene miles de filas.
- **Encabezado** [PROP]: `pfCursosPorAlumno_` y la lectura compacta de la app (`PF_Todo.gs`, l. 5197) saltan la fila 1, así que el encabezado no cambia la fotografía. Solo cambia la huella, que la 13b calcula sobre `matriz_prediccion` (pregunta 2).
- **Textos que Sheets convierte:** `setValues` de la hoja falsa guarda el texto tal cual; Sheets podría convertir un texto con forma de número. La columna B siempre tiene siglas separadas por coma, y `pfTexto_` volvería a dar el mismo texto, así que no afecta.

### Huecos de pruebas (cerrados en esta revisión)
- G-18 y G-19 no tenían ausentes con empates ni más de 20 (su `Logger` tiene 2 claves). Ordenar los ausentes de forma no estable no lo detectaba ninguna prueba; ahora lo detecta `test_corrida_en_vivo_como_node[ausentes]` (mutación comprobada a mano).
- Prueba nueva `test_corrida_en_vivo_como_node`, con 7 casos en vivo con Node: `N_SIMULACIONES` decimal y hexadecimal, `INGRESOS` del prototipo y con .5, mallas con código numérico, `sinCarrera` con nombres numéricos y del prototipo, y ausentes. Cierra también el hueco de la 14a sobre `sinCarrera`. Además, `test_solo_ingresos_de_primer_ano_como_en_node`.

### Reglas del repositorio
- Motor puro: sin E/S y sin estado global; `salida.py` tiene 210 líneas y `textos.py` 124.
- Solo datos inventados: `fixtures/prediccion-a/` y los escenarios del comparador (fuera del repositorio).
- Docstrings con «Origen:» en las funciones portadas. Reglas marcadas [OBS], [PROP] o [CONF].
- G-01…G-21 y `legacy/` sin cambios. El original corre sin modificar: `cargar-prediccion.js` solo agrega stubs (`toast`, lock, `flush`, `BorderStyle`, `setProperty`) y `Date.now = () => 0`, que solo cambia los segundos del texto.
- Verificado: `pytest` 1055 pasan (1044 + 11 nuevas); `generar-esperados.js` sin cambios de contenido (`git diff --ignore-cr-at-eol --stat` vacío); `run-tests-pf.js` 292/0; `comparar-handoff.js` 112/112; `git diff --stat main -- legacy` vacío.
