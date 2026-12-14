# SPEC — prediccion: predicción de inscripciones (componente D)

## Encargo
- Funcionalidad y responsable: la predicción de inscripciones (`backend/motor/prediccion/`). Simula qué asignaturas toma cada alumno el semestre siguiente y produce la lista que hoy se escribe en la hoja PREDICCION. Sesión 14a (núcleo) y 14b (optativos en la salida, réplicas y salida), equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md`: **14a · Predicción: paridad y núcleo**, tipo **paridad**.
- Tarjeta del tablero: Sesión 14a — predicción: paridad y núcleo.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación necesita una predicción de qué cursos tomará cada alumno para armar la fotografía (cuántos alumnos chocan, cuántos van a cada paralelo). [CONF Ignacio 2026-12-14] (V-04, A9) La app la genera siempre: la hoja PREDICCION no se importa, y R se guarda junto con ella (V-11).
- Estado: borrador del equipo. Reproduce el comportamiento observado y no cambia reglas. Las preguntas del final son para Ignacio y el equipo.
- Fecha y resultado de la revisión: 2026-12-14, Sesión 14a. Plan aprobado en modo plan. Revisión independiente el 2026-12-14 (sección «Revisión» al final): un hallazgo de paridad corregido y uno documentado.

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento de `legacy/apps-script-2026-12-07/Prediccion.gs` y `ParametrosPrediccion.gs`, rarezas incluidas [OBS].

Resumen del algoritmo (`ejecutarPrediccion_`, l. 105):
1. Lee los parámetros guardados sobre los valores por defecto (`cargarParametrosGuardados_`).
2. Lee MALLAS (`leerMallas_`): una malla por carrera (`Map` clave → ramo), el mapa de homologaciones, todas las claves, los cursos (créditos y probabilidad por clave, de la primera fila en que aparece), las etiquetas de la matriz y los reemplazos HOM que no existen. Agrega a cada malla los optativos virtuales `OPT_4CR_0 … OPT_4CR_(N_OPTATIVOS−1)`.
3. Lee ALUMNOS (`leerAlumnos_`): carrera traducida a malla con expresiones regulares (`carreraDe_`), lo que cursa (sin el sufijo de paralelo), lo no aprobado y `opt_faltantes`.
4. Lee HorariosYSalas y arma los pares de ramos de servicio que chocan con cualquier combinación de paralelos (`prepararIncompatibles_`, `paresIncompatibles_`).
5. Cuenta `max_real` (`contarMaxReal_`).
6. Crea el generador `mulberry32_(SEMILLA)` y repite `N_SIMULACIONES` veces una **réplica**: ruido por clave (en el orden de `todasClaves`), cada alumno (`simularAlumno_`) y cada ingreso de primer año (`simularIngreso_`).
7. Escribe PREDICCION (A:B, totales y matriz) y devuelve un resumen de texto.

Ejemplo observado (fixture `prediccion-a`, G-16, datos inventados): el alumno X13 (ICI, `opt_faltantes` 5, sin cursos OII, pendientes `ICI5100` y `FIN100-14`) toma `ICI5100, OPT_4CR_0, OPT_4CR_1, OPT_4CR_2, OPT_4CR_3` (21 créditos): se le agregan 4 optativos (5 recortado a `N_OPTATIVOS`) y el sufijo `_3` aparece porque le alcanzan los créditos. `FIN100-14` no está en su malla y cuenta en `ausentes` (ver V-20 abajo).

**En la 14a** (esta entrega): pasos 1 a 5 y **una réplica** del paso 6, con el generador recibido de quien llama.

**Fuera de la 14a** (va en la 14b): el bucle de `N_SIMULACIONES` réplicas, `escribirAsignaciones_` (A:B), `escribirResumen_` (totales G:K y matriz de co-ocurrencia), `textoIncompatibles_`, el texto del resumen, la entrega con R y la conexión con la fotografía (`cursos_por_alumno`). La validación de `guardarParametrosPrediccion` va con la pantalla de parámetros (16h) o la API (13b). La importación de MALLAS, ALUMNOS y HorariosYSalas desde el XLSX es de la 13a.

## Datos e interfaces
Lógica pura, sin E/S. Las entradas son las **filas de las hojas** tal como las da `getValues()` (fila 0 = encabezados), para reproducir la lectura por encabezado del original; la API (13a) entrega esas filas desde el XLSX. El estado global del original (`PRED_CONFIG`, `PRED_INCOMPATIBLES`, `PRED_INCOMPAT_PARES`, `PRED_INCOMPAT_SALTADOS`) se pasa explícito.

### Módulos [PROP]
Subpaquete `motor/prediccion/`, todo se importa desde `motor.prediccion`:

| Módulo | Contenido |
|---|---|
| `parametros.py` | `PRED_CONFIG` por defecto, `EDITABLES`, `cargar_parametros(guardados)`, reglas `CARRERAS` y `PRERREQ_OPTATIVO` |
| `lectura.py` | `texto_`, `numero_`, `lista_`, `indice_columnas`, `carrera_de`, `leer_mallas`, `leer_alumnos` |
| `incompatibles.py` | `pares_incompatibles`, `preparar_incompatibles` → `Incompatibles` (`mapa`, `pares`, `saltados`), `choca_con_tomados` |
| `simulacion.py` | `Tomados`, `simular_alumno`, `simular_ingreso`, `cursando_en_malla`, `contar_max_real`, `simular_replica` |

`mulberry32_` (l. 839) es idéntica a `pfRandom_`: se usa `motor.azar.mulberry32` (G-13 lo comprueba).

### Entradas y salidas
- `cargar_parametros(guardados) -> dict`: `guardados` es lo que da `JSON.parse` del texto guardado (la API pasa `{}` si no hay nada o no es JSON, como el `try` del original; `None` lanza `TypeError`, como `null[k]`). Devuelve una copia nueva de los valores por defecto con cada clave de `EDITABLES` presente en `guardados` (también un `None`, como el `null` de JS, que no es `undefined`). `INGRESOS` se mezcla con los de por defecto (`Object.assign`; un `None` no cambia nada).
- `leer_mallas(datos, parametros) -> dict` con `mallas` (`{carrera: {clave: ramo}}`), `homolMap`, `todasClaves` (dict usado como conjunto ordenado), `cursos`, `etiquetas`, `altsFuera`. Cada ramo es un dict con `creditos, semestre, prereqs, estado, seDicta, alternativas, prob, veces`, en ese orden. Lanza `ValueError` con el texto del original si falta una columna o no hay filas SI.
- `leer_alumnos(datos, mallas) -> dict` con `alumnos` (dicts `carrera, cursando, noAprobadas, optativos`), `porCarrera`, `sinCarrera`.
- `preparar_incompatibles(grilla, activo=True, solo_servicio=True, extra=()) -> Incompatibles`; `pares_incompatibles(datos, solo_servicio)` → lista de `{a, b, bloques}`.
- `contar_max_real(mallas, homolMap, alumnos) -> dict` sigla → alumnos.
- `simular_replica(alumnos, lectura, parametros, incompatibles, rnd, ausentes) -> (filas, carrerasFila)`: una vuelta del bucle `for s` de `ejecutarPrediccion_`; `lectura` es lo que devuelve `leer_mallas`. Cada fila es un `Tomados` (`siglas`, `via_hom`, `reprobados`); la de un alumno sin carrera es un `Tomados` vacío con `via_hom` y `reprobados` en `None` (en JS, `[]` sin esas propiedades). Muta `ausentes`, `incompatibles.saltados` y guarda `nivel` en cada alumno, como el original. Quien llama crea `rnd = mulberry32(parametros["SEMILLA"])` una vez y lo pasa a todas las réplicas.

Ejemplo de fila de ALUMNOS (inventada): `["INGENIERÍA CIVIL INFORMÁTICA", "101-2", "ICI2140-1, OII1000-1", "ICI2140, ICI3150", 2]` → carrera `ICI`, cursando `["ICI2140", "OII1000"]`, optativos 2.

## Funciones antiguas que cubre
Filas de `docs/INVENTARIO.md` (Prediccion.gs) que porta la 14a: `leerMallas_`, `leerAlumnos_`, `carreraDe_`, `simularAlumno_`, `simularIngreso_`, `cursandoEnMalla_`, `contarMaxReal_`, `cargarParametrosGuardados_`, `prepararIncompatibles_` (sin leer la hoja), `paresIncompatibles_`, `chocaConTomados_`, `mulberry32_` (→ `azar.mulberry32`), `indiceColumnas_`, `texto_`, `numero_`, `lista_`.

Quedan para la 14b: `ejecutarPrediccion_` (bucle y resumen), `escribirAsignaciones_`, `escribirResumen_`, `textoIncompatibles_`. No se migran (hoja, menú o formato): `recalcularPrediccion`, `dejarVisibleSoloMatriz_`, `mostrarTodoPrediccion`, `dibujarBordesSemestre_`, `hoja_`, `avisar_`. `ParametrosPrediccion.gs` es interfaz (16h).

## Reglas y decisiones abiertas

### Reglas observadas que se reproducen [OBS]
- **Nivel del alumno** (l. 375-389): el último semestre de su malla cuyo acumulado de créditos (sin `OPT_`) cabe en lo aprobado más lo que cursa ahora, con 0,5 de holgura. Se calcula en la primera réplica y queda guardado en el alumno (`al.nivel`); en las siguientes no se recalcula. Solo lo usa la restricción de HOM de la otra paridad.
- **Prioridad** `(SEMESTRE_TOPE − semestre) + PESO_PRERREQ · veces`, por `1 ± RUIDO_PRIORIDAD`; orden estable de mayor a menor. Se toma en ese orden mientras quepa en `MAX_CREDITOS`, sin repetir sigla y sin chocar siempre con un ramo de servicio ya tomado.
- **Optativos**: semestre 13 → prioridad 0 (siempre al final, en orden `_0, _1, …`), 4 créditos, prerrequisito por carrera (`PRERREQ_OPTATIVO`: ICD3153, ICI3170, INF2223; `ICI_` e `INF_` no tienen y quedan disponibles sin prerrequisito).
- **Rarezas** que se conservan:
  - `opt_faltantes` decimal: con 2,5 el `for (i = 0; i < faltan; i++)` agrega 3 optativos.
  - El `%` de JS: un semestre negativo o decimal no es «impar» (`-1 % 2` es `-1`; `math.fmod`).
  - `numero_` usa `parseFloat` tras cambiar solo la **primera** coma por punto: `"4abc"` → 4, `"1,5,2"` → 1,5; un número de la hoja pasa tal cual.
  - `texto_` es `String()` de JS (`4.0` → `"4"`), `trim()` de JS.
  - `carreraDe_`: NFD sin marcas diacríticas y `toUpperCase`; el `.` de las expresiones no calza fines de línea de JS (`\n`, `\r`, ` `, ` `).
  - Un `Set` que borra y vuelve a agregar deja la clave al final (en Python, dict ordenado).
  - `paresIncompatibles_` ordena con `sort()` sin comparador (unidades UTF-16) y reconoce el servicio con `/-XX$/`.
  - Una clave repetida en la misma malla solo suma prerrequisitos; los demás datos son de la primera fila. `cursos` guarda créditos y probabilidad de la primera fila en cualquier malla.

### V-20: el sufijo de `OPT_4CR_n` [OBS, confirmado en esta sesión]
Encargo de Ignacio (2026-12-14): revisar por qué el máximo es `_2` y no `_4`, y qué significa `_0`.
- `leerMallas_` (l. 289-297) agrega a **cada** malla `OPT_4CR_0 … OPT_4CR_(N_OPTATIVOS−1)`; con el valor por defecto `N_OPTATIVOS = 4` son `_0, _1, _2, _3`. Nunca existe `_4`.
- `simularAlumno_` (l. 400-403): `faltan = min(N_OPTATIVOS, max(0, opt_faltantes − cursos OII que cursa ahora))` y se agregan a sus pendientes `OPT_4CR_0 … OPT_4CR_(faltan−1)`.
- Por lo tanto **el sufijo es un índice desde 0, no la cantidad que falta**: `_0` es «el primer optativo que le falta» y aparece en todo alumno al que le falta al menos uno; a quien le faltan 3 se le agregan `_0, _1, _2`. La cantidad que falta es el número de marcadores, no el sufijo. «4CR» son los créditos del optativo (`CREDITOS_OPTATIVO`), escritos fijos en el nombre: si se cambia ese parámetro, el nombre sigue diciendo 4CR.
- **Por qué el máximo observado es `_2`**: el código no lo limita. Un `_3` exige que al alumno le falten 4 (o más, se recorta a `N_OPTATIVOS`) sin cursos OII, que tenga aprobado el prerrequisito de su carrera y que **le quepan**: los optativos van al final por prioridad y cada uno ocupa 4 créditos, así que con el tope de 23 créditos `_3` solo entra si el resto de lo que toma suma 7 créditos o menos. En el fixture inventado sí aparece (alumnos X12 y X13, G-16). Que en la planilla real no aparezca se explica por los datos (cuántos optativos faltan y cuánto más toma cada alumno), no por el código.
- No se corrige nada: es comportamiento antiguo y la paridad lo exige. Va como pregunta para Ignacio (P1).

### Preguntas para Ignacio
1. **(V-20)** El código usa el sufijo como **índice** (`_0` = primer optativo que falta; a quien le faltan 3 se le agregan `_0`, `_1` y `_2`), no como la cantidad que falta, y el máximo `_2` observado se debe a los datos y al tope de 23 créditos, no a un límite del código (que permite hasta `_3` con 4 optativos). ¿Es lo que esperaba? Si quería que el sufijo fuera la cantidad, o que la cantidad por carrera viniera de una tabla, es un cambio de regla: iría como modo aparte en una sesión RC (A10).
2. **(V-20, sigue abierta)** ¿Dónde se configura la cantidad de optativos por carrera: el parámetro `N_OPTATIVOS` (hoy uno solo para todas, 4) o una tabla por carrera? ¿De qué hoja sale la columna `opt_faltantes` (el archivo «Alumnos 2026-2» no la trae)?
3. Los optativos de `ICI_` e `INF_` (planes antiguos) no tienen prerrequisito porque `PRERREQ_OPTATIVO` solo nombra ICD, ICI e INF. ¿Es intencional?

### Para el equipo
4. `simular_replica` recibe las filas de las hojas (encabezado incluido). ¿La 13a entrega MALLAS y ALUMNOS así, o con columnas ya nombradas? [PROP] Así, para no tocar la lectura por encabezado portada.

## Criterios de aceptación
- Dado `fixtures/prediccion-a/` y los parámetros guardados de G-13, cuando se cargan los parámetros, entonces el resultado es igual a G-13 (incluye `null` copiado e `INGRESOS` mezclado) y `mulberry32(12345)` da los tres valores de G-13.
- Dado el mismo fixture, cuando se leen MALLAS y ALUMNOS, entonces mallas, homologaciones, claves, cursos, etiquetas, reemplazos fuera, alumnos, `porCarrera` y `sinCarrera` son iguales a G-14, con el mismo orden.
- Dada la grilla del fixture, cuando se buscan pares incompatibles con y sin «solo servicio», entonces son iguales a G-15; también `max_real` y `cursandoEnMalla_` por alumno.
- Dados los parámetros por defecto, cuando se simula una réplica con `mulberry32(12345)`, entonces filas (siglas, vía HOM y reprobados), carreras por fila, ausentes, saltados y nivel de cada alumno son iguales a G-16.
- Caso límite: con ingresos > 0, `PERIODO_IMPAR` falso, `PROB_DEL_CURSO_REAL` falso y `N_OPTATIVOS` 2, dos réplicas seguidas con el mismo generador dan lo mismo que G-17 (el nivel no se recalcula en la segunda).
- Caso límite en vivo con Node: `numero_`, `carreraDe_`, `opt_faltantes` decimal y semestres negativos o decimales dan lo mismo que el original.

## Verificación de punta a punta
No hay pantalla todavía (16h). La comprobación es de paridad: `node tools/paridad/generar-esperados.js` ejecuta `Prediccion.gs` sin modificarlo sobre `fixtures/prediccion-a/` y escribe G-13…G-17; `cd backend && pytest tests/test_prediccion.py` exige igualdad exacta.

## Entrega
- 2026-12-14, Sesión 14a (rama `sesion-14a-prediccion-nucleo`).
- Archivos: `backend/motor/prediccion/` (4 módulos, el mayor de 303 líneas), `backend/tests/test_prediccion.py`, `test_prediccion_vivo.py` y `apoyo_prediccion.py`, fixtures `legacy_prediccion` y `legacy_prediccion_expr` en `conftest.py`, `fixtures/prediccion-a/`, `tools/paridad/cargar-prediccion.js` y `esperados-prediccion.js` (lo llama `generar-esperados.js`), `tools/paridad/esperados/G-13…G-17.json`.
- Comprobado:
  - `pytest`: 939 pruebas pasan (905 + 34 nuevas). G-13…G-17 con igualdad estricta (orden incluido; un bool nunca es igual a un número).
  - Diferencial en vivo con Node: 60 escenarios al azar en la suite (semilla 20261214) y, una vez fuera de la suite, 1 000 escenarios (semilla 777): 0 diferencias. En esos 1 000 hubo 184 escenarios con `OPT_4CR_3` tomado, 141 con reemplazos HOM y 57 ordenamientos con `NaN` en la prioridad (semestre «Infinity», TimSort de V8).
  - `generar-esperados.js` no cambia G-01…G-12; `run-tests-pf.js` 292/0; `comparar-handoff.js` 112/112.
- Diferencias pendientes: ninguna con el código antiguo. Límite conocido sin prueba: una carrera llamada `__proto__` en ALUMNOS (el original pierde su conteo; aquí también se omite) y claves de `INGRESOS` como `constructor` (el original falla; aquí lanza `TypeError`).
- Revisión independiente: hecha el 2026-12-14 (ver «Revisión»).

## Revisión
2026-12-14, revisión independiente (Claude Code, otro chat) en la rama `revision-sesion-14a`, desde `origin/sesion-14a-prediccion-nucleo` (`6341ee7`). Cambio revisado: `git diff origin/main...HEAD` (main en `589bd9d`). Cada función de `motor/prediccion/` se leyó contra su original en `Prediccion.gs`, y también `esperados-prediccion.js` y `cargar-prediccion.js`. Las sospechas se comprobaron en vivo con Node 22.23.5 mediante un comparador propio fuera del repositorio: arma escenarios a mano y los pasa por `simular` de `esperados-prediccion.js` y por `_simular_py` de `test_prediccion_vivo.py`. Este SPEC solo se usó para saber qué regla es [OBS], [PROP] o [CONF].

### Hallazgos
- **H1 (paridad, corregido).** `simulacion.py`, paso 2 de `simular_alumno`: `ruido.get(clave) or 0` no es `ruido.get(clave) || 0` de JS cuando el ruido es `NaN`, porque en Python `nan or 0` da `nan`.
  - Cuándo pasa: con un `RUIDO_PROB` guardado que no es número (por ejemplo `"abc"`), `(rng()*2-1) * "abc"` da `NaN`. El original lo convierte en 0 y aprueba con la probabilidad del ramo. El motor llegaba a `p = NaN`, `rnd() <= NaN` daba falso y el alumno reprobaba **siempre** lo que cursa. Pasa igual con el ruido del curso real (`PROB_DEL_CURSO_REAL`).
  - Caso: malla ICI con A100 (sem. 1) y B100 (sem. 2, requiere A100), y un alumno que cursa A100. Node toma `B100` en las dos réplicas. Python tomaba `A100` y dejaba A100 en `reprobados`.
  - Alcance: la ventana de parámetros (`guardarParametrosPrediccion`) no deja guardar eso, pero el SPEC acepta los guardados sin validar y el diferencial prueba textos numéricos como `"0.2"`.
  - Corrección: `_o_cero` (veracidad de JS). Prueba nueva `test_ruido_nan_vale_cero_como_en_js` (en vivo con Node; fallaba antes del arreglo). G-13…G-17 no cambian.
- **H2 (paridad en parámetros no validados, documentado, sin corregir).** Si un parámetro guardado numérico es una lista o un objeto de JSON (por ejemplo `RUIDO_PROB: [0.2]`, `{}` o `INGRESOS: {"ICI": [2]}`), el original lo convierte con `Number` (`[0.2]` → 0,2, `{}` → `NaN`) y sigue. El motor lanza `TypeError: numero_js no admite list`.
  - Se reprodujo con `RUIDO_PROB` igual a `{}`, `[1,2]` y `[0.2]`.
  - No se corrige: `numero_js` lanza a propósito ante listas y dicts [PROP, SPEC motor-base], y la ventana del original guarda siempre números.
  - [PROP] Quien entregue los parámetros (API 13b o pantalla 16h) los valida como `guardarParametrosPrediccion`, así que nunca llega una lista. Lo mismo vale para `SEMILLA` en `mulberry32`. Queda como límite conocido, junto a `__proto__` y `constructor`.
- **H3 (V-20, la explicación es correcta pero hay que precisarla).** Se comprobó en el código y en vivo:
  - El sufijo es un índice desde 0. `faltan` se recorta a `N_OPTATIVOS` y las claves `OPT_4CR_i` de la malla llegan a `N_OPTATIVOS − 1`, así que nunca se pide una clave que no exista.
  - Si se toma `_3`, también se tomaron `_0…_2`: los cuatro tienen la misma prioridad (0) y los mismos créditos, y el orden es estable.
  - «`_3` solo entra si el resto suma 7 o menos» es una condición **necesaria**: con los 4 optativos se usan 16 de 23 créditos.
  - Tres precisiones:
    1. «Nunca existe `_4`» vale solo con `N_OPTATIVOS = 4`. Es editable (0 a 10 en la ventana), y con 5 aparece `_4` (comprobado en vivo).
    2. «Los optativos van al final» no es exacto. Su prioridad es 0, la misma que un ramo de semestre `SEMESTRE_TOPE` sin dependientes, y eso incluye un ramo con la celda Semestre vacía, que vale 13. Ese ramo empata y, si estaba antes en los pendientes, se toma antes. Un ramo de semestre mayor que 13 tiene prioridad negativa y va **después** de los optativos. Caso: un alumno con Y (sem. 1, 7 cr.), Z (Semestre vacío, 3 cr.) y X (sem. 14, 1 cr.) toma `Y, Z, OPT_4CR_0…2, X`, y no entra `_3`.
    3. El prerrequisito del optativo no necesita estar aprobado de antes: basta que no quede pendiente después del paso 2. Si el alumno lo cursa y lo aprueba en la simulación, el optativo ya está disponible en esa réplica.
  - Nada de esto cambia la pregunta 1 para Ignacio.
- **H4 (documentación, corregido).** La ficha de la 14b decía que los módulos tenían «hasta 303 líneas». Con el arreglo, `simulacion.py` tiene 308.

### Sospechas no confirmadas (se probaron y dan lo mismo, o no se pudieron reproducir)
Todas se compararon en vivo con Node y dan igual:
- **Pendientes:** el orden al borrar y volver a agregar (un `OPT_4CR_0` en las no aprobadas que además cursa).
- **Nivel:** queda guardado entre réplicas.
- **`opt_faltantes`:** 2,5, −1, `"2,7"` y `"abc"`.
- **Parámetros guardados:** `null` dentro del objeto, `"0.5"`, `"0x10"`, `1e20`, `true`, `"x"`, `[1]`, `"abc"`, `5`, `INGRESOS` como texto o lista, con `__proto__`, `toString` o claves numéricas.
- **Semestres:** −1, −0, 2,5, «Infinity» y `PESO_PRERREQ` 1e400, con 80 disponibles.
- **`simular_ingreso`:** choca antes que `includes`, y los saltados resultan `Y|X` 29 y `X|Y` 1.
- **HOM:** alternativas no dictadas o inexistentes, dos HOM que caen en el mismo curso y una HOM sin alternativas.
- **Claves repetidas en una malla:** solo suman prerrequisitos.
- **`sinCarrera` con nombres del prototipo:** `constructor`, `toString`, `hasOwnProperty` y `__proto__`.
- **`carreraDe_`:** ` `, ` `, `\u0085` y `ꟍ`.
- **`paresIncompatibles_`:** ` `, `﻿`, ` ` y `\n` en los códigos, un guion al inicio, un 0 numérico, astrales y anchos completos en el `sort()`, y bloques repetidos o con espacios.

Diferencias reproducidas sin efecto observable:
- **Nivel −0.** Con semestre `"-0"`, el nivel es `-0.0` en Python y `0` en JS, porque `Map` normaliza −0. Solo se usa en `semestre > nivel`, que da lo mismo, y `JSON.stringify` escribe `0`.
- **Mensajes de error.** El texto de algunas excepciones difiere del de V8: `mallas['constructor'] is not iterable` frente a `malla is not iterable`, y `null` sin «(reading …)». Solo cambia el mensaje; el diferencial solo compara el de MALLAS.

Sin confirmar:
- **Mayúsculas y NFD.** `toUpperCase` y NFD de V8 frente a `str.upper` y `unicodedata` de Python pueden diferir en letras de una versión de Unicode que la otra no tiene. Con Python 3.13 y Node 22 dan lo mismo; con Node 26 no se probó.
- **Orden con `NaN`.** El comparador de prioridad solo deja de ser un orden si se mezclan `NaN` y números, con `semestre ±Infinity` y un multiplicador de ruido exactamente 0, o con `PESO_PRERREQ` infinito. Con solo `±Infinity`, o todos `NaN`, el empate es un orden y `sorted` y V8 coinciden. Los 57 casos «con TimSort» de la sesión eran de ese tipo. El caso mezclado no se ejercitó, y ahí Node 22 y Node 26 pueden dar otro orden (como H8 de catalogo-grilla).

### Huecos de pruebas
- Al diferencial al azar le faltan:
  - escenarios con error, salvo «MALLAS no tiene asignaturas marcadas SI»: no hay columna faltante, grilla ausente (`activo` sin HorariosYSalas), `datos` vacío ni guardados `null`;
  - guardados que no sean objeto (siempre arma un `dict`);
  - `activo=False`, `solo_servicio=False` y `EXTRA` en la réplica (G-15 solo los usa para los pares);
  - `RUIDO_PROB` y `RUIDO_PRIORIDAD` no numéricos (H1);
  - `N_OPTATIVOS` decimal.
- `ser` de `apoyo_prediccion.py` escribe `NaN` e `Infinity` como `None`, e `igual` iguala −0 y 0, así que un nivel `NaN` o `Infinity` no se distingue.
- Los nombres de carrera del prototipo (`constructor`…) en `sinCarrera` solo se probaron en esta revisión, no quedan en la suite.

### Reglas del repositorio
- Motor puro: sin E/S y sin estado global. `POR_DEFECTO` se copia en profundidad y la tabla de incompatibles vive en `Incompatibles`. Módulos de 51 a 308 líneas.
- Solo datos inventados en `fixtures/prediccion-a/`.
- Docstrings con «Origen:» en todas las funciones portadas. Los ayudantes (`_celda`, `_menor_js`, `parse_float_js`, `editables`) no lo llevan.
- Reglas marcadas [OBS], [PROP] o [CONF].
- Nada «mejora» el original.
- G-01…G-12 y `legacy/` sin cambios. `esperados-prediccion.js` es fiel:
  - `REPLICA` es el cuerpo del bucle de las l. 136-154 sin cambios, salvo los nombres preparados. `filas` y `carrerasFila` se crean por réplica, lo que no cambia el resultado de cada una.
  - Cada caso usa un contexto nuevo.
  - En G-15 la mutación de `EXTRA` va después de los pares y no afecta a `max_real`.

### Para la 14b
- `simular_alumno` guarda `nivel` en el dict del alumno. Si la API reutiliza la lista de `leer_alumnos` en otra corrida, con otros parámetros u otra semilla, el nivel queda viejo: el original relee ALUMNOS en cada corrida. Hay que leer de nuevo o copiar los alumnos en cada predicción.
- Validar los parámetros como `guardarParametrosPrediccion` antes de llamar al motor (H2).

### Comprobaciones
- `cd backend && python -m venv .venv && .venv/bin/python -m pip install -e ".[dev]" && .venv/bin/python -m pytest`: 939 pasan en la rama de la sesión y 940 con la prueba de H1.
- `node tools/paridad/generar-esperados.js`: 17 archivos, y `git status` sin cambios.
- `run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js`: 112/112.
- `git diff --stat origin/main -- legacy`: vacío.
- INVENTARIO: 106 + 188 + 144 + 95 + 4 = 537. Las 22 filas de `Prediccion.gs` (16 con paridad y 6 no migrar) cuadran con el código.
- La fila `prediccion/` de ARQUITECTURA y la ficha de la 14b son coherentes. En la ficha se corrigió el número de líneas (H4) y se agregaron los dos puntos de arriba.
