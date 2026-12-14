# SPEC — prediccion: predicción de inscripciones (componente D)

## Encargo
- Funcionalidad y responsable: la predicción de inscripciones (`backend/motor/prediccion/`). Simula qué asignaturas toma cada alumno el semestre siguiente y produce la lista que hoy se escribe en la hoja PREDICCION. Sesión 14a (núcleo) y 14b (optativos en la salida, réplicas y salida), equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md`: **14a · Predicción: paridad y núcleo**, tipo **paridad**.
- Tarjeta del tablero: Sesión 14a — predicción: paridad y núcleo.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación necesita una predicción de qué cursos tomará cada alumno para armar la fotografía (cuántos alumnos chocan, cuántos van a cada paralelo). [CONF Ignacio 2026-12-14] (V-04, A9) La app la genera siempre: la hoja PREDICCION no se importa, y R se guarda junto con ella (V-11).
- Estado: borrador del equipo. Reproduce el comportamiento observado y no cambia reglas. Las preguntas del final son para Ignacio y el equipo.
- Fecha y resultado de la revisión: 2026-12-14, Sesión 14a. Plan aprobado en modo plan. Falta la revisión independiente en otro chat.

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
- Revisión independiente: pendiente (otro chat, solo el cambio, el original y este criterio).
