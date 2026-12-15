# SPEC — fotografia: asignación de alumnos a paralelos, codificación PF1 y estimación por fila

## Encargo
- Funcionalidad y responsable: la fotografía del semestre (`backend/motor/fotografia/`). Dice qué paralelo toma cada alumno simulado. Sesión 7, equipo con Claude Code.
- Tarjeta del tablero: Sesión 7 — fotografía: asignación de alumnos a paralelos.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación quiere saber cuántos alumnos quedan con choques o ventanas con el horario propuesto y cuántos irían a cada paralelo. Para eso, el motor reparte a los alumnos de la predicción entre los paralelos del catálogo. Todo lo que se muestra después sale de esta fotografía: las métricas (Sesión 6), el resumen (Sesión 8), los movimientos (Sesiones 10 y 11) y la estimación por paralelo.
- Estado: borrador del equipo. Reproduce el comportamiento observado y no cambia reglas. Propone el destino de 5 funciones que no son lógica pura. Las preguntas del final son para el equipo e Ignacio.
- Fecha y resultado de la revisión: 2026-12-10, Sesión 7. El plan se aprobó en modo plan. Revisión independiente el mismo día (rama `sesion-7-fotografia`, ver «Revisión» al final): 5 diferencias con Node corregidas (todas fuera de lo que da el catálogo), 3 huecos en las pruebas cubiertos y 2 notas de documentación.

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento de `legacy/apps-script-2026-12-07/PF_Todo.gs`, rarezas incluidas.

Ejemplo observado (escenario B, G-04: réplicas 1, semilla 12345, ventanaIdeal 4, con mejora local; datos inventados). El alumno 2 pide `AAA1001, BBB2002, CCC3003`:
- los cursos se ordenan por cantidad de paralelos, de forma estable: `CCC3003` (1), `AAA1001` (2), `BBB2002` (2);
- el backtracking elige `CCC3003-01`, `AAA1001-02` y `BBB2002-01`, sin choques;
- la fotografía guarda los paralelos en ese orden.

El texto PF1 empieza con `PF1;2;9;AAA1001-01,BBB2002-02,…`, y la fila de ese alumno es `020304`.

Fuera de esta entrega:
- el resumen y su texto o HTML (Sesión 8);
- la vigencia y las huellas de la fotografía (Sesión 9);
- los movimientos y la reubicación (Sesiones 10 y 11): `asignar_alumno` se porta aquí, pero su uso para reubicar se prueba allí;
- la caché de la fotografía (`pfGuardarFotoCache_` y similares);
- la normalización corregida de V-09, la importación, el frontend y el servidor.

## Datos e interfaces
Lógica pura, sin E/S. Las estructuras devueltas conservan las claves camelCase de JS y su orden, como el catálogo y las métricas. Las cifras están en **alumnos simulados**: la interfaz las divide por las réplicas (R).

### Módulos [PROP]
Es un subpaquete desde el inicio, como `catalogo/` y `metricas/`. Todo se importa desde `motor.fotografia`.

| Módulo | Contenido |
|---|---|
| `fotografia/asignacion.py` | `cursos_por_alumno`, `construir_fotografia`, `asignar_alumno`, `backtrack`, `busqueda_local` |
| `fotografia/codificacion.py` | `codificar_fotografia`, `decodificar_fotografia` (formato PF1) |
| `fotografia/estimacion.py` | `estimaciones_por_fila` |

`motor/catalogo/ocupacion.py` gana dos ayudantes públicos, sacados del código que ya tenía y sin cambiar su comportamiento:
- `sumar_ocupacion`, que antes era `_sumar`: `ocupacion[p] = (ocupacion[p] || 0) + signo`;
- `claves_texto`, que antes estaba dentro de `cambiar_ocupacion`: pasa a texto las claves de una ocupación que llega de fuera y lanza `ValueError` si dos chocan.

### Entradas y salidas
- `cursos_por_alumno(datos_matricula, catalogo, config)`: `datos_matricula` es la matriz de PREDICCION **ya armada**. La fila 0 es el encabezado y se salta. Cada fila da una lista de asignaturas del catálogo, sin repetir y en el orden de la celda. [OBS] La celda se lee por posición (`fila[1]`, asignaturas separadas por coma). Con V-02 [CONF Ignacio 2026-12-10], la importación lee el XLSX por encabezado y entrega al motor esta misma matriz: la asignatura en la columna 1. El motor no cambia.
- `construir_fotografia(cursos, catalogo, config)` → `{"fotografia": [[paralelo, …], …], "ocupacion": {paralelo: alumnos}}`.
  - Hay una lista por alumno, en el orden de las asignaturas ya ordenadas (no en el de la celda).
  - La ocupación trae todos los paralelos del catálogo, en el orden de JS.
- `asignar_alumno(crudos, curso_paralelos, bloques_por_paralelo, ocupacion, config, rnd)` → la lista de paralelos del alumno. Suma al alumno en `ocupacion`, en el sitio. Es la pieza que reutiliza la reubicación.
- `backtrack(cursos, curso_paralelos, bloques_por_paralelo, ocupacion)` → `{"choques", "path"}`: lo que deja el original en `mejor`.
- `busqueda_local(cursos, asignacion, conteos, ocupacion, curso_paralelos, bloques_por_paralelo, ventana_ideal, rnd)` modifica `asignacion`, `conteos` y `ocupacion` en el sitio.
- `codificar_fotografia(fotografia)` → texto PF1 y `decodificar_fotografia(texto)` → fotografía, o `None` donde JS da `null`.
- `estimaciones_por_fila(paralelos_en_hoja, ocupacion, replicas)` → `{"valores": [[n] o [""]], "conDato", "fuera"}`.

### Formato PF1 [OBS]
`PF1;<ancho>;<n alumnos>;<paralelos separados por coma>\n<fila>,<fila>,…`.
- Cada fila es la concatenación de los índices de sus paralelos en base 36 (minúsculas), rellenados con ceros a `ancho` caracteres.
- `ancho` es 2 si hay hasta 1 296 paralelos distintos (36²) y 3 si hay más.
- Ejemplo (runTestsPF, l. 6048): `[["ICI1111-01","ICI2222-02"],[],["FIN100-14-06"]]` → `PF1;2;3;ICI1111-01,ICI2222-02,FIN100-14-06\n0001,,02`.

## Funciones antiguas que cubre

| Función | Origen | Destino | Estado |
|---|---|---|---|
| `pfCursosPorAlumno_` | PF_Todo.gs:357 | `fotografia/asignacion.py › cursos_por_alumno` | se porta |
| `pfConstruirFotografia_` | PF_Todo.gs:381 | `fotografia/asignacion.py › construir_fotografia` | se porta |
| `pfAsignarAlumno_` | PF_Todo.gs:402 | `fotografia/asignacion.py › asignar_alumno` | se porta |
| `pfBacktrack_` | PF_Todo.gs:485 | `fotografia/asignacion.py › backtrack` | se porta |
| `pfBusquedaLocal_` | PF_Todo.gs:519 | `fotografia/asignacion.py › busqueda_local` | se porta |
| `pfCodificarFotografia_` | PF_Todo.gs:3522 | `fotografia/codificacion.py › codificar_fotografia` | se porta |
| `pfDecodificarFotografia_` | PF_Todo.gs:3544 | `fotografia/codificacion.py › decodificar_fotografia` | se porta |
| `pfEstimacionesPorFila_` | PF_Todo.gs:3182 | `fotografia/estimacion.py › estimaciones_por_fila` | se porta |
| `pfSugerenciaReplicas_` | PF_Todo.gs:2561 | `backend/app/` (Sesión 13) | [PROP], ver abajo |
| `pfFijarMejoraLocal_` | PF_Todo.gs:2603 | `backend/app/` (Sesión 13) | [PROP] |
| `pfRegenerarFotografia` | PF_Todo.gs:3344 | no migrar (menú de Sheets) | [PROP] |
| `pfTextoReplicas` | PF_Todo.gs:3450 | no migrar (panel; V-11) | [PROP] |
| `pfCambiarReplicas` | PF_Todo.gs:3456 | no migrar (panel; V-11) | [PROP] |

### Destino de las 5 funciones que no son lógica pura [PROP]
- **`pfSugerenciaReplicas_` → `backend/app/` (Sesión 13).**
  - Lee la hoja PREDICCION (cuántas filas tiene) y la meta de la fotografía guardada (las réplicas anteriores). Propone R (la anterior, o 20) y arma el texto «PREDICCION tiene N filas: con R réplicas son X alumnos por semestre».
  - Con V-11 [CONF Ignacio 2026-12-10], R sale de la predicción y nadie lo propone ni lo escribe, así que la sugerencia y su texto dejan de tener uso.
  - Su único cálculo, `filas / R` con `fmt`, ya está portado (`motor.formato.fmt`).
  - La importación (Sesión 13) obtendrá R de la predicción y lo guardará con el escenario. Por eso no se porta por paridad.
  - Esto se aparta de la nota de la fila («se sigue portando por paridad»): ver la pregunta 2.
- **`pfFijarMejoraLocal_` → `backend/app/` (Sesión 13).** Guarda `usarBusquedaLocal` en la configuración y la relee. En la web, eso es la configuración del escenario en memoria (D3/V-14). La única lógica (no guardar si no es un bool o si no cambió) es una comparación, sin resultado que medir.
- **`pfRegenerarFotografia` → no migrar (menú de Sheets).**
  - Encadena preguntas de la interfaz (`ui.alert`), `pfFijarMejoraLocal_`, `pfRegenerarFotografia_` y el mensaje final.
  - En la web lo reemplaza el endpoint «regenerar» (Sesión 13), que llama a `construir_fotografia` con la configuración del escenario.
  - El texto del mensaje (réplicas, FO, choques por semestre) es del resumen (Sesión 8, `pfTextoModo_`).
- **`pfTextoReplicas` y `pfCambiarReplicas` → no migrar (panel).** Muestran la ayuda de R y permiten cambiarlo sin regenerar. Con V-11 la interfaz no pide R ni lo cambia. `pfLeerReplicas_`, que valida R, ya está portada (`leer_replicas`), por si la importación la necesita.

## Reglas y decisiones abiertas
Todas son obligatorias por paridad. Estados: [OBS] comportamiento observado en el código · [PROP] propuesta del equipo · [CONF] decisión de Ignacio.

### R-FOT-01 Determinista [OBS]
Con la misma predicción, el mismo catálogo, la misma configuración y la misma semilla sale la misma fotografía.
- Se usa **un solo** generador, `mulberry32(cfg.semilla)`, para todos los alumnos, en el orden de la predicción.
- Solo lo consume `barajar`, dentro de la mejora local: `len(cursos) − 1` números por alumno con cursos. Con `usarBusquedaLocal` falso no se consume ninguno. Por eso, activar o desactivar la mejora local cambia el azar de los alumnos siguientes (HANDOFF §5.6.2).

### R-FOT-02 Un paralelo por asignatura con paralelos [OBS]
Cada alumno recibe un paralelo por cada asignatura que tiene paralelos en el catálogo; las demás se ignoran. Un alumno sin ninguna queda con `[]` (sin carga) y no consume números aleatorios. Algoritmo (§5.2, comprobado con G-04/G-05):
1. Los cursos con `cursoParalelos[c]` no vacío se ordenan de forma **estable** por cantidad de paralelos («variable más restringida primero»).
2. Backtracking: los paralelos de cada curso se ordenan de forma **estable** por `ocupacion[p] || 0` («valor menos cargado primero»). Los choques se cuentan bloque a bloque contra los ya ocupados, incluidos los del mismo paralelo. Se poda con `choques + nuevos >= mejor`. El mejor empieza en `Infinity`, así que la primera rama completa siempre gana. Solo la reemplaza una con **menos** choques.
3. Se suma el alumno a la ocupación y se arman los conteos por bloque (35).
4. Si `usarBusquedaLocal` es verdadero, se aplica la mejora local (R-FOT-03).
5. Se devuelven los paralelos en el orden de los cursos ordenados.

### R-FOT-03 La mejora local nunca agrega choques [OBS]
- Recorre los cursos del alumno en un orden barajado y prueba los otros paralelos del curso, **en el orden del catálogo** (no por ocupación).
- Descarta un candidato si alguno de sus bloques 0–34 ya tiene una clase (así nunca agrega choques).
- Acepta el primero que baja **estrictamente** la ventana penalizada del alumno (`ventana_de_conteos`, `<`). Si no acepta ninguno, deshace los conteos.
- Repite mientras haya alguna mejora. Puede desbalancear los paralelos (`PF_TEXTO_MEJORA_LOCAL`).
- Comprobado: runTestsPF l. 6149-6150 sobre `pfFixture_`.

### R-FOT-04 Réplicas [CONF Ignacio 2026-12-10] (V-11)
- R se toma automáticamente de la predicción y la interfaz no lo pide.
- La fotografía no depende de R: un alumno simulado es una fila de PREDICCION.
- R solo divide lo que se muestra (`estimaciones_por_fila`, el resumen).
- Antes [OBS]: R lo declaraba quien regeneraba (1–1000), sin validarlo contra PREDICCION.

### Estimación por fila (R-GUA-04) [OBS] y su uso con V-22
- `estimaciones_por_fila` da, por cada fila de la hoja de cursos, `[Math.round(ocupación / R)]`. Si el paralelo normalizado no está en la ocupación (como clave propia), da `[""]`.
- `conDato` cuenta las filas con dato. `fuera` lista los paralelos con ocupación > 0 que no están en la hoja, ordenados con `sort()` de JS (por unidades UTF-16).
- `replicas` falso (0, `None`, `""`) vale 1.
- Ejemplo de runTestsPF, l. 6083: `ICD1341-1` con 580 alumnos simulados y R = 20 → 29.
- **Cómo se usará (V-22 [CONF Ignacio 2026-12-10]).** La columna Est. deja de ser necesaria: la app calcula la estimación de cada paralelo con este mismo redondeo, `redondear_js(ocupacion[p] / R)`. Esa cifra la mostrarán el resumen (Sesión 8) y la vista de paralelos.
- La forma «una fila por fila de CursosYProfes» solo sirve si se exporta esa hoja (exportación, Sesión 12, V-16). Por eso se porta completa y con paridad, pero el resumen no necesita llamarla.

### Configuración usada (HANDOFF §7.4)
| Clave | Por defecto | Estado | Efecto aquí |
|---|---|---|---|
| `semilla` | 12345 | [OBS] | Semilla del único `mulberry32`. Se lee como `semilla >>> 0`. Si falta, vale 0. |
| `usarBusquedaLocal` | `true` | [OBS] | Se lee con la veracidad de JS (`0`, `""`, `NaN` y `None` la apagan). Si es verdadero, se aplican la mejora local y `barajar`. |
| `ventanaIdeal` | 4 | [OBS] | Umbral de la ventana penalizada en la mejora local (`umbral_ventana`: `""`, 0 o un negativo valen 4). |
| `corregirSiglasConGuion` | `false` | [OBS] | Parámetro `corregir` de `normalizar_curso` en `cursos_por_alumno`, con la veracidad de JS (B-01; V-09 pendiente). |

Sin configuración (`None`), se usa `config_por_defecto()`. Una clave ausente es undefined en JS.

### Diferencias JS/Python resueltas en la traducción [OBS] (comprobadas en Node)
- **Máscaras de bloques.** El original usa dos enteros de 32 bits (`lo` para 0–31 y `hi` para 32–34) porque los operadores de bits de JS truncan a 32 (B-20). Aquí hay un solo `int` de Python. Una ranura reproduce lo que hace JS con cada bloque `b`:
  - si `Number(b) < 0` o `≥ 35`, se salta;
  - si es `NaN` (el filtro `b < 0 || b >= 35` no lo detiene, `b < 32` es falso y `NaN − 32` desplaza 0), cuenta como el **bloque 32**;
  - si es decimal, se trunca (`1.5` es el 1, `33.7` es el 33);
  - `null` y `-0` son el 0.
  - Comprobado en Node: `NaN` frente a 32, `1.5` frente a 1 y `33.7` frente a 33 chocan. El `NaN` puede venir del catálogo (P-01, H8 de la Sesión 5).
- **Recursión.** `pfBacktrack_` es recursivo; aquí hay una pila explícita con el mismo orden de visita y la misma poda contra el mejor de ese momento. No depende del límite de recursión de Python: se prueba con un alumno de 1 500 cursos.
- **`path`.** El original copia el camino con `for…in` en cada nivel. Aquí se arma en la hoja, recorriendo las posiciones en orden: es el mismo diccionario, con las claves de índice entero primero como en JS (revisión, H1), y un curso repetido queda con el último paralelo, como `np[curso] = idp`.
- **Órdenes estables.** El `sort` de V8 es estable y `sorted` de Python también. Las claves son enteros (largo de la lista, ocupación), así que los empates conservan el orden del catálogo. Una ocupación de texto se convierte con `Number()`, como la resta de JS. Si da `NaN` (el orden dependería de V8), se lanza `NotImplementedError`; es inalcanzable con la ocupación del motor.
- **Claves del prototipo.** `cursoParalelos[c] && cursoParalelos[c].length`: para un curso que es clave de `Object.prototype` y no es propia, JS encuentra una función.
  - Las que tienen `length ≥ 1` (`constructor`, `hasOwnProperty`, `isPrototypeOf`, `propertyIsEnumerable`, `__defineGetter__`, `__defineSetter__`, `__lookupGetter__`, `__lookupSetter__`) pasan el filtro, y `pfBacktrack_` lanza `TypeError: cursoParalelos[curso].slice is not a function`. Aquí también se lanza `TypeError`.
  - `toString`, `valueOf` y `toLocaleString` (largo 0) y `__proto__` (sin largo) se ignoran.
  - Desde `cursos_por_alumno` es inalcanzable: `vistos[curso]` también hereda del prototipo, así que esos cursos nunca se agregan.
  - Un paralelo del prototipo en `bloquesPorParalelo` o en la ocupación, si no es clave propia, lanza `NotImplementedError`. Es inalcanzable: el catálogo no pone esos paralelos en `cursoParalelos`.
- **Claves de texto.** `asignacion`, `path` y las búsquedas en `cursoParalelos` usan `clave_js`. Una ocupación que llega de fuera con claves no de texto se convierte en el sitio (`claves_texto`, convención de la Sesión 5).
- **`if (!idp) continue`** y `if (asignacion[c])`: veracidad de JS (un paralelo `""` no se asigna).
- **Conteos con bloques raros** en la mejora local: `counts[b] > 0` solo mira un índice entero 0–34 escrito de forma canónica, igual que `sumar_bloques`. Un decimal o un `NaN` nunca choca ni suma; en JS crea una propiedad `NaN` que no se lee.
- **PF1, `p in ids` con el prototipo.** Un paralelo `constructor` no entra en la lista: su código es `ids.constructor.toString(36)`, el texto de la función, que se pega entero en la fila. `__proto__` escribe `[object Object]`. Se reproduce con `objeto_js.PROTOTIPO`.
- **PF1, `lista.join(",")`**: `None` se escribe como `""`, y un número como en JS.
- **PF1 con más de 46 656 paralelos** (36³): el ancho sigue en 3 y el código 46 656 sale con 4 caracteres (`1000`). La decodificación lee de a 3 y devuelve **otra** fotografía, sin dar `null`. Se reproduce. Ver la pregunta 4.
- **PF1 vacía**: `[]` → `"PF1;2;0;\n"`, que al decodificarla da `null`, porque `"".split(",")` tiene un elemento y no 0. `[[]]` va y vuelve bien.
- **`decodificar_fotografia`**:
  - `!texto` → `None`. Una lista o tupla → `None` (`slice` da un arreglo, nunca igual a `"PF1;"`). Otro valor que no es texto → `TypeError`, como `.slice is not a function`.
  - `indexOf`, `slice` y `substr` cuentan unidades UTF-16. Sin `\n`, `salto` es −1 y se reproduce lo que hace JS.
  - `Number(cab[i])` de JS: si falta, `NaN`.
  - `parseInt(x, 36)` de JS: salta los espacios iniciales de `trim`, acepta un signo y toma el prefijo válido más largo. Sin ninguno da `NaN`, y `lista[NaN]` es undefined → `None`. `"-0"` es el índice 0. Python `int(x, 36)` lanzaría.
  - Un `ancho` decimal se trunca en cada `substr`. Un `ancho` ≤ 0 o `NaN` da `None` en la primera fila no vacía.
  - Un paralelo con `;` sobrevive, porque la cabecera vuelve a unir con `;`. Uno con `,` se parte en dos.
- **`estimaciones_por_fila`**:
  - `ocupacion.hasOwnProperty(id)` mira solo las claves propias; `usados[p]`, en cambio, hereda del prototipo, así que un paralelo `constructor` nunca entra en `fuera`.
  - `ocupacion[p] > 0` sigue la comparación de JS (`"5"` > 0 es verdadero; `None` y `NaN`, no).
  - `fuera.sort()` sin comparador ordena por unidades UTF-16 (`"10"` < `"Zeta"` < `"alfa"` < `"Ábaco"`). Aquí la clave es `s.encode("utf-16-be")`, no el orden de código de Python, que difiere con caracteres fuera del plano básico.
  - `Math.round(x / R)` es `redondear_js(numero_js(x) / numero_js(R))`, con `NaN` y ±∞ como en JS.

### Preguntas para el equipo e Ignacio
1. (Ignacio y equipo, V-11 y Sesiones 13–14) R se toma «automáticamente de la predicción». ¿De qué dato sale al importar una PREDICCION ya hecha? Por ejemplo, el parámetro de réplicas de ParametrosPrediccion (`N_SIMULACIONES`, hoy 20) o una columna o celda del archivo importado. Hoy el código no lo puede deducir de las filas, porque un alumno simulado es una fila. **Respondida (2026-12-14, HANDOFF V-04 y V-11):** no hay celda de la planilla que guarde R; la app guarda R junto con la predicción que genera, y la hoja PREDICCION no se importa [CONF Ignacio 2026-12-14]. La pregunta por la predicción importada deja de aplicar. Sesión 14b.
2. (Equipo) La nota del 2026-12-10 dice que `pfSugerenciaReplicas_` «se sigue portando por paridad», pero esa función lee la hoja y la fotografía guardada para proponer un R que la interfaz ya no pide. Se propone no portarla (destino `backend/app/`, donde la importación fija R). ¿De acuerdo? **Respondida (2026-12-15, equipo):** no se porta; R sale de la predicción. Sesión 13b.
3. (Ignacio) Una celda de bloque rara (por ejemplo `Lu constructor`) deja un bloque `NaN` en el paralelo. El reparto lo cuenta como si fuera Vi 9-10 (bloque 32): puede evitar un paralelo de ese bloque por un choque que no existe. La mejora local y las ventanas lo ignoran. Hoy se reproduce. ¿La importación debería saltar esa fila con aviso, como las fechas (V-03)? **Respondida (2026-12-14, HANDOFF V-03):** sí; un error en el bloque horario salta la fila completa, con aviso [CONF Ignacio 2026-12-14]. El motor conserva el comportamiento antiguo por paridad; lo aplica la importación (Sesión 13a).
4. (Equipo) El formato PF1 falla sin avisar con más de 46 656 paralelos distintos: decodifica otra fotografía. Es inalcanzable con el horario real (cientos de paralelos), pero si la versión web lo usa para la caché o la persistencia (D3/V-14), ¿se valida el tamaño o se usa otro formato? **Respondida (2026-12-15, equipo):** PF1 no se usa para guardar; el escenario se guarda como JSON. Sesión 13b.

## Criterios de aceptación
1. Dados el escenario B, réplicas 1, semilla 12345 y ventanaIdeal 4, con y sin mejora local, cuando se construye la fotografía en Python (catálogo, cursos por alumno y fotografía), entonces el texto PF1 y la fotografía son iguales con `==` a G-04 y G-05.
2. G-08 de punta a punta: con esa fotografía de Python, las 5 cifras de `razones` son iguales con `==` y el estado es el de G-06/G-07.
3. Los asertos de runTestsPF sobre estas funciones se cumplen: l. 5729-5739 (cursos, sin choques, con carga, misma semilla), 6049-6053 (PF1), 6083-6085 (estimación), 6111 (cursos con filtro) y 6147-6150 (sin mejora local).
4. Caso límite: en grillas inventadas con varias semillas, con y sin mejora local, la fotografía y la ocupación (JSON con orden) son las de Node. Las grillas incluyen alumnos sin cursos, cursos sin paralelos, paralelos sin bloques, choques inevitables, empates de ocupación, bloques fuera de 0…34, decimales y `NaN`. La codificación va y vuelve igual que en Node, y los textos PF1 malformados dan lo mismo que en Node.
5. `motor/` sigue sin E/S y cada módulo tiene menos de 400 líneas. Ningún G-xx ni ninguna prueba de las Sesiones 3 a 6 cambia, salvo la fotografía de `test_metricas_fo.py`.

## Verificación de punta a punta
- `cd backend && .venv/bin/python -m pytest -rs`: todo en verde, nada omitido. Las comparaciones en vivo necesitan `node`.
- `node tools/paridad/run-tests-pf.js` sigue en 292 afirmaciones y 0 fallas.
- G-08 ya es de punta a punta: grilla y predicción del escenario B → catálogo → cursos → fotografía → ocupación → estado → FO, todo en Python.

## Entrega
- 2026-12-10, Sesión 7: `cd backend && .venv/bin/python -m pytest -rs` dio **426 pruebas en verde**, ninguna omitida. Son las 322 anteriores más 104 nuevas:
  - 53 en `tests/test_fotografia.py` y 42 en `tests/test_fotografia_pf1.py`;
  - 1 en `test_metricas_fo.py`: la fotografía de `runtests_js` es la de Python;
  - 8 de `test_motor_puro.py`, que revisa los 4 módulos nuevos.
  - Python 3.13.18 y Node 22.23.5 (V8 12.4), en Linux. Se cumplen los criterios 1 a 5.
- G-04 y G-05: el texto PF1 y la fotografía son iguales con `==`. G-08 es de punta a punta: las 5 cifras con `==`, y el estado de G-06/G-07 no cambia.
- runTestsPF en pytest: l. 5729-5740, 6049-6053, 6083-6086, 6099-6111 y 6147-6150.
- En vivo con Node (JSON con orden):
  - 14 catálogos inventados × 4 semillas × con y sin mejora local × 2 ventanas ideales (224 fotografías), más un caso de empates de ocupación y choques inevitables. Los catálogos tienen 3 bloques `NaN`, 19 decimales, 9 fuera de 0…34, 2 de texto, 15 alumnos `None` y 5 cursos sin paralelos. En las 56 combinaciones de catálogo y semilla, la mejora local cambia la fotografía y hay choques.
  - 11 casos de máscara de `pfBacktrack_`.
  - Las 12 claves del prototipo en `pfAsignarAlumno_`.
  - 1 500 cursos en `pfBacktrack_`.
  - 3 matrices de matrícula (14 filas raras) × 5 valores de `corregirSiglasConGuion`.
  - 13 fotografías de ida y vuelta, más una de 46 660 paralelos.
  - 48 textos PF1 malformados y 8 entradas que no son texto.
  - 15 casos de `pfEstimacionesPorFila_`.
  - Ningún caso ordena con `NaN`, así que no dependen de la versión de V8 (H8).
- Mutaciones a mano: 13 en total, todas detectadas y revertidas.
  - Detectadas por una prueba que falla: poda `>`, sin ordenar por ocupación, `NaN` como bloque 0, decimal hacia arriba, deshacer los conteos siempre, sin barajar, cursos en orden inverso, paralelos en orden inverso, relleno de 3 a 2, `sort` por código de Python y `usados` sin prototipo.
  - Con `<=` en la mejora local, el `while mejora` no termina: la prueba cuelga.
  - Sin el signo de `parseInt`, ninguna prueba fallaba al principio. Se agregó el caso `"PF1;2;1;a,b\n-1"` y ahora falla.
- Rendimiento, con una grilla inventada de 60 asignaturas, 1–4 paralelos cada una y 2 000 alumnos de 3 a 7 cursos (misma fotografía en los dos lenguajes):

  | | Python 3.13 | Node 22 |
  |---|---|---|
  | Con mejora local | 0,96 s | 0,13 s |
  | Sin mejora local | 0,18 s | 0,04 s |

  - Es razonable para regenerar (menos de 1 s) y no se optimizó.
  - Es unas 7 veces más lento que Node, y eso pesa en la verificación completa (R-MOV-06), que arma una fotografía por destino (35 destinos ≈ 35 s frente a ≈ 5 s). Queda anotado para D2/V-13.
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
- `legacy/`, `tools/paridad/esperados/`, `backend/app/` y `frontend/` no cambian. De las pruebas anteriores solo cambia `test_metricas_fo.py`.
- Diferencias pendientes con el código antiguo: los casos inalcanzables que lanzan `NotImplementedError` (paralelos del prototipo que no son claves propias y ocupación no numérica), descritos arriba.
- Revisión independiente (2026-12-10, misma rama): ver la sección siguiente.

## Revisión
2026-12-10, revisión independiente de `1f2c052..86febee` contra `PF_Todo.gs` ejecutado en Node (`tools/paridad/cargar-legacy.js`), sin dar por buenos el SPEC ni PROGRESO. Python 3.12.2 y Node 22.17.0 (V8 12.4), en macOS.

**Método.** Un comparador diferencial llama a las 8 funciones en Node y en Python con los mismos datos y compara el JSON con orden de claves. Los valores especiales van marcados (`NaN`, `-0`, `±Infinity`), así que no se confunden con `null` ni con `0` (`json_js` de las pruebas no los distingue). Lotes al azar, con datos inventados:
- 20 000 fotografías: bloques `NaN`, `-0`, decimales (31,2; 33,7; 34,9), negativos, ≥ 35, `null`, `true`, texto (`"5"`, `"abc"`, `" 7 "`, `"0x3"`, `"1e1"`) y repetidos dentro de un paralelo; cursos con nombre de índice entero, de prototipo y desconocidos; alumnos `None` y sin cursos; semillas raras (`"99"`, 12,9, −7, 2³² + 1, `NaN`, `None`); `usarBusquedaLocal` y `ventanaIdeal` con la veracidad de JS.
- 20 000 llamadas directas a `backtrack` (ocupación con empates, de texto, `null`, `""`, `true`, `-0`, ±∞; cursos repetidos) y 20 000 a `asignar_alumno` con ocupación de fuera.
- 8 000 llamadas directas a `busqueda_local`, devolviendo también el número aleatorio siguiente, y 8 000 a `cursos_por_alumno` con filas raras.
- 45 000 casos PF1 (textos casi válidos, entradas que no son texto, codificación con prototipo, `None`, números y astrales) y 20 000 textos con cabecera coherente: espacios Unicode, signos, mayúsculas, `\u2028`, astrales y anchos `2.7`, `0x2` o `2e0` (9 299 decodifican).
- 20 000 casos de `estimaciones_por_fila`: R `0`, `"0"`, `NaN`, `"abc"`, `""`, −2, `" 2 "`, ∞, `-0`; ocupación de texto, `null`, `NaN`, `-0`; claves astrales para el `sort`.

### Hallazgos
- **H1 [corregido]** `backtrack`: `path` no seguía el orden de claves de JS. Con cursos de nombre de índice entero, JS los pone primero.
  - Entrada: `backtrack(["10", "B", "5"], {"10": ["X-01"], "B": ["B-01"], "5": ["Y-01"]}, {}, {})`.
  - Node: `path` = `{"5": "Y-01", "10": "X-01", "B": "B-01"}`. Python: `{"10": "X-01", "B": "B-01", "5": "Y-01"}`.
  - Los valores eran iguales y la fotografía no cambiaba: solo el dict devuelto. Hubo 8 029 casos de 20 000. Un curso así es posible (`1234567` está en las pruebas).
  - Corrección: `ordenar_claves(path)` en la hoja. Prueba nueva: `test_revision_h1_path_en_el_orden_de_js`.
- **H2 [corregido]** `asignar_alumno` con una ocupación de claves `int` las pasaba a texto sin reordenarlas, si el alumno no agregaba paralelos nuevos.
  - Entrada: ocupación `{"A-01": 2, 10: 0, 5: 1}`, curso `A` con `["5", "10"]`.
  - Node: `{"5": 1, "10": 1, "A-01": 2}`. Python: `{"A-01": 2, "10": 1, "5": 1}`.
  - La prueba de la sesión (`{5: 3, "A-01": 2}`) pasaba porque la clave `int` ya iba primero.
  - Corrección: también se reordena si alguna clave no era texto, como `cambiar_ocupacion`. Prueba: `test_revision_h2_…`.
- **H3 [corregido]** `backtrack` lanzaba `NotImplementedError` con un curso de un solo paralelo si su ocupación no era numérica (`"abc"`) o si el paralelo era del prototipo y no era clave propia (`constructor`). JS no llama al comparador del `sort` con un elemento.
  - Entrada: `backtrack(["A"], {"A": ["A-01"]}, {"A-01": [1]}, {"A-01": "abc"})`.
  - Node: `{"choques": 0, "path": {"A": "A-01"}}`. Python: `NotImplementedError`.
  - Corrección: solo se ordena con 2 paralelos o más. Con 2 o más y un `NaN`, se sigue lanzando, porque el orden depende de V8. Prueba: `test_revision_h3_…` (2 casos).
- **H4 [corregido]** `bloquesPorParalelo[p]` que no es lista. Con un número o un bool, Python lanzaba `TypeError` (`list(5)`). Con un dict, leía sus claves como bloques: `"x"` es `NaN`, o sea, el bloque 32. JS no recorre nada, porque esos valores no tienen `length`.
  - Entrada: `A-01` con bloques `5` y `B-01` con `[1, 32]`.
  - Node: `[["A-01", "B-01"], …]`. Python: `TypeError`. Con `{"x": 3}`, Python elegía `B-02`.
  - Corrección: `_bloques` usa `_elementos`, que ya reproducía `length` (un texto da sus letras, como en JS). Prueba: `test_revision_h4_…` (4 casos).
- **H5 [corregido]** `estimaciones_por_fila` con la clave propia `hasOwnProperty` en la ocupación: en JS tapa el método, y `ocupacion.hasOwnProperty(id)` lanza `TypeError` en la primera fila con paralelo. Python devolvía valores.
  - Entrada: `(["ICD1341-1"], {"hasOwnProperty": 3, "ICD1341-01": 5}, 1)`. Node: `TypeError`. Python: `[[5]]`.
  - Con todas las filas vacías no lanza, en ninguno de los dos. Es inalcanzable desde el catálogo: comprobado que la celda `hasOwnProperty-` no entra en `pfFixture_`.
  - Corrección: se lanza `TypeError` igual que en JS. Prueba: `test_revision_h5_…` (3 casos).
- **H6 [pruebas, corregido]** La mutación «`hasOwnProperty` con prototipo» (`p in ocupacion` → también `constructor`, `toString`…) no fallaba. Una fila de la hoja sí llega a una clave del prototipo: `normalizar_paralelo("constructor-")` da `"constructor"`. Se agregaron 2 casos en vivo a `_ESTIMACIONES`.
- **H7 [pruebas, corregido]** La mutación «`"03"` cuenta como el índice 3 en la mejora local» no fallaba. Ningún catálogo de las pruebas tenía un bloque de texto con cero inicial. Prueba nueva, `test_revision_h7_…`: en JS, `B-02` (`["03", 4]`) no choca con `A-01` (`[3]`) y se acepta.
- **H8 [pruebas, corregido]** La mutación «barajar también sin mejora local» no fallaba. Sin mejora local nadie más usa el generador dentro de la fotografía, así que no se veía. R-FOT-01 dice que entonces no se consume ninguno, y lo notaría la reubicación, que comparte `rnd`. Prueba nueva, `test_revision_h8_…`: el número siguiente a cada `asignar_alumno`, con y sin mejora (`True`, `False`, `0`, `""`), es el de Node.
- **H9 [documentación, corregido]** La pregunta 3 y la HOJA-DE-RUTA decían que un bloque `NaN` cuenta como «Vi 13-14». El bloque 32 es **Vi 9-10**: Node da `pfEtiquetaBloque_(32)` = `"Vi 9 - 10"`, y HANDOFF dice Vi 13-14 = 34. Corregido en los dos.
- **H10 [documentación]** `pfSugerenciaReplicas_`: su texto usa `pfMiles_(filas)` además de `fmt(filas / R)`. Las dos ya están portadas (`miles`, `fmt`). No cambia la propuesta.

Anotado sin cambio (inalcanzable desde el catálogo y la matriz de matrícula, o decisión anterior):
- Una celda de matrícula o un bloque que es una lista (`["ICI1111"]`, `[5]`): JS los convierte (`String`, `Number`), y Python lanza `TypeError` en `texto` y `numero_js`. Es la decisión [PROP] de la Sesión 3 (SPEC motor-base). Fueron 213 de 8 000 casos de `cursos_por_alumno`, todos por esa celda.
- `cursoParalelos[c]` como objeto con `length` (`{"length": 1, "0": "A-01"}`): JS lanza en `.slice()`, y Python no lo toma por lista y lo ignora.

### Bien, sin cambios
- **Azar.** Un solo `mulberry32` para todos los alumnos. Solo `barajar` lo consume, y solo con `usarBusquedaLocal` verdadero; un alumno sin cursos o con un curso no consume ninguno. No hubo diferencias en los 8 000 casos que devuelven el número siguiente.
- **Pila frente a recursión.** Coinciden el orden de visita, la poda `>=` contra el mejor de ese momento, el último paralelo para un curso repetido y los alumnos sin cursos.
- **Máscaras.** El `int` coincide con `lo`/`hi` en todos los bloques raros, también 31,x, 34,x y los repetidos.
- **Órdenes estables y mejora local.** Coinciden los empates, la ocupación de texto o `null` y los cursos con el mismo número de paralelos. En la mejora local coinciden el `<` estricto, los candidatos en el orden del catálogo, deshacer los conteos, el `while (mejora)` y los bloques raros en `counts`.
- **Claves del prototipo** en los 8 puntos (`cursoParalelos`, `bloquesPorParalelo`, `ocupacion`, `path`, `asignacion`, `vistos`, `ids`, `usados`). En `path` y `asignacion` nunca se lee una heredada: la primera rama del backtracking siempre llega a la hoja y asigna todos los cursos.
- **PF1.** `parseInt`, `substr`, `indexOf`, `split` y `Number()` dan lo mismo que JS, sin una sola diferencia en 65 000 casos. Lanza o da `None` en los mismos casos.
- **Estimación.** `replicas || 1`, `> 0` de JS y `fuera.sort()` por unidades UTF-16 coinciden en 20 000 casos.
- **`catalogo/ocupacion.py`.** `sumar_ocupacion` y `claves_texto` son una extracción literal (`git diff`). Las pruebas de la Sesión 5 siguen pasando.
- **Pruebas.** G-04, G-05 y G-08 usan las llamadas de `escenario()` de `generar-esperados.js`: `config()`, catálogo, cursos, fotografía, `pfOcupacionCompleta_`, estado y `pfRazones_`. Todos los asertos de runTestsPF (desde la l. 5696) que llaman a estas 8 funciones están en pytest (grep): l. 5730, 5734-5735, 5740, 6049, 6050-6052, 6053, 6085-6086, 6112 y 6149-6150.
- **V8.** Las pruebas en vivo pasan catálogos ya armados, sin `sort` con `NaN`, así que no dependen de la versión de V8. Pasan con Node 22 (V8 12.4), igual que en la sesión.
- **Documentación.** El destino [PROP] de las 5 funciones no puras es el mismo en el SPEC, el INVENTARIO y ARQUITECTURA, y coincide con el código (`SpreadsheetApp`, `pfGuardarConfig`, la meta guardada). Las 27 notas «Decisión 2026-12-10» del INVENTARIO siguen, y el resumen coincide con las filas (230 + 168 + 85 + 48 + 4 + 2 = 537). Las 4 preguntas se entienden sin abrir el código. No hay datos reales: `rut` es la cabecera inventada de `pfMatriculaFixture_`.
- **Mutaciones.** Se probaron 20, distintas de las 13 de la sesión. Antes de la revisión, 17 hacían fallar alguna prueba y 3 no: las de H6, H7 y H8. Ahora fallan las 20, y todas se revirtieron.
  - Las 20: primer paralelo de un curso repetido; barajar sin ordenar; candidatos por ocupación; no restar al paralelo anterior; cursos con desempate por nombre; `NaN` saltado; bloque 35 contado; ancho 3 desde 1 296; `substr` sin truncar el ancho; `replicas or 1` de Python; `hasOwnProperty` con prototipo; un generador por alumno; ventana medida una vez por pasada; una sola pasada; `fuera` con `>= 0`; poda contra el primer mejor; `parseInt` sin espacios; `n` de la cabecera ignorado; `"03"` como índice; barajar sin mejora local.
  - También falla cada prueba nueva si se deshace su corrección: H1 a H5 fallaban antes de corregirlos.

### Rendimiento
Misma medida que la Entrega: 60 asignaturas inventadas con 1 a 4 paralelos cada una, 2 000 alumnos de 3 a 7 cursos y semilla 12345. Es otra grilla generada al azar, y se toma el mejor de 5 corridas. La fotografía es la misma en los dos lenguajes.

| | Python 3.12 | Node 22 |
|---|---|---|
| Con mejora local | 0,97 s | 0,15 s |
| Sin mejora local | 0,14 s | 0,02 s |

Coincide con la Entrega (0,96 s y 0,13 s; 0,18 s y 0,04 s): Python es unas 6-7 veces más lento que Node. Las correcciones no cambian la medida.

### Verificación
- `cd backend && .venv/bin/python -m pytest -rs`: **444 pruebas pasan**, ninguna omitida (426 + 18 nuevas). Python 3.12.2 y Node 22.17.0, macOS.
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
- `git diff --stat 1f2c052..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío.
- `motor/fotografia/`: entre 25 y 351 líneas por módulo.


## Pendiente R2-H4: valores «array-like» (2026-12-11)

La segunda revisión de la Sesión 8 (specs/resumen, R2-H4) dejó anotado que `fotografia._elementos` no aceptaba dicts con `length`. Se revisaron las 6 funciones de `motor/fotografia/` que recorren lo que reciben, comparando con `PF_Todo.gs` en Node (Python 3.13.18, Node 22.23.5, Linux). Comportamiento observado [OBS]; todo es inalcanzable desde el catálogo y no cambia G-04, G-05 ni G-08.

### Diferencias encontradas (12, corregidas)
- **`pfCursosPorAlumno_`**: `fila[1]` es un acceso directo, no un recorrido. Una fila `{"1": "MAT1001"}` (con o sin `length`) da la asignatura en Node; Python daba `[]`. `datosMatricula` se recorre con `length`: un dict «array-like» de 2 filas daba 2 alumnos en Python (sus claves) y 1 en Node.
- **`pfAsignarAlumno_`**: los cursos del alumno y los bloques de un paralelo se recorren con `length`. `crudos` `{"0": "A", "1": "B", "length": 2}`: Node asigna `B-01, A-02`; Python, `[]`. Bloques `{"0": 1, "length": 1}`: Node los cuenta (elige `A-02` para no chocar); Python los ignoraba (elegía `A-01`).
- **`cursoParalelos[c]`** dict con `length` verdadero (también el texto `"0"`): pasa el filtro y `.slice()` lanza `TypeError` en JS; Python lo saltaba. Con `length` 0 se salta en los dos.
- **`pfConstruirFotografia_`**: `cursosPorAlumno` «array-like» de 2 alumnos daba 3 en Python (sus claves, `length` incluida).
- **`pfCodificarFotografia_` (PF1)**: la fotografía y cada fila se recorren con `length`. Una fotografía `{"0": …, "1": …, "length": 2}` daba en Python la cabecera `PF1;2;3` con las letras de las claves; una fila «array-like» se perdía.
- **`pfEstimacionesPorFila_`**: `paralelosEnHoja` «array-like» de 1 fila daba 2 filas en Python.

### Corrección
- Ayudantes comunes en `motor/objeto_js.py`: `largo_valor_js` (`x.length`), `recorrer_js` (`for (k = 0; k < x.length; k++) x[k]`) e `indice_js` (`x[i]`). Reemplazan a `fotografia._elementos`, `codificacion._fila`, `resumen.choques._largo`/`_arreglo` y `resumen.cifras._indice_cero`, que hacían lo mismo por separado. El resumen no cambia de comportamiento.
- Igual que en R2-H4: un índice que falta en un «array-like» lanza `NotImplementedError` (sería `undefined`) y `null` lanza `TypeError`.
- **Decisión de traducción [PROP]**: en PF1, una fotografía «array-like» con `length` que no es un entero lanza `NotImplementedError`. En JS, `new Array("2")` es `["2"]` (la salida mezcla esa fila) y `new Array(1.5)` lanza `RangeError`.

### Verificación
- `tests/test_fotografia_array_like.py`: 44 casos (Node en vivo y valores escritos). Con el código anterior de `motor/fotografia/` fallan 16 (los 12 hallazgos y 4 variantes); las 28 restantes son anclas o de los ayudantes.
- `cd backend && .venv/bin/python -m pytest -rs`: **596 pruebas pasan** (552 + 44). `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `esperados/` y `legacy/` sin cambios.
